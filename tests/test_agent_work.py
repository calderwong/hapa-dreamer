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
