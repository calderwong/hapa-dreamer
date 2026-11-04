"""Bounded local control store. Native evidence remains at its owner."""
from __future__ import annotations
import contextlib
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import time
from datetime import datetime, timezone

MAX_RECORD_BYTES = 256 * 1024
MAX_LOCAL_BYTES = 128 * 1024 * 1024
COMMIT_RESERVE = 8 * 1024 * 1024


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
        if initialize or write:
            db.execute('PRAGMA journal_mode=DELETE')
            db.execute('PRAGMA synchronous=FULL')
            # Hard DB bound; aggregate admission counts journals/control files too.
            db.execute('PRAGMA max_page_count=28672')
        else:
            db.execute('PRAGMA query_only=ON')
        deadline = time.monotonic() + 5
        db.set_progress_handler(lambda: int(time.monotonic() > deadline), 5000)
        try:
            yield db
        finally:
            db.close()

    def footprint(self):
        total = 0
        for directory, dirs, names in os.walk(self.root, followlinks=False):
            for name in names:
                p = Path(directory) / name
                if p.is_symlink():
                    raise Refusal('storage_symlink', 'Unexpected runtime symlink; inspect the owner storage.')
                st = p.stat()
                total += max(st.st_size, st.st_blocks * 512)
        return total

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
                if self.footprint() + COMMIT_RESERVE + len(raw) * 4 > MAX_LOCAL_BYTES:
                    raise Refusal('storage_held', 'Shared local control allocation is full; no quota increase or eviction was performed.')
                result = operation(db)
                if len(encoded(result).encode()) > MAX_RECORD_BYTES:
                    raise Refusal('response_too_large', 'Split the admitted work into smaller durable units.', 413)
                db.execute('INSERT INTO requests VALUES(?,?,?,?)', (key, request_hash, encoded(result), now()))
                if self.footprint() > MAX_LOCAL_BYTES - COMMIT_RESERVE:
                    raise Refusal('storage_held', 'Commit would consume the reserved control space.')
                db.commit()
                return result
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
