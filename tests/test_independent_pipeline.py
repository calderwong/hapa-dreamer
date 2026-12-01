import unittest
from unittest.mock import Mock
from tests import test_cycle
from dreamer import cycle
from dreamer.cycle_execution import Coordinator
from dreamer.store import Refusal
from dreamer.store import encoded
from dreamer.cycle_driver import Driver


class IndependentPipelineTests(unittest.TestCase):
    setUp=test_cycle.CycleTests.setUp
    prepare=test_cycle.CycleTests.prepare

    def test_operator_hold_blocks_all_dream_execution_routes(self):
        from dreamer import pipeline_lanes
        rid=self.prepare([{'step':9,'action':'author'}])
        coordinator=Coordinator(self.app,Mock(),Mock())
        driver=Driver(coordinator)
        driver.start({'run_id':rid},'start-before-hold')
        before=self.app.run(rid)['units']
        (self.app.store.root/'dream-hold.json').write_text('{"held":true,"reason":"Complete backups and Ornith first"}')
        for action in (lambda:driver.start({'run_id':rid},'held-start'),
                       lambda:coordinator.continue_run({'run_id':rid},'held-continue'),
                       lambda:cycle.advance(self.app,{'run_id':rid},'held-advance')):
            with self.assertRaises(Refusal) as exc:action()
            self.assertEqual(exc.exception.code,'dreaming_held')
        driver.poll()
        self.assertTrue(pipeline_lanes.read(self.app)['dream_hold']['held'])
        self.assertEqual(self.app.run(rid)['units'],before)

    def test_new_dream_cannot_dispatch_backup_or_capture(self):
        for action in ('execute','capture_current'):
            with self.assertRaises(Refusal) as exc:
                self.prepare([{'step':0,'action':action}])
            self.assertEqual(exc.exception.code,'independent_queue_required')
        rid=self.prepare([{'step':9,'action':'author'}])
        self.assertEqual(self.app.run(rid)['manifest']['pipeline_policy'],'independent-snapshot-v1')
        self.assertFalse(self.app.run(rid)['manifest']['native_dispatch'])

    def test_automatic_continuation_does_not_compile_pending_authorship(self):
        rid=self.prepare([{'step':9,'action':'author'},{'step':11,'action':'dashboard'},{'step':6,'action':'context'}])
        capture,artwork=Mock(),Mock()
        Coordinator(self.app,capture,artwork).continue_run({'run_id':rid},'coalesced-continuation')
        for unit in self.app.run(rid)['units']:
            if unit['stage'] in ('11','6'):
                self.assertEqual(unit['status'],'pending')
                self.assertEqual(unit['result']['outputs'],[])
        self.assertEqual(capture.mock_calls,[])
        self.assertEqual(artwork.mock_calls,[])

    def test_saved_legacy_driver_stops_without_touching_native_owner(self):
        rid=self.prepare([{'step':0,'action':'author'}])
        # A historical saved manifest predates the new preparation contract.
        with self.app.store.connect(write=True) as db:
            saved=cycle.row(db,rid)['manifest'];saved['native_dispatch']=True
            for plan in saved['stages']:
                if plan['step']==0:plan['action']='execute'
            db.execute('UPDATE runs SET manifest=? WHERE id=?',(encoded(saved),rid))
        capture,artwork=Mock(child=None),Mock(child=None)
        coordinator=Coordinator(self.app,capture,artwork)
        driver=Driver(coordinator);driver.start({'run_id':rid},'legacy-driver-start')
        driver.poll()
        self.assertFalse(self.app.run(rid)['execution_driver']['enabled'])
        with self.assertRaises(Refusal) as exc:coordinator.continue_run({'run_id':rid},'legacy-no-dispatch')
        self.assertEqual(exc.exception.code,'independent_queue_required')
        self.assertEqual(capture.mock_calls,[])
        self.assertEqual(artwork.mock_calls,[])
