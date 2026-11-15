import unittest
from unittest.mock import patch
from test_cycle import CycleTests
from dreamer import agent_work,cycle
from dreamer.store import Refusal

class AgentWorkTests(unittest.TestCase):
    setUp=CycleTests.setUp
    prepare=CycleTests.prepare
    def start(self):
        rid=self.prepare([{'step':9,'action':'author'},{'step':6,'action':'context'}])
        claim=agent_work.claim(self.app,{'run_id':rid,'step':9,'worker':'fixture-agent'},'agent-test-claim')
        p={'run_id':rid,'step':9,'worker':'fixture-agent','claim_id':claim['claim_id'],'input_digest':claim['input_digest']}
        return rid,p
    def test_atomic_submission_replay_and_readable_output(self):
        rid,p=self.start();payload={**p,'summary':'A usable narrative is saved.','result':{'records':[self.narrative]}}
        before=len(self.app.records()['items']);original=self.app.store.event
        def fail(db,kind,data,key):
            if kind=='cycle.agent_submit':raise RuntimeError('interrupt before commit')
            return original(db,kind,data,key)
        with patch.object(self.app.store,'event',side_effect=fail),self.assertRaises(RuntimeError):agent_work.submit(self.app,payload,'agent-test-submit')
        self.assertEqual(len(self.app.records()['items']),before)
        result=agent_work.submit(self.app,payload,'agent-test-submit')
        self.assertEqual(result,agent_work.submit(self.app,payload,'agent-test-submit'))
        self.assertEqual(len(self.app.records()['items']),before+1)
        self.assertEqual(self.app.record(result['outputs'][0]['id'])['body']['text'],self.narrative['body']['text'])
        self.assertEqual(agent_work.read(self.app,rid,9)['work']['state'],'submitted')
        self.assertTrue(self.app.store.verify_history()['ok'])
    def test_claim_stop_release_and_checkpoint_resume(self):
        rid,p=self.start()
        with self.assertRaises(Refusal):agent_work.claim(self.app,{'run_id':rid,'step':9,'worker':'other'},'agent-conflict')
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'agent-bypass')
        agent_work.checkpoint(self.app,{**p,'summary':'Completed source reading; writing conclusion.'},'agent-checkpoint')
        cycle.control(self.app,{'run_id':rid,'action':'pause'},'agent-pause')
        with self.assertRaises(Refusal):agent_work.submit(self.app,{**p,'summary':'done','result':{'records':[self.narrative]}},'agent-paused-submit')
        agent_work.release(self.app,{**p,'reason':'Handoff to next reader.'},'agent-release')
        cycle.control(self.app,{'run_id':rid,'action':'resume'},'agent-resume')
        claim=agent_work.claim(self.app,{'run_id':rid,'step':9,'worker':'next-agent'},'agent-next-claim')
        self.assertEqual(claim['work']['checkpoint'],'Completed source reading; writing conclusion.')
        self.assertEqual(claim['work']['previous_claim'],p['claim_id'])
    def test_changed_input_requires_reconciliation(self):
        rid,p=self.start()
        cycle.advance(self.app,{'run_id':rid,'step':8},'agent-upstream-reconcile')
        with self.assertRaises(Refusal) as e:agent_work.submit(self.app,{**p,'summary':'done','result':{'records':[self.narrative]}},'agent-stale-submit')
        self.assertEqual(e.exception.code,'agent_inputs_changed')

    def test_packet_reuses_check_within_operation_but_next_request_checks_again(self):
        rid=self.prepare([{'step':9,'action':'author'}])
        query={'run_id':rid,'step':9,'worker':'fixture-agent'}
        with patch.object(cycle,'permission',wraps=cycle.permission) as checks:
            claim=agent_work.claim(self.app,query,'one-check-claim')
            self.assertEqual(checks.call_count,1)
        payload={**query,'claim_id':claim['claim_id'],'input_digest':claim['input_digest'],
                 'summary':'Reading complete; writing the result.'}
        with patch.object(cycle,'permission',wraps=cycle.permission) as checks:
            agent_work.checkpoint(self.app,payload,'one-check-checkpoint')
            self.assertEqual(checks.call_count,1)
        # Nothing is cached across requests, including native access changes.
        with patch.object(cycle,'permission',side_effect=Refusal('restricted','Changed owner access.')):
            with self.assertRaises(Refusal) as error:
                agent_work.checkpoint(self.app,payload,'changed-owner-access')
            self.assertEqual(error.exception.code,'restricted')

    def test_downstream_context_refresh_does_not_invalidate_claim(self):
        rid=self.prepare([{'step':9,'action':'author'},{'step':6,'action':'context'}])
        cycle.advance(self.app,{'run_id':rid,'step':8},'context-test-upstream-ready')
        claim=agent_work.claim(self.app,{'run_id':rid,'step':9,'worker':'fixture-agent'},'context-test-claim')
        p={'run_id':rid,'step':9,'worker':'fixture-agent','claim_id':claim['claim_id'],'input_digest':claim['input_digest']}
        # The real driver can save partial context while Narrative stays open.
        cycle.advance(self.app,{'run_id':rid,'step':6},'context-during-authorship')
        pack=agent_work.read(self.app,rid,9)
        self.assertEqual(pack['input_digest'],p['input_digest'])
        self.assertIn(6,[x['step'] for x in pack['prior_results']])
        result=agent_work.submit(self.app,{**p,'summary':'Saved despite a downstream context refresh.',
            'result':{'records':[self.narrative]}},'agent-context-independent-submit')
        self.assertEqual(result['agent_state'],'submitted')


