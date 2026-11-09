"""A failed stage must not stop unrelated work or erase unfinished scope."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import test_cycle as fixture
from dreamer import cycle
from dreamer.cycle_driver import Driver
from dreamer.cycle_execution import Coordinator
from dreamer.store import Refusal

class FailureIsolationTests(unittest.TestCase):
    setUp = fixture.CycleTests.setUp
    def prepare(self, stages):
        self.rid=cycle.prepare(self.app,{'purpose':'Continue useful independent work',
            'sources':['intent'],'source_refs':[self.ev],'stages':stages},'isolation-prepare')['run_id']
        self.coordinator=Coordinator(self.app,SimpleNamespace(child=None),SimpleNamespace(child=None))
        self.driver=Driver(self.coordinator)
    def tick(self):
        self.driver.next_poll=0; self.driver.poll(); self.assertIsNone(self.driver.fault)
    def unit(self, stage):
        return next(u for u in self.app.run(self.rid)['units'] if int(u['stage'])==stage)
    def report(self):
        return self.app.record(self.unit(6)['result']['outputs'][0]['id'])['body']
    def test_partial_report_refreshes_after_progress_without_completing_pending_work(self):
        self.prepare([{'step':9,'action':'author'},{'step':11,'action':'dashboard'},{'step':6,'action':'context'}])
        self.driver.start({'run_id':self.rid},'isolation-start'); self.tick()
        original=self.unit(6)['result']['outputs'][0]['id']
        self.assertEqual(self.report()['report_state'],'partial')
        self.assertIn(9,self.report()['unfinished_steps']); self.assertEqual(self.unit(9)['status'],'pending')
        self.assertEqual(self.app.run(self.rid)['status'],'running')
        before=self.app.store.verify_history(); self.tick(); self.tick()
        self.assertEqual(before,self.app.store.verify_history())
        cycle.advance(self.app,{'run_id':self.rid,'step':9,'records':[self.narrative]},'isolation-author')
        self.assertEqual(self.unit(6)['status'],'pending'); self.tick()
        self.assertEqual(self.app.run(self.rid)['status'],'completed_for_scope')
        self.assertNotEqual(original,self.unit(6)['result']['outputs'][0]['id'])
        self.assertEqual(self.report()['report_state'],'complete_for_scope')
        self.assertEqual(self.app.record(original)['body']['report_state'],'partial')
    def test_stage_error_continues_siblings_without_retrying_or_unblocking_dependents(self):
        saved=self.app.save_record({'kind':'finding','title':'Existing review','body':{'text':'Existing assessment'},'source_refs':[self.ev]},'isolation-finding')
        self.prepare([{'step':2,'action':'reuse','outputs':[saved]},{'step':9,'action':'author','depends_on':[2]},
                      {'step':11,'action':'dashboard'},{'step':6,'action':'context'}])
        self.driver.start({'run_id':self.rid},'failure-start'); original=cycle.advance; calls=[]
        def fail_selected(app,payload,key,**kwargs):
            calls.append(payload.get('step'))
            if payload.get('step')==2:raise Refusal('source_read_failed','Selected owner could not read its source.')
            return original(app,payload,key,**kwargs)
        with patch.object(cycle,'advance',side_effect=fail_selected):
            self.tick(); self.assertTrue(self.app.run(self.rid)['execution_driver']['enabled'])
            self.assertEqual(self.unit(2)['status'],'held')
            self.driver=Driver(self.coordinator); self.tick(); self.tick()
        self.assertEqual(calls.count(2),1); self.assertEqual(self.unit(11)['status'],'accepted')
        self.assertEqual(self.unit(6)['status'],'accepted'); self.assertEqual(self.unit(9)['status'],'pending')
        self.assertEqual(self.report()['report_state'],'partial'); self.assertIn(2,self.report()['unfinished_steps'])
        with self.assertRaises(Refusal):
            cycle.advance(self.app,{'run_id':self.rid,'step':9,'records':[self.narrative]},'dependent-must-wait')
        self.assertNotEqual(self.app.run(self.rid)['status'],'completed_for_scope')
    def test_parent_pause_still_blocks_partial_report(self):
        self.prepare([{'step':9,'action':'author'},{'step':6,'action':'context'}])
        cycle.control(self.app,{'run_id':self.rid,'action':'pause'},'isolation-pause')
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':self.rid,'step':6},'paused-context')
        self.assertEqual(self.unit(6)['status'],'pending')
