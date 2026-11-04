import json
from pathlib import Path
import tempfile
import unittest
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal
from dreamer import truth


class TruthTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-truth-');self.root=Path(self.tmp.name);Store(self.root/'data').initialize()
        self.source=self.root/'audit.json'
        self.raw={'generated_at':'2026-01-01T00:00:00Z','runtime_observed_at':None,'repositories':[
            {'id':i,'name':'Shared name','path':'/fixture/'+i,'exists':True,'observed_at':'2026-01-01T00:00:00Z',
             'git':{'head':'a'*40,'state':'dirty'},'docs':{'score':100,'score_kind':'structure only','declared_status_evidence':[{'file':'README','line':1,'text':'A proposal'}]},'runtime':{'state':'not-probed'}} for i in ['first','second']]}
        self.source.write_text(json.dumps(self.raw));(self.root/'data/sources.json').write_text(json.dumps({'repository-observatory':{'kind':'repository_audit','path':str(self.source)}}))
        self.app=Dreamer(self.root/'data');self.app.refresh(['repository-observatory'],'truth-initial');self.first=truth.catalog(self.app)['items'][0]
    def tearDown(self):self.tmp.cleanup()
    def review(self,text='An unresolved claim'):
        return {'kind':'truth_review','title':'Source challenge','source_refs':[self.first['evidence_id']],
                'body':{'entity_id':self.first['entity_id'],'evidence_id':self.first['evidence_id'],'dimension':'source',
                        'disposition':'challenge','text':text,'reason':'No deployment proof in this dated record.','author':'Fixture reviewer'}}
    def test_dimensions_do_not_promote_declarations_scores_or_missing_probes(self):
        cells={c['dimension']:c for c in self.first['cells']}
        self.assertEqual(cells['source']['state'],'source_observed');self.assertEqual(cells['documentation']['value']['score'],100)
        for d in ['fixture','deployment','runtime','work','acceptance']:self.assertEqual(cells[d]['state'],'unknown')
        self.assertEqual(cells['runtime']['source_observed_at'],None)
        registry=truth.registry(self.app);self.assertIsNone(registry['global_completion'])
        self.assertEqual(next(r for r in registry['items'] if r['source_id']=='productivity-metrics')['adoption'],'unavailable')
    def test_same_name_roots_remain_distinct_and_paging_refuses_changed_scope(self):
        data=truth.catalog(self.app,limit=1);second=truth.catalog(self.app,after=data['next_cursor'],watermark=data['watermark'])['items'][0]
        self.assertNotEqual(self.first['entity_id'],second['entity_id']);self.assertEqual(self.first['identity_status'],'unresolved_same_name')
        self.raw['repositories'][0]['git']['head']='b'*40;self.source.write_text(json.dumps(self.raw));self.app.refresh(['repository-observatory'],'truth-next')
        with self.assertRaises(Refusal) as e:truth.catalog(self.app,after=data['next_cursor'],watermark=data['watermark'])
        self.assertEqual(e.exception.code,'truth_scope_changed')
    def test_corrections_preserve_original_revisions_and_contradictory_reviews(self):
        original=self.source.read_bytes();payload=self.review();saved=self.app.save_record(payload,'truth-review-one')
        conflicting=self.review('A different reading remains unresolved.');self.app.save_record(conflicting,'truth-review-two')
        payload=self.review('A clarified challenge.');payload.update(id=saved['id'],expected_revision=1);self.app.save_record(payload,'truth-review-edited')
        r=truth.detail(self.app,self.first['evidence_id']);self.assertEqual(len(r['reviews']),2)
        self.assertEqual(self.app.record(saved['id'],1)['body']['text'],'An unresolved claim')
        self.assertEqual(self.source.read_bytes(),original)
        self.raw['repositories'][0]['git']['head']='c'*40;self.source.write_text(json.dumps(self.raw));self.app.refresh(['repository-observatory'],'truth-new-observation')
        current=next(e for e in truth.catalog(self.app)['items'] if e['entity_id']==self.first['entity_id'])
        new=truth.detail(self.app,current['evidence_id']);self.assertEqual(len(new['observations']),2)
        self.assertTrue(all(r['applicability']=='another_observation_requires_review' for r in new['reviews']))
        old=truth.detail(self.app,self.first['evidence_id']);self.assertEqual(next(c for c in old['cells'] if c['dimension']=='source')['value']['source_revision'],'a'*40)
    def test_name_only_or_retargeted_review_and_kind_changes_refuse(self):
        payload=self.review();payload['body']['entity_id']='Shared name'
        with self.assertRaises(Refusal):self.app.save_record(payload,'truth-name-only')
        saved=self.app.save_record(self.review(),'truth-bound-review');payload=self.review();payload.update(id=saved['id'],expected_revision=1);payload['body']['dimension']='acceptance'
        with self.assertRaises(Refusal):self.app.save_record(payload,'truth-target-change')
        payload['kind']='finding'
        with self.assertRaises(Refusal):self.app.save_record(payload,'truth-kind-change')
    def test_stale_snapshot_keeps_old_evidence_and_withdrawal_hides_review(self):
        self.app.save_record(self.review(),'truth-review-before-hold');self.source.unlink();self.app.refresh(['repository-observatory'],'truth-unavailable')
        self.assertEqual(truth.catalog(self.app)['items'][0]['snapshot_status'],'stale')
        self.app.store.mutation('truth-test-restrict',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.first['evidence_id'],)) and {'ok':True}))
        with self.assertRaises(Refusal):truth.detail(self.app,self.first['evidence_id'])
        self.assertEqual(len(truth.catalog(self.app)['items']),1)
        self.assertEqual(self.app.records('truth_review')['items'][0]['title'],'Restricted authored record')


if __name__=='__main__':unittest.main()