class AgentBatchTests(unittest.TestCase):
    setUp=CycleTests.setUp
    prepare=CycleTests.prepare
    def test_new_inputs_and_partial_batches_keep_original_manifest_and_outputs(self):
        rid=self.prepare([{'step':9,'action':'author'}]);original=self.app.run(rid)['manifest']
        (self.root/'intent.md').write_text('New source material arrived after this dream began.')
        self.app.refresh(['intent'],'fresh-input-refresh')
        ev=next(e['id'] for e in self.app.evidence()['items'] if e['id']!=self.ev)
        p={'run_id':rid,'step':9,'source_refs':[ev],'reason':'Newly captured material.','scope':'First reading batch; the remaining source population is still open.'}
        saved=agent_work.inputs(self.app,p,'fresh-input-attach')
        self.assertEqual(saved,agent_work.inputs(self.app,p,'fresh-input-attach'))
        for i in range(2):
            claim=agent_work.claim(self.app,{'run_id':rid,'step':9,'worker':'fixture-agent'},'batch-claim-'+str(i))
            self.assertIn(ev,[e['id'] for e in claim['evidence']])
            with self.assertRaises(Refusal):agent_work.inputs(self.app,p,'no-input-change-during-claim-'+str(i))
            record={**self.narrative,'title':'New chapter '+str(i),'source_refs':[ev]}
            result=agent_work.submit(self.app,{'run_id':rid,'step':9,'worker':'fixture-agent','claim_id':claim['claim_id'],'input_digest':claim['input_digest'],'summary':'New readable prose saved; stage remains open.','result':{'records':[record],'finish_stage':False,'remaining_work':'Read and cultivate remaining source batches.'}},'batch-submit-'+str(i))
            self.assertIsNone(result['accepted_step'])
            self.assertEqual(len(result['outputs']),i+1)
        state=agent_work.read(self.app,rid,9)
        self.assertEqual(state['stage_state'],'pending');self.assertEqual(len(state['completed_batches']),2)
        self.assertEqual(self.app.run(rid)['manifest'],original)
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_large_pickup_keeps_selected_input_and_pages_complete_history(self):
        from dreamer.store import encoded
        rid=self.prepare([{'step':9,'action':'author'}])
        with self.app.store.connect(write=True) as db:
            u=next(u for u in cycle.units(db,rid) if u['stage']=='9')
            batches=[{'id':'batch:'+str(i),'scope':'x'*2000,'reason':'retained','source_refs':[self.ev],'sources':[],'goals':[],'at':'2026-11-08'} for i in range(100)]
            u['result']['input_batches']=batches
            u['result']['active_input_batch']='batch:5'
            agent_work.save_unit(db,rid,u)
        pack=agent_work.read(self.app,rid,9)
        self.assertEqual(pack['history']['input_count'],100)
        self.assertEqual(pack['input_batches'][0]['id'],'batch:5')
        self.assertLess(len(encoded(pack)),128*1024)
        restored=[];cursor=0
        while cursor is not None:
            page=agent_work.history(self.app,rid,9,cursor,16,pack['history']['watermark'])
            restored+=page['input_batches'];cursor=page['next_cursor']
        self.assertEqual(restored,batches)
