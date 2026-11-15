import copy,json,time,unittest
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from dreamer import research,research_sources,lineage,knowledge
from dreamer.service import Dreamer
from dreamer.store import Refusal
import test_research as fixtures

class ExternalResearchTests(unittest.TestCase):
    setUp=fixtures.ResearchTests.setUp
    tearDown=fixtures.ResearchTests.tearDown
    base=fixtures.ResearchTests.base
    gap=fixtures.ResearchTests.gap
    brief=fixtures.ResearchTests.brief
    result=fixtures.ResearchTests.result
    dossier=fixtures.ResearchTests.dossier
    def start(self,external=True):
        g=self.app.save_record(self.gap(),'external-gap');p=self.brief(g)
        p['body']['source_policy']['external_research']=external
        p['body']['allowance'].update(seconds=600,deadline=(datetime.now(timezone.utc)+timedelta(hours=1)).isoformat())
        b=self.app.save_record(p,'external-brief');run=research.prepare(self.app,{'brief_id':b['id'],'brief_revision':1},'external-prepare')
        return research.claim(self.app,{'run_id':run['run_id'],'worker':'Fixture researcher','lease_seconds':300},'external-claim')
    def citation(self,c):
        return {k:c[k] for k in ['run_id','pass_id','lease_id']}|{'citation':{'url':'https://example.org/original#limit','title':'Original bounded design','publisher':'Example Standards','author':'Example author','publication_date':None,'version':'v1','retrieved_at':datetime.now(timezone.utc).isoformat(),'location':'Limits section','content':'The specification requires a bounded input.','content_kind':'quotation','availability':'available','retention_basis':'Short quoted evidence for private research.','primary_source_basis':'Original standard publisher; fixture only.','independence_group':'example-original-v1','applicability':'Input admission behavior, not measured deployed enforcement.','limitations':'Synthetic example; no web request performed.'}}
    def test_citation_to_pass_dossier_export_and_replay(self):
        c=self.start();p=self.citation(c);saved=research.cite(self.app,p,'cite-original')
        before=self.app.store.verify_history();self.assertEqual(research.cite(Dreamer(self.data),p,'cite-original'),saved)
        again=research.cite(self.app,p,'same-content-new-key');self.assertTrue(again['reused']);self.assertEqual(before,self.app.store.verify_history())
        ev=self.app.evidence_detail(saved['id']);self.assertEqual(ev['locator']['collector'],'Fixture researcher')
        self.assertEqual(self.app.expand_evidence(ev['id'])['text'],p['citation']['content'])
        self.assertIn(ev['id'],[x['id'] for x in self.app.evidence(source=saved['source_id'])['items']])
        result=self.result(c);result['source_refs']=[ev['id']];result['claims'][0]['source_refs']=[ev['id']];result['challenge']['source_refs']=[ev['id']]
        research.submit(self.app,result,'external-result');d=self.dossier();d.update(source_refs=[ev['id']],claims=result['claims'],challenge=result['challenge'])
        r=research.finish(self.app,{'run_id':c['run_id'],'title':'External evidence dossier','dossier':d},'external-finish');record=self.app.record(r['id'])
        exported=knowledge.render(record,'Fixture researcher',[ev]);self.assertIn(p['citation']['url'],exported);self.assertIn('retrieved_at',exported);self.assertNotIn(p['citation']['content'],exported)
        with self.app.store.connect() as db:lineage.require_current(self.app,db,{'kind':'record',**{k:r[k] for k in ['id','revision']}})
    def test_frozen_policy_and_expired_claim_do_not_admit(self):
        c=self.start(False);before=self.app.store.verify_history()
        with self.assertRaises(Refusal) as e:research.cite(self.app,self.citation(c),'no-external')
        self.assertEqual(e.exception.code,'external_research_out_of_scope');self.assertEqual(before,self.app.store.verify_history())
    def test_retained_citation_survives_expiry_and_does_not_reset_allowance(self):
        c=self.start();p=self.citation(c);saved=research.cite(self.app,p,'before-expiry');before=self.app.store.verify_history()
        with patch('dreamer.research.time.time',return_value=c['deadline']+1):
            with self.assertRaises(Refusal):research.cite(self.app,{**p,'citation':{**p['citation'],'content':'Later content.'}},'after-expiry')
        self.assertEqual(before,self.app.store.verify_history());self.assertEqual(Dreamer(self.data).evidence_detail(saved['id'])['excerpt'],p['citation']['content'])
        self.assertEqual(self.app.run(c['run_id'])['research_telemetry']['charged_seconds'],300)

    def test_retained_research_flows_into_authoring_without_native_registration(self):
        from dreamer import cycle,agent_work
        c=self.start();saved=research.cite(self.app,self.citation(c),'author-citation')
        rid=cycle.prepare(self.app,{'purpose':'Use recovered research in a chapter',
            'sources':['source'],'source_refs':[self.ref],
            'stages':[{'step':9,'action':'author'}]},'research-author-cycle')['run_id']
        selection={'run_id':rid,'step':9,'source_refs':[saved['id']],
            'reason':'Synthesize retained research.','scope':'Exact saved observation; no new network work.'}
        batch=agent_work.inputs(self.app,selection,'research-author-input')
        self.assertEqual(batch['batch']['sources'][0]['kind'],'external_research')
        claim=agent_work.claim(self.app,{'run_id':rid,'step':9,'worker':'Fixture author'},'research-author-claim')
        result=agent_work.submit(self.app,{'run_id':rid,'step':9,'worker':'Fixture author',
            'claim_id':claim['claim_id'],'input_digest':claim['input_digest'],
            'summary':'Research is readable in Narrative.','result':{'records':[{
                'kind':'narrative_entry','title':'A bounded input','source_refs':[saved['id']],
                'body':{'text':'The retained specification describes a bounded input.','layer':'interpretive'}}],
                'finish_stage':False,'finish_input':True,'remaining_work':'Other sources remain.'}},'research-author-submit')
        self.assertEqual(self.app.record(result['outputs'][0]['id'])['source_refs'],[saved['id']])
        with self.app.store.connect(write=True) as db:
            db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(saved['id'],))
        with self.assertRaises(Refusal):agent_work.read(self.app,rid,9)

    def test_research_authoring_refuses_mismatched_owner(self):
        from dreamer import cycle,agent_work
        c=self.start();saved=research.cite(self.app,self.citation(c),'wrong-owner-citation')
        rid=cycle.prepare(self.app,{'purpose':'Research reuse','sources':['source'],
            'source_refs':[self.ref],'stages':[{'step':9,'action':'author'}]},'wrong-owner-cycle')['run_id']
        with self.app.store.connect(write=True) as db:
            db.execute('UPDATE evidence SET source_id=? WHERE id=?',('external:wrong-owner',saved['id']))
        with self.assertRaises(Refusal):agent_work.inputs(self.app,{'run_id':rid,'step':9,
            'source_refs':[saved['id']],'reason':'Reuse','scope':'Saved evidence'},'wrong-owner-input')
    def test_revision_and_retraction_preserve_exact_prior_observation(self):
        c=self.start();p=self.citation(c);a=research.cite(self.app,p,'original');p['citation'].update(availability='retracted',content_kind='metadata_only',content='The publisher marks this specification retracted.')
        b=research.cite(self.app,p,'retracted');self.assertNotEqual(a['id'],b['id']);self.assertEqual(self.app.evidence_detail(a['id'])['locator']['availability'],'available')
        with self.app.store.connect() as db:
            nodes,_=lineage.analyze(self.app,db);self.assertEqual(nodes['evidence|'+a['id']]['state'],'needs_review')
        self.assertEqual(self.app.evidence_detail(b['id'])['locator']['availability'],'retracted')
    def test_failed_commit_and_wrong_brief_cannot_fabricate_admission(self):
        c=self.start();p=self.citation(c);before=self.app.store.verify_history()
        with patch.object(self.app.store,'event',side_effect=RuntimeError('before commit')):
            with self.assertRaises(RuntimeError):research.cite(self.app,p,'interrupted-citation')
        self.assertEqual(before,self.app.store.verify_history());self.assertEqual(self.app.evidence(kind='external_research')['items'],[])
        saved=research.cite(self.app,p,'interrupted-citation');ev=self.app.evidence_detail(saved['id']);m=self.app.run(c['run_id'])['manifest'];other=copy.deepcopy(m);other['brief']['id']='different-brief'
        self.assertTrue(research_sources.admitted(ev,m));self.assertFalse(research_sources.admitted(ev,other))
    def test_observation_cap_and_late_commit_keep_earlier_citations(self):
        c=self.start();p=self.citation(c)
        for i in range(32):
            item={**p,'citation':{**p['citation'],'location':'Section '+str(i)}}
            research.cite(self.app,item,'bounded-citation-'+str(i))
        before=self.app.store.verify_history()
        with self.assertRaises(Refusal) as e:research.cite(self.app,p,'citation-over-cap')
        self.assertEqual(e.exception.code,'external_citation_limit');self.assertEqual(before,self.app.store.verify_history())
        self.assertTrue(research.cite(self.app,item,'reuse-at-cap')['reused'])

    def test_title_is_versioned_and_expired_validation_rolls_back(self):
        c=self.start();p=self.citation(c);a=research.cite(self.app,p,'title-original')
        changed={**p,'citation':{**p['citation'],'title':'Corrected title'}}
        b=research.cite(self.app,changed,'title-corrected');self.assertNotEqual(a['id'],b['id'])
        before=self.app.store.verify_history()
        with patch('dreamer.research.time.time',side_effect=[time.time(),c['deadline']]):
            with self.assertRaises(Refusal) as e:research.cite(self.app,{**p,'citation':{**p['citation'],'location':'New section'}},'late-validation')
        self.assertEqual(e.exception.code,'research_lease_expired');self.assertEqual(before,self.app.store.verify_history())

    def test_url_and_time_validation(self):
        c=self.start();p=self.citation(c)
        for url in ['http://example.org','https://localhost/a','https://127.0.0.1/a','https://user:secret@example.org/a','javascript:alert(1)','https://example.org/\nsecret','https://bad_host.example/a','https://[::1]/a','https://example.org:444/a']:
            with self.subTest(url=url):
                with self.assertRaises(Refusal):research.cite(self.app,{**p,'citation':{**p['citation'],'url':url}},'invalid-'+str(len(url)))
        self.assertEqual(research_sources.public_url('https://[2606:4700:4700::1111]/a'),'https://[2606:4700:4700::1111]/a')
        p['citation']['retrieved_at']=(datetime.now(timezone.utc)+timedelta(days=1)).isoformat()
        with self.assertRaises(Refusal):research.cite(self.app,p,'future-citation')
