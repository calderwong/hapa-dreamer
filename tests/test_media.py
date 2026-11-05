"""Synthetic native catalog: no PhotoKit, source media, models or workers."""
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from datetime import datetime,timedelta,timezone
from dreamer import media,cycle
from dreamer.sources import Sources
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal,encoded

class MediaTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-media-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.path=self.root/'native.sqlite';self.data=self.root/'dreamer'
        with sqlite3.connect(self.path) as db:
            db.executescript('''
            CREATE TABLE assets(id TEXT PRIMARY KEY,root TEXT,rel TEXT,kind TEXT,size INTEGER,revision TEXT,availability TEXT);
            CREATE TABLE analyses(id TEXT PRIMARY KEY,asset TEXT,revision TEXT,recipe TEXT,created TEXT,coverage TEXT,metadata TEXT);
            CREATE TABLE observations(id TEXT PRIMARY KEY,analysis TEXT,asset TEXT,revision TEXT,kind TEXT,stream TEXT,start_us INTEGER,end_us INTEGER,bbox TEXT,payload TEXT,artifact TEXT,producer TEXT,uncertainty TEXT,created TEXT);
            CREATE TABLE reviews(id TEXT PRIMARY KEY,observation TEXT,previous TEXT,state TEXT,text TEXT,actor TEXT,actor_type TEXT,note TEXT,created TEXT);
            CREATE TABLE photos_backup_files(asset TEXT PRIMARY KEY,uuid TEXT,expected_sha TEXT,receipt_path TEXT,expected_bytes INTEGER);
            CREATE TABLE photos_backup_assets(uuid TEXT PRIMARY KEY,metadata TEXT);
            CREATE TABLE video_original_occurrences(uuid TEXT PRIMARY KEY,asset TEXT,receipt TEXT);
            CREATE VIRTUAL TABLE literal_fts USING fts5(observation UNINDEXED,text,tokenize='trigram');
            ''')
            for n in range(1,4):
                db.execute('INSERT INTO assets VALUES(?,?,?,?,?,?,?)',(f'a{n}','root',f'Get-Current/{n}.jpg','image' if n<3 else 'video',10,'same-content','unprobed'))
                db.execute('INSERT INTO analyses VALUES(?,?,?,?,?,?,?)',(f'n{n}',f'a{n}','same-content','recipe-1','2026-01-01','partial','{}'))
                db.execute('INSERT INTO observations VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(f'o{n}',f'n{n}',f'a{n}','same-content','ocr','visual',0,1000,'[]',json.dumps({'text':'🌙 useful source '+str(n)}),'external-ref','fixture-model','Unreviewed','2026-01-01'))
                db.execute('INSERT INTO literal_fts VALUES(?,?)',(f'o{n}','useful source '+str(n)))
                db.execute('INSERT INTO photos_backup_files VALUES(?,?,?,?,?)',(f'a{n}',f'u{n}','same-content','external receipt',10))
                db.execute('INSERT INTO photos_backup_assets VALUES(?,?)',(f'u{n}',json.dumps({'date':'2020-01-01','screenshot':True})))
            db.execute("INSERT INTO video_original_occurrences VALUES('u4','a3','external receipt')")
            db.execute("INSERT INTO photos_backup_assets VALUES('u4','{}')")
        Store(self.data).initialize();st=self.path.stat()
        self.config={media.SOURCE:{'kind':'media_catalog','path':str(self.path),'identity':[st.st_dev,st.st_ino]}}
        (self.data/'sources.json').write_text(json.dumps(self.config));self.app=Dreamer(self.data)
    def test_frozen_highwater_delta_and_late_capture(self):
        a=media.search(self.app.sources,limit=1);self.assertEqual(a['items'][0]['id'],'o3')
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT INTO observations SELECT 'o4',analysis,asset,revision,kind,stream,start_us,end_us,bbox,payload,artifact,producer,uncertainty,'2026-02-01' FROM observations WHERE id='o1'")
        b=media.search(self.app.sources,after=a['next_cursor'],watermark=a['watermark']);self.assertEqual([x['id'] for x in b['items']],['o2','o1'])
        d=media.search(self.app.sources,since=a['watermark']);self.assertEqual([x['id'] for x in d['items']],['o4'])
        self.assertEqual(media.read(self.app.sources,'o4')['body']['photos_occurrences'][0]['date'],'2020-01-01')
    def test_query_filter_occurrences_and_no_native_write(self):
        before=self.path.read_bytes()
        a=media.search(self.app.sources,'useful',kind='video');self.assertEqual([x['id'] for x in a['items']],['o3'])
        v=media.read(self.app.sources,'o3');self.assertEqual([x['uuid'] for x in v['body']['photos_occurrences']],['u3','u4'])
        p=self.app.pin_media({'observation_id':'o3','digest':v['digest']},'media-read-pin')
        self.assertEqual(json.loads(self.app.expand_evidence(p['id'])['text'])['observation']['id'],'o3')
        self.assertEqual(before,self.path.read_bytes())
    def test_review_drift_saved_evidence_retained_and_replay(self):
        v=media.read(self.app.sources,'o1');payload={'observation_id':'o1','digest':v['digest']}
        p=self.app.pin_media(payload,'media-before-review')
        with sqlite3.connect(self.path) as db:db.execute("INSERT INTO reviews VALUES('r','o1',NULL,'rejected','corrected','Reviewer','human','Wrong OCR','2026-01-02')")
        self.assertEqual(self.app.pin_media(payload,'media-before-review'),p)
        self.assertEqual(media.read(self.app.sources,'o1')['body']['reviews'][0]['state'],'rejected')
        with self.assertRaises(Refusal):self.app.pin_media(payload,'media-stale-digest')
        with self.assertRaises(Refusal):self.app.expand_evidence(p['id'])
        self.assertIn('useful source',self.app.evidence_detail(p['id'])['excerpt'])
    def test_two_interrupted_pins_reuse_source_and_commit_once(self):
        v=media.read(self.app.sources,'o1');payload={'observation_id':'o1','digest':v['digest']}
        for _ in range(2):
            with patch.object(self.app.store,'event',side_effect=RuntimeError('interrupted')):
                with self.assertRaises(RuntimeError):self.app.pin_media(payload,'media-retry-pin')
            self.app=Dreamer(self.data);self.assertEqual(self.app.evidence()['items'],[])
        a=self.app.pin_media(payload,'media-retry-pin');b=self.app.pin_media(payload,'media-retry-pin')
        self.assertEqual(a,b);self.assertEqual(len(self.app.evidence()['items']),1);self.assertEqual(self.app.store.verify_history()['events'],1)
    def test_page_unicode_and_bounds(self):
        v=media.read(self.app.sources,'o1');offset=v['text'].index('🌙')
        p=self.app.pin_media({'observation_id':'o1','digest':v['digest'],'offset':offset,'limit':1},'media-unicode-pin')
        self.assertEqual(self.app.evidence_detail(p['id'])['excerpt'],'🌙')
        with self.assertRaises(Refusal):media.search(self.app.sources,'ab')
        with self.assertRaises(Refusal):media.search(self.app.sources,watermark=100)
        with self.assertRaises(Refusal):self.app.pin_media({'observation_id':'o1','digest':v['digest'],'limit':0},'media-zero-limit')
    def test_source_replacement_and_revision(self):
        with sqlite3.connect(self.path) as db:db.execute("UPDATE assets SET revision='new-resource' WHERE id='a1'")
        self.assertEqual(media.read(self.app.sources,'o1')['body']['revision_state'],'historical_asset_revision')
        self.config[media.SOURCE]['identity']=[-1,-1]
        with self.assertRaises(Refusal):media.search(Sources(self.config))
    def test_media_evidence_enters_existing_mining_cycle(self):
        self.app.refresh([media.SOURCE],'media-native-projection')
        v=media.read(self.app.sources,'o1');ev=self.app.pin_media({'observation_id':'o1','digest':v['digest']},'media-mine-pin')['id']
        rid=cycle.prepare(self.app,{'purpose':'Read media with turns','sources':[media.SOURCE],'source_refs':[ev],
          'deadline':(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat(),'stages':[{'step':0,'action':'mine'},{'step':6,'action':'context'}]},'media-mine-prepare')['run_id']
        mining={'actor':'Fixture agent','method':'Read the saved native evidence','text':'The screenshot may repeat a discussion.','limitations':'Not independent corroboration.',
         'candidates':[],'no_candidate_reason':'No new distinct useful idea in this selected observation.'}
        cycle.advance(self.app,{'run_id':rid,'step':0,'mining':mining},'media-mine-advance')
        result=cycle.advance(self.app,{'run_id':rid,'step':6},'media-mine-context')
        self.assertEqual(result['state'],'completed_for_scope')

    def test_text_cursor_and_saved_discovery(self):
        a=media.search(self.app.sources,'useful',limit=1)
        b=media.search(self.app.sources,'useful',after=a['next_cursor'],watermark=a['watermark'],limit=1)
        self.assertNotEqual(a['items'][0]['id'],b['items'][0]['id'])
        v=media.read(self.app.sources,'o1');p=self.app.pin_media({'observation_id':'o1','digest':v['digest']},'media-discover-pin')
        from dreamer import discovery
        result=discovery.search(self.app,{'q':'useful'})
        self.assertIn(p['id'],[r['id'] for r in result['items']])
    def test_overlarge_source_refuses_before_pinning(self):
        with sqlite3.connect(self.path) as db:db.execute('UPDATE observations SET payload=? WHERE id=?',(json.dumps({'text':'x'*50000}),'o1'))
        with self.assertRaises(Refusal) as e:media.read(self.app.sources,'o1')
        self.assertEqual(e.exception.code,'source_limit')
