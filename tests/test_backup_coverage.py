import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from dreamer import backup_coverage as coverage


class BackupCoverageTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        for folder in ('get-current','video-current'):
            (self.root/folder).mkdir()
            with sqlite3.connect(self.root/folder/'state.sqlite') as db:
                db.executescript('CREATE TABLE items(uuid,backup);CREATE TABLE cycles(id,inventory,created);CREATE TABLE calls(id,result,state);')
        with sqlite3.connect(self.root/'library.sqlite') as db:
            db.executescript('CREATE TABLE assets(id,kind);CREATE TABLE photos_backup_files(asset,uuid);CREATE TABLE photos_resource_editions(id,uuid);CREATE TABLE photos_edition_resources(edition,asset);')

    def test_new_backup_closes_gap_without_inventing_new_census_or_analysis(self):
        state=self.root/'get-current';target=state/'dreamer-source-inventory'/'census-one.json';target.parent.mkdir()
        report={'checked_at':100,'media':{'photos':{'known':3,'backed_up':2,'gap':1,'gaps':[{'uuid':'late'}]}}}
        target.write_text(json.dumps(report));request=state/'dreamer-delta-requests/census-one';(request/'call').mkdir(parents=True)
        (request/'execution.json').write_text('{"state":"complete"}')
        (request/'call/result.json').write_text(json.dumps({'report':str(target),'report_sha256':hashlib.sha256(target.read_bytes()).hexdigest()}))
        before=coverage.read(self.root,refresh=True)[0]
        self.assertEqual((before['known'],before['backed_up'],before['backup_gap']),(3,2,1))
        with sqlite3.connect(self.root/'library.sqlite') as db:
            db.execute("INSERT INTO assets VALUES('file','image')");db.execute("INSERT INTO photos_backup_files VALUES('file','late')")
        # Closing the exact census gaps needs no extra native-journal access.
        (state/'state.sqlite').rename(state/'closed.sqlite')
        after=coverage.read(self.root,refresh=True)[0]
        self.assertEqual((after['known'],after['backed_up'],after['backup_gap']),(3,3,0))
        self.assertEqual(after['inventory_at'],100)
        self.assertNotIn('analyzed',after)
        target.write_text('{}')
        stale=coverage.read(self.root,refresh=True)[0]
        self.assertEqual(stale['state'],'stale');self.assertEqual(stale['backed_up'],3)

    def test_video_occurrences_share_backups_without_double_counting(self):
        with sqlite3.connect(self.root/'video-current/state.sqlite') as db:
            db.execute('INSERT INTO cycles VALUES(?,?,?)',('native',json.dumps({'visible_videos':3}),1))
            db.execute('INSERT INTO calls VALUES(?,?,?)',('native-inventory',json.dumps({'visible_videos':3,'visible_identifiers':['one','alias','missing'],'frozen_at':50}),'accepted'))
            db.execute('INSERT INTO items VALUES(?,?)',('alias',json.dumps({'verified_at':1,'existing':{'sha256':'a'*64}})))
        with sqlite3.connect(self.root/'library.sqlite') as db:
            db.execute("INSERT INTO assets VALUES('shared','video')");db.execute("INSERT INTO photos_backup_files VALUES('shared','one')")
            db.execute("INSERT INTO photos_resource_editions VALUES('e','alias')");db.execute("INSERT INTO photos_edition_resources VALUES('e','shared')")
        values=coverage.read(self.root,refresh=True)
        self.assertIsNone(values[0]['known'])
        self.assertEqual((values[1]['known'],values[1]['backed_up'],values[1]['backup_gap']),(3,2,1))


if __name__=='__main__':unittest.main()
