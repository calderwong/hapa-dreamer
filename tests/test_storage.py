"""Aggregate SQLite admission; small synthetic files, no native owner writes."""
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from dreamer.store import Store, Refusal, COMMIT_RESERVE, PREPARED_FILE_RESERVE
from dreamer.knowledge import immutable


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='dreamer-storage-')
        self.addCleanup(self.temp.cleanup)
        self.store = Store(Path(self.temp.name) / 'data')
        self.store.initialize()

    def test_buffered_growth_is_stopped_before_commit_and_preserves_prior_work(self):
        accepted = self.store.mutation('accepted-before-full', {}, lambda db: {'ok': True})
        before = self.store.footprint()
        peaks = []
        def oversized(db):
            self.assertEqual(db.execute('PRAGMA cache_spill').fetchone()[0], 0)
            self.assertEqual(db.execute('PRAGMA temp_store').fetchone()[0], 2)
            self.assertLess(db.execute('PRAGMA max_page_count').fetchone()[0] * 4096, 8 * 1024 * 1024)
            # Tiny request/response, large internal result: input-size checks
            # alone cannot bound buffered DB pages or the final commit.
            for n in range(32):
                db.execute('INSERT INTO meta VALUES(?,zeroblob(524288))', ('large-' + str(n),))
                peaks.append(self.store.footprint())
            return {'ok': True}
        with patch('dreamer.store.MAX_LOCAL_BYTES', 16 * 1024 * 1024):
            for attempt in range(2):
                with self.assertRaises(Refusal) as error:
                    self.store.mutation('oversized-' + str(attempt), {}, oversized)
                self.assertEqual(error.exception.code, 'storage_held')
                with Store(self.store.root).connect() as db:
                    self.assertEqual(db.execute("SELECT count(*) FROM meta WHERE key LIKE 'large-%'").fetchone()[0], 0)
                    self.assertEqual(db.execute('SELECT count(*) FROM requests').fetchone()[0], 1)
            self.assertEqual(self.store.mutation('accepted-before-full', {}, lambda db: self.fail('replayed work')), accepted)
        self.assertLessEqual(max(peaks), 16 * 1024 * 1024 - COMMIT_RESERVE)
        self.assertEqual(self.store.footprint(), before)

    def test_existing_journal_and_all_storage_classes_reduce_admission(self):
        for name in ['scratch/chunk', 'checkpoints/point', 'logs/run', 'orphan/packet', 'other.sqlite-wal', 'other.sqlite-shm']:
            p = self.store.root / name
            p.parent.mkdir(exist_ok=True)
            p.write_bytes(b'x' * 65536)
        original = {p.relative_to(self.store.root): p.read_bytes() for p in self.store.root.rglob('*') if p.is_file()}
        size = self.store.footprint()
        # Old admission fits (footprint + 8 MiB); real rollback + staging doesn't.
        with patch('dreamer.store.MAX_LOCAL_BYTES', size + COMMIT_RESERVE + PREPARED_FILE_RESERVE):
            from dreamer.service import Dreamer
            status = Dreamer(self.store.root).overview()['limits']
            self.assertEqual(status['state'], 'storage_held')
            self.assertEqual(status['database_growth_available_bytes'], 0)
            self.assertEqual(status['local_control_bytes'], size)
            with self.assertRaises(Refusal) as error:
                self.store.mutation('combined-reservation', {}, lambda db: self.fail('operation was admitted'))
            self.assertEqual(error.exception.code, 'storage_held')
        for rel, data in original.items():
            self.assertEqual((self.store.root / rel).read_bytes(), data)

    def test_directory_redirect_cannot_escape_the_aggregate_counter(self):
        outside = Path(self.temp.name) / 'outside'
        outside.mkdir()
        (outside / 'private').write_text('unchanged')
        (self.store.root / 'scratch').symlink_to(outside, target_is_directory=True)
        with self.assertRaises(Refusal) as error:
            self.store.mutation('redirected-directory', {}, lambda db: self.fail('uncounted path'))
        self.assertEqual(error.exception.code, 'storage_symlink')
        self.assertEqual((outside / 'private').read_text(), 'unchanged')

    def test_same_store_connections_share_writer_admission(self):
        with self.store.connect(write=True) as first:
            first.execute('BEGIN IMMEDIATE')
            first.execute("INSERT INTO meta VALUES('owned','first')")
            # Separate Store instance cannot admit/write around the owner's lock.
            with self.assertRaises(sqlite3.OperationalError):
                Store(self.store.root).mutation('competing-writer', {}, lambda db: self.fail('second writer entered'))
            first.commit()
        result = Store(self.store.root).mutation('competing-writer', {}, lambda db: {'ok': True})
        self.assertTrue(result['ok'])
        with self.store.connect() as db:
            self.assertEqual(db.execute("SELECT value FROM meta WHERE key='owned'").fetchone()[0], 'first')

    def test_prepared_files_are_bounded_and_reused_not_copied(self):
        p = self.store.root / 'packet.json'
        immutable(p, b'accepted')
        identity = p.stat().st_ino
        immutable(p, b'accepted')
        self.assertEqual(p.stat().st_ino, identity)
        with self.assertRaises(Refusal):
            immutable(p, b'changed')
        with self.assertRaises(Refusal) as error:
            immutable(self.store.root / 'too-large', b'x' * (512 * 1024 + 1))
        self.assertEqual(error.exception.code, 'delivery_file_limit')
        self.assertFalse((self.store.root / 'too-large').exists())


if __name__ == '__main__':
    unittest.main()
