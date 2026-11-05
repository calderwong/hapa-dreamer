"""Native snapshot drift must preserve accepted views, not publish broken JSON."""
import json
from pathlib import Path
import tempfile
import unittest
from dreamer.service import Dreamer, unpack
from dreamer.sources import Sources
from dreamer.store import Store, Refusal
from dreamer.reading import expand


class SourceContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-source-contract-')
        self.root=Path(self.tmp.name);self.data=self.root/'data';Store(self.data).initialize()
        self.valid={
            'audit':{'repositories':[{'id':'one','name':'Shared','path':'/owner/one'}, {'id':'two','name':'Shared','path':'/owner/two'}]},
            'metrics':{'ecosystem_snapshot':{'schema':'fixture','metrics':{'count':2}}},
            'media':{'state':'paused','counts':{'pending':2},'cycle':{'id':'native-cycle','state':'paused'}}}
        kinds={'audit':'repository_audit','metrics':'metrics','media':'media_status'}
        config={}
        for name,body in self.valid.items():
            p=self.root/(name+'.json');p.write_text(json.dumps(body));config[name]={'kind':kinds[name],'path':str(p)}
        (self.data/'sources.json').write_text(json.dumps(config));self.app=Dreamer(self.data)
        self.assertTrue(self.app.refresh(list(config),'initial-good')['ok'])
    def tearDown(self):self.tmp.cleanup()
    def saved(self,name):
        with self.app.store.connect() as db:return unpack(db.execute('SELECT * FROM sources WHERE id=?',(name,)).fetchone())
    def test_schema_drift_retains_last_good_and_correction_creates_new_snapshot(self):
        invalid={'audit':[[],{}, {'repositories':None},{'repositories':[{'id':'one'}]}],
                 'metrics':[[],{}, {'ecosystem_snapshot':[]}],
                 'media':[[], {'cycle':[]},{'counts':'invalid'}]}
        for name,cases in invalid.items():
            before=self.saved(name);p=self.root/(name+'.json')
            for n,bad in enumerate(cases):
                p.write_text(json.dumps(bad));native=p.read_bytes()
                result=self.app.refresh([name],f'bad-{name}-{n}')
                self.assertFalse(result['ok']);self.assertEqual(result['results'][0]['error'],'source_schema_changed')
                old=self.saved(name);self.assertEqual(old['status'],'stale')
                self.assertEqual(old['watermark'],before['watermark']);self.assertEqual(old['body']['record_ids'],before['body']['record_ids'])
                self.assertEqual(p.read_bytes(),native)
            p.write_text(json.dumps({**self.valid[name],'owner_correction':1}))
            self.assertTrue(self.app.refresh([name],'fixed-'+name)['ok'])
            self.assertEqual(self.saved(name)['status'],'available')
            self.assertNotEqual(self.saved(name)['watermark'],before['watermark'])
    def test_duplicate_names_expand_exact_root_and_duplicate_ids_refuse(self):
        snap=self.app.sources.inspect('audit');a,b=snap['records']
        self.assertNotEqual(a['id'],b['id'])
        self.assertEqual(json.loads(expand(self.app.sources,a)['text'])['owner_root'],'/owner/one')
        self.assertEqual(json.loads(expand(self.app.sources,b)['text'])['owner_root'],'/owner/two')
        raw=self.valid['audit'];raw['repositories'][1]['id']='one'
        (self.root/'audit.json').write_text(json.dumps(raw))
        with self.assertRaises(Refusal) as e:self.app.sources.inspect('audit')
        self.assertEqual(e.exception.code,'source_schema_changed')
    def test_oversized_structured_record_is_not_truncated_into_invalid_json(self):
        old=self.saved('metrics');p=self.root/'metrics.json'
        p.write_text(json.dumps({'ecosystem_snapshot':{'metrics':{'long':'x'*12001}}}))
        result=self.app.refresh(['metrics'],'oversized-structured')
        self.assertEqual(result['results'][0]['error'],'source_limit')
        self.assertEqual(self.saved('metrics')['body']['record_ids'],old['body']['record_ids'])
        for ref in old['body']['record_ids']:self.assertIsInstance(json.loads(self.app.evidence_detail(ref)['excerpt']),dict)
    def test_changed_malformed_source_refuses_exact_expansion_before_projection(self):
        for name in self.valid:
            ev=self.app.sources.inspect(name)['records'][0]
            (self.root/(name+'.json')).write_text('[]')
            with self.assertRaises(Refusal) as e:expand(self.app.sources,ev)
            self.assertEqual(e.exception.code,'source_revision_changed')
    def test_absent_native_timestamp_remains_unknown(self):
        self.assertIsNone(self.app.sources.inspect('media')['records'][0]['source_time'])
    def test_malformed_board_payload_is_reported_as_a_source_failure(self):
        p=self.root/'events.ndjson';p.write_text(json.dumps({'type':'task_created','task_id':['wrong'],'payload':{}})+'\n')
        with self.assertRaises(Refusal) as e:Sources({'board':{'kind':'board','path':str(p)}}).inspect('board')
        self.assertEqual(e.exception.code,'source_schema_changed')

if __name__=='__main__':unittest.main()
