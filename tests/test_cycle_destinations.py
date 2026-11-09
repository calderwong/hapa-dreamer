import unittest
from unittest.mock import patch
from dreamer import cycle, cycle_destinations as destinations
from dreamer.store import Refusal
import test_cycle as fixtures

class DestinationTests(unittest.TestCase):
    setUp=fixtures.CycleTests.setUp
    prepare=fixtures.CycleTests.prepare

    def test_missing_native_delivery_prevents_success_and_new_output_invalidates(self):
        rid=self.prepare([{'step':9,'action':'author'},{'step':10,'action':'author'},{'step':11,'action':'dashboard'},{'step':6,'action':'context'}])
        cycle.advance(self.app,{'run_id':rid,'step':10,'outputs':[self.cardset]},'link-set')
        r=cycle.advance(self.app,{'run_id':rid,'step':11},'read-destinations')
        self.assertIsNone(r['accepted_step'])
        self.assertEqual(r['destinations']['owners'][0]['state'],'waiting')
        self.assertEqual(r['destinations']['local'][0]['state'],'current')
        self.assertEqual(r,cycle.advance(self.app,{'run_id':rid,'step':11},'read-destinations'))
        cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'new-content')
        self.assertEqual(next(u for u in self.app.run(rid)['units'] if u['stage']=='11')['status'],'pending')

    def test_local_readback_distinguishes_newer_head_and_keeps_full_context(self):
        rid=self.prepare([{'step':9,'action':'author'},{'step':11,'action':'dashboard'},{'step':6,'action':'context'}])
        saved=cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'local-save')['outputs'][0]
        self.app.save_record({**self.narrative,'id':saved['id'],'expected_revision':1,'title':'Updated continuity'},'new-head')
        r=cycle.advance(self.app,{'run_id':rid,'step':11},'compare-heads')
        self.assertEqual(r['destinations']['counts']['changed'],1)
        context=cycle.advance(self.app,{'run_id':rid,'step':6},'context-readback')
        body=self.app.record(context['outputs'][0]['id'])['body']
        self.assertEqual(body['report_state'],'partial')
        self.assertEqual(next(s for s in body['stages'] if s['step']==11)['destinations']['counts']['changed'],1)

    def test_failed_native_check_is_once_and_independent_context_continues(self):
        rid=self.prepare([{'step':11,'action':'dashboard'},{'step':6,'action':'context'}])
        report={'schema':'test','basis':'same','local':[],'sources':[],
            'owners':[{'binding':'exact','run_id':'knowledge:test','kind':'knowledge_delivery','state':'waiting'}]}
        with patch.object(destinations,'inventory',side_effect=lambda *args:{**report,'owners':[dict(r) for r in report['owners']]}), patch('dreamer.knowledge.advance',side_effect=Refusal('offline','Owner unavailable')) as check:
            first=cycle.advance(self.app,{'run_id':rid,'step':11},'native-read')
            second=cycle.advance(self.app,{'run_id':rid,'step':11},'native-read-again')
            self.assertEqual(check.call_count,1)
            self.assertEqual(first['destinations']['owners'][0]['state'],'failed')
            self.assertEqual(second['destinations']['owners'][0]['state'],'failed')
        self.assertEqual(cycle.advance(self.app,{'run_id':rid,'step':6},'independent-context')['accepted_step'],6)
