"""Bounded local control store. Native evidence remains at its owner."""
from __future__ import annotations
import contextlib
import hashlib
import json
import os
import stat
from pathlib import Path
import sqlite3
import time
from datetime import datetime, timezone

MAX_RECORD_BYTES = 256 * 1024
MAX_LOCAL_BYTES = 6 * 1024 * 1024 * 1024
COMMIT_RESERVE = 8 * 1024 * 1024
PREPARED_FILE_RESERVE = 2 * 1024 * 1024
MAX_DATABASE_BYTES = 2560 * 1024 * 1024


def now():
    return datetime.now(timezone.utc).isoformat()


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'))


def digest(value):
    return hashlib.sha256(encoded(value).encode()).hexdigest()


class Refusal(Exception):
    def __init__(self, code, message, status=409):
        self.code, self.message, self.status = code, message, status
        super().__init__(message)


SCHEMA = '''
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY,id TEXT UNIQUE NOT NULL,at TEXT NOT NULL,type TEXT NOT NULL,payload TEXT NOT NULL,previous TEXT NOT NULL,digest TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS evidence (id TEXT PRIMARY KEY,source_id TEXT NOT NULL,native_id TEXT NOT NULL,revision TEXT NOT NULL,kind TEXT NOT NULL,title TEXT NOT NULL,excerpt TEXT NOT NULL,locator TEXT NOT NULL,observed_at TEXT NOT NULL,source_time TEXT,truth TEXT NOT NULL,restricted INTEGER NOT NULL DEFAULT 0);
CREATE INDEX IF NOT EXISTS evidence_source ON evidence(source_id,native_id);
CREATE TABLE IF NOT EXISTS records (id TEXT NOT NULL,revision INTEGER NOT NULL,kind TEXT NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,source_refs TEXT NOT NULL,at TEXT NOT NULL,digest TEXT NOT NULL,PRIMARY KEY(id,revision));
CREATE TABLE IF NOT EXISTS heads (id TEXT PRIMARY KEY,revision INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS requests (id TEXT PRIMARY KEY,input_digest TEXT NOT NULL,response TEXT NOT NULL,at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY,status TEXT NOT NULL,purpose TEXT NOT NULL,manifest TEXT NOT NULL,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,stop_reason TEXT);
CREATE TABLE IF NOT EXISTS units (run_id TEXT NOT NULL,id TEXT NOT NULL,stage TEXT NOT NULL,status TEXT NOT NULL,result TEXT NOT NULL,updated_at TEXT NOT NULL,PRIMARY KEY(run_id,id));
CREATE TABLE IF NOT EXISTS sources (id TEXT PRIMARY KEY,kind TEXT NOT NULL,status TEXT NOT NULL,watermark TEXT,observed_at TEXT NOT NULL,body TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS queue (id TEXT PRIMARY KEY,set_id TEXT NOT NULL,run_id TEXT NOT NULL,state TEXT NOT NULL,version INTEGER NOT NULL,body TEXT NOT NULL,updated_at TEXT NOT NULL);
'''


