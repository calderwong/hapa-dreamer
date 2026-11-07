import unittest
import test_cycle as fixture
from dreamer import cycle
from dreamer.execution_flow import view

class ExecutionFlowTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.CycleTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
    def test_saved_dependencies_and_new_output_are_read_without_writes(self):
        f=self.f;rid=f.prepare(f.stages());before=f.app.store.verify_history()
        first=view(f.app,rid)
        self.assertEqual(first['order'],cycle.ORDER)
        self.assertEqual([s['step'] for s in first['steps']],cycle.ORDER)
        self.assertIn({'from':9,'to':10,'kind':'dependency'},first['edges'])
        self.assertFalse(next(s for s in first['steps'] if s['step']==10)['execution']['dependencies_ready'])
        self.assertEqual(before,f.app.store.verify_history())
        cycle.advance(f.app,{'run_id':rid,'step':9,'records':[f.narrative]},'flow-fixture-advance')
        second=view(f.app,rid);stage=next(s for s in second['steps'] if s['step']==9)
        self.assertEqual(stage['execution']['state'],'accepted');self.assertEqual(len(stage['execution']['outputs']),1)
        self.assertTrue(next(s for s in second['steps'] if s['step']==10)['execution']['dependencies_ready'])
    def test_capability_map_and_cycle_paging(self):
        f=self.f
        for i in range(3):f.prepare(f.stages(),key='flow-page-'+str(i))
        page=view(f.app,limit=2);last=view(f.app,after=page['next_after'],limit=2)
        self.assertEqual(page['total_cycles'],3);self.assertEqual(len(last['cycles']),1)
        self.assertIsNone(page['run']);self.assertEqual(page['edges'],[])
        self.assertFalse(any('execution' in s for s in page['steps']))
