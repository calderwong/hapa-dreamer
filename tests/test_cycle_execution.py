"""Coordinator seams: real bounded capture child, media owner fixture and replay."""
import os
import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import test_capture_execution as capture_fixture
import test_media_ingest as media_fixture
import test_cycle as local_fixture
from dreamer import cycle, capture_plan
from dreamer.cycle_execution import Coordinator
from dreamer.store import Refusal, encoded, now


def source(app):
    with app.store.connect(write=True) as db:
        db.execute('INSERT OR IGNORE INTO sources VALUES(?,?,?,?,?,?)',
                   ('fixture','document','available','v1',now(),encoded({})))


@unittest.skip("Historical coupled-cycle contract retired 2026-11-30; independent owner and snapshot tests replace dispatch-from-dream acceptance")
class CaptureCoordinatorTests(unittest.TestCase):
    setUp = capture_fixture.CaptureExecutionTests.setUp
    spawn = capture_fixture.CaptureExecutionTests.spawn
    finish = capture_fixture.CaptureExecutionTests.finish

    def prepare_cycle(self, key='native-cycle-fixture'):
        source(self.app)
        return cycle.prepare(self.app, {'purpose':'Execute the connected capture', 'sources':['fixture'],
            'stages':[{'step':0,'action':'execute','request':self.p}, {'step':6,'action':'context'}]}, key)['run_id']

    def coordinator(self):
        return Coordinator(self.app,self.worker,SimpleNamespace(child=None))

    def test_real_capture_is_started_once_then_read_back(self):
        rid=self.prepare_cycle();c=self.coordinator();p={'run_id':rid}
        with self.spawn():first=c.continue_run(p,'coordinator-start-001')
        child=self.worker.child
        self.assertEqual(first['operation'],'capture_start')
        self.assertEqual(c.continue_run(p,'coordinator-start-001'),first)
        waiting=c.continue_run(p,'coordinator-wait-0001')
        self.assertEqual(waiting['child_id'],first['child_id'])
        self.assertIs(self.worker.child,child)
        self.finish()
        self.assertEqual(c.continue_run(p,'coordinator-read-0001')['accepted_step'],0)
        self.assertEqual(c.continue_run(p,'coordinator-next-0001')['state'],'completed_for_scope')
        self.assertTrue(self.app.store.verify_history()['ok'])
        with self.assertRaises(ProcessLookupError):os.kill(child.pid,0)

    def test_current_inventory_is_planned_once_and_executed_without_manual_selection(self):
        source(self.app)
        rid=cycle.prepare(self.app,{'purpose':'Capture current registered backlog','sources':['fixture'],
            'stages':[{'step':0,'action':'capture_current','request':{'seconds':30,'publish_reading':False}}]},'capture-current-cycle')['run_id']
        c=self.coordinator();p={'run_id':rid}
        with patch.object(capture_plan,'invoke',return_value=self.result) as preview:
            planned=c.continue_run(p,'capture-current-plan')
            self.assertEqual(planned['state'],'capture_planned')
            self.assertEqual(preview.call_count,1)
            self.assertEqual(c.continue_run(p,'capture-current-plan'),planned)
        with self.spawn(),patch.object(capture_plan,'invoke') as no_replan:
            started=c.continue_run(p,'capture-current-start')
            self.assertEqual(started['operation'],'capture_start')
            no_replan.assert_not_called()
        self.finish()
        current=capture_plan.configuration(self.app,'turns-ledger')
        # A code-only repair must reuse this completed capture; a changed owner
        # database remains a refusal, even with a complete saved receipt.
        with patch.object(capture_plan,'configuration',return_value={**current,'database':'/different/ledger.sqlite'}):
            refused=c.continue_run(p,'capture-changed-database')
            self.assertEqual(refused['error'],'capture_owner_changed')
            self.assertEqual(refused['failure_scope'],'stage')
        with patch.object(capture_plan,'configuration',return_value={**current,'code_digest':'c'*64}),patch.object(self.worker,'start') as no_recapture:
            cycle.control(self.app,{'run_id':rid,'action':'retry_stage','step':0,
                'reason':'Original owner database restored; compatible code-only repair reviewed.'},'capture-repaired-retry')
            self.assertEqual(c.continue_run(p,'capture-current-readback')['accepted_step'],0)
            no_recapture.assert_not_called()
        u=self.app.run(rid)['units'][0]['result']
        self.assertEqual(u['target_inventory']['files'],3)
        self.assertEqual(u['capture_preview'],planned['preview_id'])

    def test_already_completed_owner_is_labeled_reuse_without_dispatch(self):
        with self.spawn():existing=self.worker.start(self.p,'completed-before-cycle')
        self.finish();self.p={'run_id':existing['run_id'],'seconds':30}
        rid=self.prepare_cycle();c=self.coordinator()
        with patch.object(self.worker,'start') as start:
            c.continue_run({'run_id':rid},'reuse-complete-owner')
            start.assert_not_called()
        self.assertEqual(self.app.run(rid)['units'][0]['result']['origin'],'reused_owner')

    def test_finished_capture_with_gaps_is_not_restarted_or_accepted(self):
        rid=self.prepare_cycle();c=self.coordinator()
        with self.spawn():started=c.continue_run({'run_id':rid},'gap-start-capture')
        self.finish()
        with self.app.store.connect(write=True) as db:
            from dreamer.capture_execution import unit
            u=unit(db,started['child_id']);u['receipt']['latest']['status']='complete_with_gaps'
            u['receipt']['file_states']={'complete':2,'quarantined':1}
            u['receipt']['issues']=[{'ordinal':2,'error_code':'final_source_verification_failed'}]
            db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded(u),started['child_id']))
        with patch.object(self.worker,'start') as no_restart:
            self.assertEqual(c.continue_run({'run_id':rid},'gap-observe')['state'],'held')
            self.assertEqual(c.continue_run({'run_id':rid},'gap-other-work')['state'],'waiting_for_agent')
            no_restart.assert_not_called()
        u=self.app.run(rid)['units'][0]
        self.assertEqual(u['status'],'held')
        self.assertTrue(u['result']['execution_blocked'])
        self.assertEqual(u['result']['capture_issues'][0]['ordinal'],2)

    def test_lost_parent_commit_reuses_child_and_request_intent(self):
        rid=self.prepare_cycle();c=self.coordinator();p={'run_id':rid}
        original=c.save_native
        def fail(rid,uid,changes,key,accepted=False):
            if key.endswith(':result'):raise RuntimeError('lost parent result')
            return original(rid,uid,changes,key,accepted)
        with self.spawn(stall=True),patch.object(c,'save_native',side_effect=fail):
            with self.assertRaises(RuntimeError):c.continue_run(p,'coordinator-lost-0001')
        child=self.worker.child
        self.assertTrue(c.continue_run(p,'coordinator-lost-0001')['recovered'])
        result=c.continue_run(p,'coordinator-recover-01')
        self.assertIs(self.worker.child,child)
        self.assertEqual(result['operation'],'capture_start')
        c.control({'run_id':rid,'action':'pause'},'coordinator-pause-001')
        self.assertIsNone(self.worker.child);self.assertIsNotNone(child.poll())
        with self.assertRaises(Refusal):c.continue_run(p,'coordinator-paused-01')

    def test_pause_after_lost_parent_result_stops_the_exact_capture(self):
        rid=self.prepare_cycle();c=self.coordinator();original=c.save_native
        def fail(rid,uid,changes,key,accepted=False):
            if key.endswith(':result'):raise RuntimeError('lost parent result')
            return original(rid,uid,changes,key,accepted)
        with self.spawn(stall=True),patch.object(c,'save_native',side_effect=fail):
            with self.assertRaises(RuntimeError):c.continue_run({'run_id':rid},'pause-lost-start-01')
        child=self.worker.child
        c.control({'run_id':rid,'action':'pause'},'pause-lost-control-01')
        self.assertIsNone(self.worker.child)
        self.assertIsNotNone(child.poll())

    def test_only_one_cycle_owns_execution_and_direct_advance_cannot_fake_it(self):
        rid=self.prepare_cycle();other=self.prepare_cycle('native-cycle-second');c=self.coordinator()
        c.claim(rid)
        with self.assertRaisesRegex(Refusal,'existing supervised'):c.claim(other)
        with self.assertRaises(Refusal) as e:cycle.advance(self.app,{'run_id':rid,'step':0},'no-fake-native-complete')
        self.assertEqual(e.exception.code,'coordinator_required')
        c.control({'run_id':rid,'action':'cancel'},'coordinator-cancel-01')
        c.claim(other)


