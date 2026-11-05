"""Discovery receipts and candidate-to-revision ownership; no native dispatch."""
import json,sqlite3,unittest
from unittest.mock import patch
import test_media_ingest as fixtures
from dreamer import media_ingest as ingest,cycle_owners
from dreamer.store import Refusal

class DeltaTests(unittest.TestCase):
    def setUp(self):fixtures.IngestTests.setUp(self)
    native=fixtures.IngestTests.native
    advance=fixtures.IngestTests.advance
    def prepare(self):return ingest.prepare(self.app,{'purpose':'Discover known Photos changes','mode':'discovery','lane':'stills','max_items':128},'delta-prepare-key')['run_id']
    def saved(self,rid,items=None):
        m=self.app.run(rid)['manifest'];items=items if items is not None else [{'uuid':'u2','metadata_pin':'pin-new','candidate':'candidate-new','state':'metadata_changed','title':'new-name.jpg','reason':'Metadata changed; verify original separately.'}]
        page={'request_id':m['native_request'],'round':'round-1','start_cursor':0,'cursor':len(items),'frozen_upper':4,'round_complete':False,'items':items,'counts':{s:sum(x['state']==s for x in items) for s in {x['state'] for x in items}}}
        with sqlite3.connect(self.journal.parent/'dreamer-deltas.sqlite') as db:
            db.executescript('CREATE TABLE IF NOT EXISTS pages(request PRIMARY KEY,result);CREATE TABLE IF NOT EXISTS candidates(id PRIMARY KEY,uuid,pin,state,metadata);')
            db.execute('INSERT INTO pages VALUES(?,?)',(m['native_request'],json.dumps(page)))
            if items:db.execute('INSERT INTO candidates VALUES(?,?,?,?,?)',('candidate-new','u2','pin-new','metadata_changed',json.dumps({'uuid':'u2','favorite':True,'original_filename':'new-name.jpg'})))
        self.current={'ok':True,'request_id':m['native_request'],'execution':{'state':'complete'},'cycle':{'id':m['native_request'],'state':'complete'},'counts':page['counts'],'page':page}
        with patch.object(ingest,'invoke',return_value=self.current):self.advance(rid,'inspect')
        return self.app.run(rid)
    def test_discovery_page_does_not_claim_backup_or_indexing(self):
        rid=self.prepare();r=self.saved(rid);self.assertEqual(r['media_ingest']['verified_indexed_items'],0);self.assertTrue(r['media_ingest']['resources'][0]['metadata']['favorite'])
        with self.app.store.connect() as db:
            outcome=cycle_owners.outcome(self.app,db,{'id':rid});self.assertFalse(outcome['satisfied']);self.assertEqual(outcome['criterion'],'metadata_discovery_only')
    def test_empty_page_cannot_satisfy_media_stage(self):
        rid=self.prepare();self.saved(rid,[])
        with self.app.store.connect() as db:self.assertFalse(cycle_owners.outcome(self.app,db,{'id':rid})['satisfied'])
    def test_selected_candidate_preserves_discovery_link(self):
        rid=self.prepare();self.saved(rid)
        selected={'purpose':'Verify discovered current originals','mode':'revisions','lane':'stills','uuids':['u2'],'discovered_in':rid}
        result=ingest.prepare(self.app,selected,'delta-revision-prepare');m=self.app.run(result['run_id'])['manifest'];self.assertEqual(m['discovered_in']['run_id'],rid)
        selected['uuids']=['u1']
        with self.assertRaises(Refusal):ingest.prepare(self.app,selected,'unselected-delta-revision')
    def test_changed_page_is_not_accepted_and_keeps_prior_receipt(self):
        rid=self.prepare();self.saved(rid)
        with sqlite3.connect(self.journal.parent/'dreamer-deltas.sqlite') as db:db.execute("UPDATE pages SET result='{}'")
        with patch.object(ingest,'invoke',return_value=self.current):result=self.advance(rid,'inspect','changed-delta-inspect')
        self.assertEqual(result['state'],'needs_attention');self.assertIn('does not match',result['error']);self.assertIsNotNone(self.app.run(rid)['media_ingest']['receipt'])

if __name__=='__main__':unittest.main()
