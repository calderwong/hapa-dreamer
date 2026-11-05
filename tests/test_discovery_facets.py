import unittest
from unittest.mock import patch
import test_discovery,test_semantic
from dreamer import discovery as d,native_discovery as native,semantic
from dreamer.store import Refusal

class FacetTests(unittest.TestCase):
    def setUp(self):
        self.f=test_discovery.DiscoveryTests();self.f.setUp();self.addCleanup(self.f.doCleanups);self.app=self.f.app
        self.item=self.app.save_record(self.f.payload('Shared fact',body={'text':'A scoped contribution.','layer':'factual','author':'Declared agent','model':'Declared model','priority':'p0','tags':['memory','evidence'],'project_id':'project:fixture','objectives':[]}), 'facet-source-entry')
    def test_declared_facets_and_literal_ranking(self):
        r=d.search(self.app,{'q':'Shared fact','sort':'relevance'})
        self.assertEqual(r['items'][0]['id'],self.item['id']);self.assertEqual(r['items'][0]['relevance'],100)
        for k,v in [('actor','Declared agent'),('model','Declared model'),('priority','p0'),('tag','memory'),('project','project:fixture')]:
            page=d.search(self.app,{k:v});self.assertEqual([i['id'] for i in page['items']],[self.item['id']])
        self.assertEqual(d.search(self.app,{'sort':'priority'})['items'][0]['id'],self.item['id'])
        self.assertNotIn(self.item['id'],[i['id'] for i in d.search(self.app,{'actor':d.UNKNOWN})['items']])
        self.assertIn('not proven human',r['facet_meaning'])
    def test_dates_missing_metadata_and_criteria_replay(self):
        r=d.search(self.app,{'date_kind':'capture_time','from':'2020-01-01'});self.assertEqual(r['items'],[]);self.assertEqual(r['unknown_dates_before_date_filter'],3)
        q={'actor':'Declared agent','tag':'evidence','date_kind':'update_time','sort':'priority'}
        report=d.search(self.app,q);self.assertEqual(len(report['items']),1)
        saved=d.save(self.app,{'mode':'query','criteria':q,'title':'Declared work','author':'Fixture'},'saved-facet-query')
        self.assertEqual(d.detail(self.app,saved['id'])['criteria'],d.criteria(q))
        with self.assertRaises(Refusal):d.search(self.app,{**q,'actor':'different'},after=1,watermark=report['watermark'])
        cohort=d.save(self.app,{'mode':'cohort','criteria':q,'title':'Exact declared work','author':'Fixture','watermark':report['watermark'],'members':[d.target(report['items'][0])]},'saved-facet-cohort')
        self.assertEqual(d.detail(self.app,cohort['id'])['items'][0]['id'],self.item['id'])
    def test_source_family_uses_explicit_attribution_profile(self):
        import json
        with self.app.store.connect(write=True) as db:
            loc=json.loads(db.execute('SELECT locator FROM evidence WHERE id=?',(self.f.ref,)).fetchone()[0])
            loc['attribution_profile']={'harness':'Declared harness','human_identity':None}
            db.execute('UPDATE evidence SET locator=? WHERE id=?',(json.dumps(loc),self.f.ref))
        r=d.search(self.app,{'family':'Declared harness'})
        self.assertEqual([i['id'] for i in r['items']],[self.f.ref])
        self.assertEqual(r['items'][0]['facets']['actor'],[])

    def test_restricted_metadata_never_enters_facets(self):
        with patch.object(self.app,'check_evidence',side_effect=Refusal('source_restricted','Held',403)):
            r=d.search(self.app,{})
        self.assertEqual(r['items'],[]);self.assertEqual(r['facets']['actor'],[]);self.assertEqual(r['facets']['model'],[])
    def test_queue_model_comes_from_authorized_run(self):
        design=self.app.save_record({'kind':'card_design','title':'Keeper','source_refs':[self.f.ref],'body':{'name':'Keeper','description':'Record evidence','flavor_text':'Hold the thread','abilities':[],'parameters':[],'no_parameters_reason':'None','image_prompt':'A keeper'}},'facet-design')
        cs=self.app.save_record({'kind':'card_set','title':'Keeper set','source_refs':[self.f.ref],'body':{'members':[{'id':design['id'],'revision':1}]}},'facet-card-set')
        run=self.app.prepare_card_run({'set_id':cs['id'],'set_revision':1,'model':'chosen-model'},'facet-run')
        r=d.search(self.app,{'type':'queue','model':'chosen-model','run':run['run_id'],'queue_state':'needs_design_review'})
        self.assertEqual(len(r['items']),1)

class ConceptSearchTests(unittest.TestCase):
    def setUp(self):
        self.f=test_semantic.SemanticTests();self.f.setUp();self.addCleanup(self.f.tearDown);self.app=self.f.app
    def test_concept_membership_reaches_nonmatching_source(self):
        a=native.search(self.app,'turns-ledger','General',mode='concepts',limit=1)
        self.assertIn('membership',a['mode']);self.assertIn('not embedding',a['sort'])
        topic=semantic.resolve(self.app.sources,'turns-ledger',a['items'][0]['id'])
        self.assertTrue(topic['members']);self.assertNotIn('General',topic['members'][0]['name'])
        self.assertEqual(topic['members'][0]['pointer'],self.f.pointer('CH'))
        chapter=semantic.resolve(self.app.sources,'turns-ledger',topic['members'][0]['pointer'])
        self.assertEqual(chapter['members'][0]['edition'],self.f.ed)
    def test_concept_level_and_policy_bind_pagination(self):
        a=native.search(self.app,'turns-ledger','',mode='concepts',limit=1)
        with self.assertRaises(Refusal):native.search(self.app,'turns-ledger','',a['next_cursor'],a['watermark'],1,mode='concepts',level='chapters')
        self.f.flag_source()
        with self.assertRaises(Refusal):native.search(self.app,'turns-ledger','',a['next_cursor'],a['watermark'],1,mode='concepts')
        r=native.search(self.app,'turns-ledger',self.f.sensitive,mode='concepts',level='chapters')
        self.assertEqual(r['items'],[]);self.assertTrue(r['visibility']['excluded'])
        self.assertEqual(r['visibility']['excluded'][0]['rule_owner'],'Dreamer semantic reader')
