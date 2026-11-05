"""Exact native item/readback integration; fixtures never touch Photos or originals."""
import json,sqlite3,unittest
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
import test_media
from dreamer import media_delivery as md,cycle,cycle_owners
from dreamer.service import Dreamer
from dreamer.store import Refusal

class DeliveryTests(unittest.TestCase):
    def setUp(self):
        test_media.MediaTests.setUp(self)
        self.journal=self.root/'journal.sqlite'
        with sqlite3.connect(self.journal) as db:
            db.executescript('''CREATE TABLE cycles(id TEXT PRIMARY KEY,state TEXT,created REAL,deadline REAL,config_sha TEXT,error TEXT,updated REAL);
            CREATE TABLE items(uuid TEXT PRIMARY KEY,cycle TEXT,metadata TEXT,state TEXT,backup TEXT,assets TEXT,index_run TEXT,error TEXT,updated REAL);
            CREATE INDEX pending_items ON items(cycle,state,uuid);
            CREATE TABLE events(id INTEGER PRIMARY KEY,at REAL,kind TEXT,body TEXT);''')
            db.execute("INSERT INTO cycles VALUES('c1','needs_review',1,2,'cfg','expired',3)")
            for n in range(1,5):
                meta={'original_filename':f'{n}.jpg','creation_date':'2020-01-01','resources':['original']}
                backup={'uuid':f'u{n}','files':[{'sha256':'same-content','bytes':10}]}
                if n==4:backup={'version':'hapa.video-existing-original.v1','uuid':'u4','existing':{'asset':'a3','sha256':'same-content','bytes':10},'original':{'sha256':'same-content','bytes':10}}
                db.execute('INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?)',(f'u{n}','c1',json.dumps(meta),'pending' if n==1 else 'indexed_partial',json.dumps(backup),json.dumps([f'a{min(n,3)}']),None,None,3))
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE projections(observation TEXT PRIMARY KEY,revision TEXT,text TEXT,indexed_at TEXT)')
            for n in range(1,4):db.execute('INSERT INTO projections VALUES(?,?,?,?)',(f'o{n}','same-content','useful source','2026-01-01'))
        st=self.journal.stat();self.config[md.SOURCE]={'kind':'media_delivery','journals':{k:{'path':str(self.journal),'identity':[st.st_dev,st.st_ino]} for k in ['stills','video']}}
        (self.data/'sources.json').write_text(json.dumps(self.config));self.app=Dreamer(self.data)
    def prepare(self,uuids=('u2',),key='media-selection-fixture'):
        page=md.inventory(self.app)
        self.payload={'purpose':'Follow native selections','lane':'stills','cycle_id':page['cycle']['id'],'items':[{'uuid':x['uuid'],'digest':x['digest']} for x in page['items'] if x['uuid'] in uuids]}
        return md.prepare(self.app,self.payload,key)['run_id']
    def test_held_does_not_starve_other_items_and_saved_owner_cycle(self):
        before=self.journal.read_bytes();catalog=self.path.read_bytes();rid=self.prepare(('u1','u2'))
        self.assertFalse(md.advance(self.app,{'run_id':rid},'media-held-check')['receipt']['satisfied'])
        self.assertTrue(md.advance(self.app,{'run_id':rid},'media-indexed-check')['receipt']['satisfied'])
        r=self.app.run(rid);self.assertEqual(r['media_progress']['accepted'],1);self.assertEqual(r['media_progress']['held'],1)
        self.assertEqual(before,self.journal.read_bytes());self.assertEqual(catalog,self.path.read_bytes())
        with sqlite3.connect(self.journal) as db:db.execute("INSERT INTO cycles VALUES('c2','running',99,100,'cfg2',NULL,99)")
        r=md.advance(self.app,{'run_id':rid,'item_id':'u2'},'media-exact-old-cycle')
        self.assertEqual(r['receipt']['native_cycle']['id'],'c1');self.assertTrue(r['receipt']['native_cycle']['deadline_expired'])
    def test_duplicate_bytes_keep_occurrences_and_existing_receipt(self):
        rid=self.prepare(('u3','u4'))
        for n in range(2):self.assertTrue(md.advance(self.app,{'run_id':rid},'media-occurrence-'+str(n))['receipt']['satisfied'])
        r=self.app.run(rid);self.assertEqual([u['id'] for u in r['units']],['u3','u4']);self.assertEqual(r['status'],'observed')
        self.assertEqual(r['units'][0]['result']['resources'][0]['asset'],r['units'][1]['result']['resources'][0]['asset'])
    def test_selection_drift_and_current_revision_conflict(self):
        rid=self.prepare()
        with sqlite3.connect(self.journal) as db:db.execute("UPDATE items SET metadata='{}' WHERE uuid='u2'")
        with self.assertRaises(Refusal):md.prepare(self.app,self.payload,'media-changed-selection')
        self.assertEqual(md.prepare(self.app,self.payload,'media-selection-fixture')['run_id'],rid)
        r=md.advance(self.app,{'run_id':rid},'media-metadata-drift');self.assertFalse(r['receipt']['satisfied'])
        rid=self.prepare(('u3',),'media-other-selection')
        with sqlite3.connect(self.path) as db:db.execute("UPDATE assets SET revision='new-bytes' WHERE id='a3'")
        self.assertFalse(md.advance(self.app,{'run_id':rid},'media-revision-drift')['receipt']['satisfied'])
    def test_interrupted_readback_then_ack_loss_reuses_committed_results(self):
        rid=self.prepare();payload={'run_id':rid}
        for _ in range(2):
            with patch.object(self.app.store,'event',side_effect=RuntimeError('interrupted')):
                with self.assertRaises(RuntimeError):md.advance(self.app,payload,'media-repeated-check')
            self.app=Dreamer(self.data);self.assertEqual(self.app.run(rid)['units'][0]['result']['checks'],0)
        saved=md.advance(self.app,payload,'media-repeated-check')
        self.journal.rename(self.root/'unavailable.sqlite')
        self.assertEqual(saved,md.advance(self.app,payload,'media-repeated-check'))
        self.assertTrue(self.app.run(rid)['units'][0]['result']['satisfied'])
    def test_cycle_owner_stage_and_context_readback(self):
        rid=self.prepare();self.app.refresh([md.SOURCE],'media-delivery-source-refresh')
        cid=cycle.prepare(self.app,{'purpose':'Follow selected media into context','sources':[md.SOURCE],'deadline':(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat(),'stages':[{'step':7,'action':'owner_run','owner_run':{'id':rid}},{'step':6,'action':'context'}]},'media-cycle-prepare')['run_id']
        cycle.advance(self.app,{'run_id':cid,'step':7},'media-cycle-pending')
        self.assertFalse(self.app.run(cid)['owner_progress'][0]['satisfied'])
        md.advance(self.app,{'run_id':rid},'media-cycle-owner-check')
        cycle.advance(self.app,{'run_id':cid,'step':7},'media-cycle-accepted')
        r=cycle.advance(self.app,{'run_id':cid,'step':6},'media-cycle-context');self.assertEqual(r['state'],'completed_for_scope')
        self.assertTrue(self.app.run(cid)['owner_progress'][0]['satisfied'])
    def test_route_change_and_item_bounds(self):
        rid=self.prepare();self.app.sources.config[md.SOURCE]['journals']['stills']['identity']=[-1,-1]
        with self.assertRaises(Refusal):md.advance(self.app,{'run_id':rid},'media-route-change')
        self.assertIn('route_error',self.app.run(rid)['media_progress'])
        with self.assertRaises(Refusal):md.inventory(self.app,limit=51)

    def test_unavailable_item_and_missing_projection_are_saved_holds(self):
        rid=self.prepare(('u2','u3'))
        with sqlite3.connect(self.journal) as db:db.execute("DELETE FROM items WHERE uuid='u2'")
        r=md.advance(self.app,{'run_id':rid},'media-item-unavailable');self.assertEqual(r['receipt']['item_state'],'unavailable')
        with sqlite3.connect(self.path) as db:db.execute("DELETE FROM projections WHERE observation='o3'")
        r=md.advance(self.app,{'run_id':rid},'media-projection-unavailable');self.assertFalse(r['receipt']['satisfied'])
        self.assertEqual(self.app.run(rid)['media_progress']['held'],2)

    def test_stale_search_projection_cannot_satisfy_current_outcome(self):
        rid=self.prepare()
        with sqlite3.connect(self.path) as db:db.execute("UPDATE projections SET revision='stale' WHERE observation='o2'")
        self.assertFalse(md.advance(self.app,{'run_id':rid},'media-stale-projection')['receipt']['satisfied'])