class Store:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.path = self.root / 'dreamer.sqlite'

    def initialize(self):
        if self.root.exists() and self.footprint() + COMMIT_RESERVE + PREPARED_FILE_RESERVE > MAX_LOCAL_BYTES:
            raise Refusal('storage_held', 'Initialization does not fit the shared control allocation.')
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(self.root, 0o700)
        with self.connect(initialize=True) as db:
            db.executescript(SCHEMA)
            db.execute("INSERT OR IGNORE INTO meta VALUES('schema','hapa.dreamer.v1')")
            db.commit()
        os.chmod(self.path, 0o600)
        return {'ok': True, 'schema': 'hapa.dreamer.v1', 'initialized': True}

    @contextlib.contextmanager
    def connect(self, initialize=False, write=False):
        if not initialize and not self.path.is_file():
            raise Refusal('not_initialized', 'Initialize Dreamer explicitly before opening the app.', 503)
        db = sqlite3.connect(str(self.path) if initialize or write else self.path.as_uri() + '?mode=ro', uri=not (initialize or write), timeout=2, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        # Queries must not spill an unaccounted temporary database outside root.
        db.execute('PRAGMA temp_store=MEMORY')
        if initialize or write:
            db.execute('PRAGMA journal_mode=DELETE')
            db.execute('PRAGMA synchronous=FULL')
            # One journal segment: no repeated spill headers or writes before
            # the complete transaction has passed its aggregate admission.
            db.execute('PRAGMA cache_spill=OFF')
            if initialize:
                page_size = db.execute('PRAGMA page_size').fetchone()[0]
                db.execute('PRAGMA max_page_count=' + str(MAX_DATABASE_BYTES // page_size))
        else:
            db.execute('PRAGMA query_only=ON')
        # Bound each SQL statement, not the connection's age. A connection may
        # legitimately survive source/permission checks between short queries.
        # Cycle execution retains its separate overall lease/commit reserve.
        deadline = [time.monotonic() + 5]
        def statement_started(_statement):
            deadline[0] = time.monotonic() + 5
        db.set_trace_callback(statement_started)
        db.set_progress_handler(lambda: int(time.monotonic() > deadline[0]), 5000)
        try:
            yield db
        finally:
            db.close()

    def footprint(self):
        total = 0
        def failed(error):
            raise Refusal('storage_unavailable', 'Cannot account for all runtime storage; inspect the owner directory.') from error
        for directory, dirs, names in os.walk(self.root, followlinks=False, onerror=failed):
            current = Path(directory)
            st = current.stat()
            total += max(st.st_size, st.st_blocks * 512)
            if any((current / name).is_symlink() for name in dirs):
                raise Refusal('storage_symlink', 'Unexpected runtime directory symlink; no uncounted storage is admitted.')
            for name in names:
                p = current / name
                st = p.lstat()
                if not stat.S_ISREG(st.st_mode):
                    raise Refusal('storage_symlink' if stat.S_ISLNK(st.st_mode) else 'storage_special_file',
                                  'Unexpected runtime file type; inspect the owner storage.')
                total += max(st.st_size, st.st_blocks * 512)
        return total

    def storage_budget(self, db):
        """Read the current aggregate budget; admission rechecks under the lock.

        Existing files (including abandoned packets, WAL/SHM, logs/checkpoints)
        plus a rollback image of every original DB page, two MiB of bounded
        delivery files and the commit reserve must fit before running any work.
        SQLite's page ceiling then prevents hidden buffered growth at commit.
        """
        pages = db.execute('PRAGMA page_count').fetchone()[0]
        page_size = db.execute('PRAGMA page_size').fetchone()[0]
        # Rollback entries: original page + page number/checksum. With spill
        # disabled, 64 KiB covers the single aligned header and final padding.
        journal = pages * (page_size + 8) + 65536
        footprint = self.footprint()
        growth = MAX_LOCAL_BYTES - footprint - journal - PREPARED_FILE_RESERVE - COMMIT_RESERVE
        ceiling = min(MAX_DATABASE_BYTES // page_size, pages + growth // page_size)
        return {'local_control_bytes': footprint, 'local_ceiling_bytes': MAX_LOCAL_BYTES,
                'database_max_bytes': max(0, ceiling) * page_size,
                'database_growth_available_bytes': max(0, ceiling - pages) * page_size,
                'journal_reserved_bytes': journal, 'prepared_files_reserved_bytes': PREPARED_FILE_RESERVE,
                'commit_reserved_bytes': COMMIT_RESERVE,
                'state': 'storage_held' if growth < 0 or ceiling < pages else 'available',
                'scope': 'Dreamer control files only; native owner quotas are separate. Rechecked under the writer lock.'}

    def admit_storage(self, db):
        budget = self.storage_budget(db)
        if budget['state'] == 'storage_held':
            raise Refusal('storage_held', 'Database, rollback journal and prepared delivery files do not fit the shared control allocation; no eviction or quota increase was performed.')
        page_size = db.execute('PRAGMA page_size').fetchone()[0]
        ceiling = budget['database_max_bytes'] // page_size
        actual = db.execute('PRAGMA max_page_count=' + str(ceiling)).fetchone()[0]
        if actual != ceiling:
            raise Refusal('storage_held', 'SQLite could not enforce the admitted database ceiling.')
        return budget

    def mutation(self, key, payload, operation):
        if not isinstance(key, str) or not 8 <= len(key) <= 200:
            raise Refusal('request_key_required', 'Use a stable request key of 8–200 characters.', 400)
        raw = encoded(payload).encode()
        if len(raw) > MAX_RECORD_BYTES:
            raise Refusal('record_too_large', 'Request exceeds the 256 KiB control-record ceiling.', 413)
        request_hash = digest(payload)
        with self.connect(write=True) as db:
            db.execute('BEGIN IMMEDIATE')
            try:
                old = db.execute('SELECT * FROM requests WHERE id=?', (key,)).fetchone()
                if old:
                    if old['input_digest'] != request_hash:
                        raise Refusal('request_key_conflict', 'That request key belongs to different content.')
                    db.rollback()
                    return json.loads(old['response'])
                self.admit_storage(db)
                result = operation(db)
                if len(encoded(result).encode()) > MAX_RECORD_BYTES:
                    raise Refusal('response_too_large', 'Split the admitted work into smaller durable units.', 413)
                db.execute('INSERT INTO requests VALUES(?,?,?,?)', (key, request_hash, encoded(result), now()))
                if self.footprint() > MAX_LOCAL_BYTES - COMMIT_RESERVE:
                    raise Refusal('storage_held', 'Commit would consume the reserved control space.')
                db.commit()
                return result
            except sqlite3.DatabaseError as exc:
                db.rollback()
                if getattr(exc, 'sqlite_errorcode', None) == getattr(sqlite3, 'SQLITE_FULL', 13) or 'database or disk is full' in str(exc):
                    raise Refusal('storage_held', 'This operation exceeds its admitted database allocation; accepted records are unchanged.') from exc
                if getattr(exc, 'sqlite_errorcode', None) == sqlite3.SQLITE_INTERRUPT:
                    raise Refusal('query_budget_exceeded', 'A database statement exceeded its execution budget; this transaction was rolled back and earlier accepted work is retained.') from exc
                raise
            except BaseException:
                db.rollback()
                raise

    @staticmethod
    def event(db, event_type, payload, event_id):
        previous = db.execute('SELECT digest FROM events ORDER BY seq DESC LIMIT 1').fetchone()
        previous = previous['digest'] if previous else '0' * 64
        at = now()
        row_digest = digest({'id': event_id, 'at': at, 'type': event_type, 'payload': payload, 'previous': previous})
        db.execute('INSERT INTO events(id,at,type,payload,previous,digest) VALUES(?,?,?,?,?,?)', (event_id, at, event_type, encoded(payload), previous, row_digest))
        return row_digest

    def verify_history(self):
        previous = '0' * 64
        count = 0
        with self.connect() as db:
            for row in db.execute('SELECT * FROM events ORDER BY seq'):
                expected = digest({'id': row['id'], 'at': row['at'], 'type': row['type'], 'payload': json.loads(row['payload']), 'previous': previous})
                if row['previous'] != previous or row['digest'] != expected:
                    raise Refusal('history_integrity', 'Event chain verification failed.')
                previous = expected
                count += 1
        return {'ok': True, 'events': count, 'head': previous, 'scope': 'local event integrity; not independent backup'}
