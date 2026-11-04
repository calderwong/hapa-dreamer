import copy,json,os,subprocess,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
import test_story as fixtures
from dreamer.service import Dreamer
from dreamer.store import Refusal
from dreamer import research

class ResearchTests(unittest.TestCase):
    setUp=fixtures.StoryTests.setUp
    tearDown=fixtures.StoryTests.tearDown
    base=fixtures.StoryTests.base
    gap=fixtures.StoryTests.gap
    brief=fixtures.StoryTests.brief
    def start(self,seconds=90,passes=3):
        gap=self.app.save_record(self.gap(),'research-fixture-gap');p=self.brief(gap);p['body']['allowance'].update(seconds=seconds,deadline=__import__('datetime').datetime.fromtimestamp(time.time()+3600,__import__('datetime').timezone.utc).isoformat());p['body']['passes']=p['body']['passes']*passes
        brief=self.app.save_record(p,'research-fixture-brief');return research.prepare(self.app,{'brief_id':brief['id'],'brief_revision':1},'prepare-research-fixture')
    def result(self,claim):
        return {'run_id':claim['run_id'],'pass_id':claim['pass_id'],'lease_id':claim['lease_id'],'source_refs':[self.ref],'summary':'The original source declares preservation; operational proof is absent.','uncertainty_resolved':'Declaration identified.','limitations':'Fixture source only.','next_uncertainty':'Verify implementation.','claims':[{'text':'The document contains the intention.','basis':'source_observation','applicability':'Source content only.','source_refs':[self.ref]}],'challenge':{'disposition':'none_found','method':'Inspected the entire fixture for contrary statements.','result':'No contrary statement in this bounded source.','source_refs':[self.ref]}}
    def dossier(self):
        r=self.result({'run_id':'x','pass_id':'1','lease_id':'x'})
        return {'answer':'Source intention found; implementation remains unknown.','confidence_basis':'Exact original fixture text, no runtime evidence.','implications':'Do not claim deployed utility.','alternatives_tradeoffs':'Seek source implementation before further inference.','stop_reason':'Finite selected passes complete.','disposition':'answered','source_refs':[self.ref],'claims':r['claims'],'challenge':r['challenge'],'competing_explanations':['A declaration may precede or follow implementation.'],'remaining_gaps':['Runtime not observed.'],'recommendations':['Inspect actual implementation.']}
    def test_two_process_interruptions_preserve_results_and_charges(self):
        if os.environ.get('HAPA_DREAMER_ROLE'):self.fail('Orchestrator may not run in a worker role')
        run=self.start();worker=Path(__file__).with_name('research_interrupt_worker.py');children=[]
        for i in range(2):
            req={'run_id':run['run_id'],'worker':'Fixture child','lease_seconds':10};job={'claim':req,'claim_key':'interrupt-claim-'+str(i),'submit_key':'interrupt-submit-'+str(i),'output':self.result({'run_id':'','pass_id':'','lease_id':''})};path=self.root/('job-'+str(i)+'.json');path.write_text(json.dumps(job));child=None
            try:
                child=subprocess.Popen([sys.executable,'-B',str(worker),str(self.data),str(path)],cwd=worker.parents[1],env={'PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1','HAPA_DREAMER_ROLE':'research-interruption-fixture'},stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE);children.append(child);code=child.wait(timeout=5);self.assertEqual(code,73,child.stderr.read().decode())
            finally:
                if child and child.poll() is None:
                    child.terminate()
                    try:child.wait(timeout=2)
                    except subprocess.TimeoutExpired:child.kill();child.wait(timeout=2)
                if child and child.stderr:child.stderr.close()
            app=Dreamer(self.data);c=research.claim(app,req,job['claim_key']);research.submit(app,self.result(c),job['submit_key']);state=app.run(run['run_id']);self.assertEqual(state['research_telemetry']['accepted_passes'],i+1);self.assertEqual(state['research_telemetry']['charged_seconds'],10*(i+1))
        self.assertTrue(all(c.poll()==73 for c in children));self.assertTrue(self.app.store.verify_history()['ok'])
    def test_expired_reconciled_claim_preserves_checkpoint_and_never_resets_budget(self):
        run=self.start(seconds=20,passes=1);p={'run_id':run['run_id'],'worker':'Fixture','lease_seconds':10};c=research.claim(self.app,p,'checkpoint-claim');research.submit(self.app,self.result(c),'save-checkpoint',checkpoint=True)
        with patch('dreamer.research.time.time',return_value=c['deadline']+1):
            with self.assertRaises(Refusal):research.submit(self.app,self.result(c),'expired-submit')
            self.assertEqual(Dreamer(self.data).run(run['run_id'])['effective_state'],'lease_expired_needs_reconciliation')
            research.control(self.app,{'run_id':run['run_id'],'action':'reconcile','reason':'Fixture interruption inspected; no worker remains.'},'reconcile-expired')
            c2=research.claim(Dreamer(self.data),p,'second-claim')
        self.assertEqual(len(c2['retained_checkpoints']),1);self.assertEqual(self.app.run(run['run_id'])['research_telemetry']['charged_seconds'],20)
        research.control(self.app,{'run_id':run['run_id'],'action':'pause','reason':'Pause after inspection.'},'research-pause')
        research.control(self.app,{'run_id':run['run_id'],'action':'resume','reason':'Resume same saved scope.'},'research-resume')
        with self.assertRaises(Refusal) as e:research.claim(self.app,p,'third-claim-blocked')
        self.assertEqual(e.exception.code,'research_budget_exhausted')
        with self.assertRaises(Refusal):research.prepare(self.app,{'brief_id':self.app.run(run['run_id'])['manifest']['brief']['id'],'brief_revision':1},'reset-run-refused')
    def test_dossier_atomically_finishes_and_replays_without_gap_closure(self):
        run=self.start(passes=1);c=research.claim(self.app,{'run_id':run['run_id'],'worker':'Fixture','lease_seconds':10},'claim-dossier');research.submit(self.app,self.result(c),'submit-dossier')
        p={'run_id':run['run_id'],'title':'Cited fixture dossier','dossier':self.dossier()};saved=research.finish(self.app,p,'finish-dossier');self.assertEqual(saved,research.finish(Dreamer(self.data),p,'finish-dossier'));r=self.app.record(saved['id']);self.assertEqual(r['body']['gap_state'],'unchanged');self.assertEqual(r['body']['delivery'],'local_dossier_only');self.assertEqual(self.app.run(run['run_id'])['status'],'completed')
        self.app.store.mutation('withdraw-research-source',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        with self.assertRaises(Refusal):self.app.run(run['run_id'])
        with self.assertRaises(Refusal):self.app.record(saved['id'])
        summary=next(x for x in self.app.runs()['items'] if x['id']==run['run_id'])
        self.assertEqual(summary['research_telemetry']['accepted_passes'],1)
        self.assertEqual(summary['visibility']['category'],'restriction')
        self.assertNotEqual(summary['purpose'],'Verify the capability')
        from dreamer.visibility import snapshot
        self.assertTrue(any(x['id']==run['run_id'] for x in snapshot(self.app)['affected']))
    def test_policy_and_claim_quality_refuse_without_partial_acceptance(self):
        run=self.start(passes=1);p={'run_id':run['run_id'],'worker':'Fixture','lease_seconds':10}
        with self.assertRaises(Refusal):research.claim(self.app,{**p,'additional_provider_cost_usd':1},'unapproved-provider')
        c=research.claim(self.app,p,'policy-claim');bad=self.result(c);bad['claims'][0]['source_refs']=[]
        with self.assertRaises(Refusal):research.submit(self.app,bad,'uncited-finding')
        self.assertEqual(self.app.run(run['run_id'])['research_telemetry']['accepted_passes'],0)
        self.source.write_text('Source changes are separately observed.');self.app.sources.config['source']['title']='Changed route metadata'
        with self.assertRaises(Refusal):research.submit(self.app,self.result(c),'changed-policy')
        self.assertEqual(self.app.overview()['runs'][0]['visibility']['code'],'source_route_changed')

    def test_oversize_checkpoint_and_invalid_dossier_leave_accepted_state_intact(self):
        run=self.start(passes=1);c=research.claim(self.app,{'run_id':run['run_id'],'worker':'Fixture','lease_seconds':10},'bounded-claim')
        large=self.result(c)
        for k in ['summary','uncertainty_resolved','limitations','next_uncertainty']:large[k]='x'*6000
        large['claims'][0]['text']='y'*4000
        with self.assertRaises(Refusal) as e:research.submit(self.app,large,'oversize-checkpoint',checkpoint=True)
        self.assertEqual(e.exception.code,'research_size_limit')
        self.assertEqual(self.app.run(run['run_id'])['research_telemetry']['checkpoints'],0)
        research.submit(self.app,self.result(c),'bounded-submit')
        b=self.dossier();b['claims']=['unstructured']
        with self.assertRaises(Refusal):research.finish(self.app,{'run_id':run['run_id'],'title':'Invalid','dossier':b},'malformed-dossier')
        self.assertEqual(self.app.run(run['run_id'])['status'],'awaiting_dossier')
    def test_early_stop_is_inconclusive_and_preserves_omitted_passes(self):
        run=self.start();c=research.claim(self.app,{'run_id':run['run_id'],'worker':'Fixture','lease_seconds':10},'early-claim');research.submit(self.app,self.result(c),'early-submit');p={'run_id':run['run_id'],'title':'Partial research','dossier':self.dossier()}
        with self.assertRaises(Refusal):research.finish(self.app,p,'premature-answer')
        p['dossier']['disposition']='inconclusive';r=research.finish(self.app,p,'inconclusive-dossier');self.assertEqual(self.app.record(r['id'])['body']['omitted_passes'],['2','3'])

if __name__=='__main__':unittest.main()