@unittest.skip("Historical coupled-cycle contract retired 2026-11-30; independent owner and snapshot tests replace dispatch-from-dream acceptance")
class MediaCoordinatorTests(unittest.TestCase):
    setUp=media_fixture.IngestTests.setUp
    native=media_fixture.IngestTests.native

    def test_existing_media_request_advances_and_parent_stop_owns_it(self):
        source(self.app);child=media_fixture.IngestTests.prepare(self)
        rid=cycle.prepare(self.app,{'purpose':'Advance existing media','sources':['fixture'],
            'stages':[{'step':7,'action':'execute','request':{'run_id':child}}]},'media-cycle-prepare')['run_id']
        c=Coordinator(self.app,SimpleNamespace(child=None),SimpleNamespace(child=None))
        c.continue_run({'run_id':rid},'media-cycle-prepare-action')
        c.continue_run({'run_id':rid},'media-cycle-dispatch-action')
        self.assertEqual([x[0] for x in self.calls],['prepare','dispatch'])
        c.control({'run_id':rid,'action':'pause'},'media-cycle-pause-action')
        self.assertEqual(self.calls[-1][0],'stop')
        self.assertEqual(self.app.run(child)['status'],'stopped')
        with self.assertRaises(Refusal):c.continue_run({'run_id':rid},'media-cycle-no-resume')

    def test_media_completion_requires_catalog_readback(self):
        source(self.app);child=media_fixture.IngestTests.prepare(self)
        rid=cycle.prepare(self.app,{'purpose':'Read back media','sources':['fixture'],
            'stages':[{'step':7,'action':'execute','request':{'run_id':child}}]},'media-cycle-readback')['run_id']
        c=Coordinator(self.app,SimpleNamespace(child=None),SimpleNamespace(child=None))
        for n in range(3):c.continue_run({'run_id':rid},f'media-continue-{n}')
        result=c.continue_run({'run_id':rid},'media-partial-outcome')
        self.assertEqual(result['state'],'held')
        self.assertNotEqual(self.app.run(rid)['units'][1]['status'],'accepted')


class LocalCoordinatorTests(unittest.TestCase):
    setUp=local_fixture.CycleTests.setUp
    def test_usable_local_work_advances_but_authored_work_stays_pending(self):
        rid=cycle.prepare(self.app,{'purpose':'Wait for meaningful thinking','sources':['intent'],
            'stages':[{'step':1,'action':'author'},{'step':11,'action':'dashboard'},{'step':6,'action':'context'}]},'local-coordinator-prepare')['run_id']
        c=Coordinator(self.app,SimpleNamespace(child=None),SimpleNamespace(child=None))
        result=c.continue_run({'run_id':rid},'local-coordinator-continue')
        self.assertEqual(result['state'],'waiting_for_agent')
        self.assertEqual(result['waiting_steps'],[1,11,6])
        self.assertNotEqual(self.app.run(rid)['status'],'completed_for_scope')
        self.assertEqual(c.continue_run({'run_id':rid},'local-coordinator-continue'),result)
