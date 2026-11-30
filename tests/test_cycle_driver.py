"""Continuation lifecycle: real local results and existing native fixture seams."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import test_cycle as local
import test_cycle_media as media
import test_cycle_execution as execution
from dreamer import cycle, media_ingest
from dreamer.cycle_driver import Driver
from dreamer.cycle_execution import Coordinator


class DriverTests(unittest.TestCase):
    setUp = local.CycleTests.setUp

    def ready(self):
        self.rid = cycle.prepare(self.app, {'purpose': 'Complete useful authored work', 'sources': ['intent'],
            'source_refs': [self.ev], 'stages': [{'step': 9, 'action': 'author'},
            {'step': 11, 'action': 'dashboard'}, {'step': 6, 'action': 'context'}]}, 'driver-cycle')['run_id']
        self.coordinator = Coordinator(self.app, SimpleNamespace(child=None), SimpleNamespace(child=None))
        self.driver = Driver(self.coordinator)

    def state(self):
        return self.app.run(self.rid)['execution_driver']

    def tick(self):
        self.driver.next_poll = 0
        self.driver.poll()
        self.assertIsNone(self.driver.fault)

    def test_passive_until_started_waits_without_writes_then_finishes_on_agent_result(self):
        self.ready()
        before = self.app.store.verify_history()
        self.tick()
        self.assertEqual(before, self.app.store.verify_history())
        self.driver.start({'run_id': self.rid}, 'driver-start')
        self.tick()
        self.assertEqual(self.state()['state'], 'waiting_for_agent')
        before = self.app.store.verify_history()
        with patch.object(self.coordinator, 'continue_run') as no_dispatch:
            self.tick(); self.tick()
            no_dispatch.assert_not_called()
        self.assertEqual(before, self.app.store.verify_history())
        cycle.advance(self.app, {'run_id': self.rid, 'step': 9, 'records': [self.narrative]}, 'driver-author')
        self.tick()
        self.assertFalse(self.state()['enabled'])
        self.assertEqual(self.state()['state'], 'completed_for_scope')
        self.assertEqual(len(self.app.records(kind='narrative_entry')['items']), 1)
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_parent_pause_survives_restart_and_resume_requires_explicit_start(self):
        self.ready(); self.driver.start({'run_id': self.rid}, 'pause-start')
        self.coordinator.control({'run_id': self.rid, 'action': 'pause'}, 'pause-driver')
        self.driver = Driver(self.coordinator)
        self.tick()
        self.assertFalse(self.state()['enabled'])
        self.coordinator.control({'run_id': self.rid, 'action': 'resume'}, 'resume-driver')
        with patch.object(self.coordinator, 'continue_run') as no_dispatch:
            self.tick(); no_dispatch.assert_not_called()
        self.driver.start({'run_id': self.rid}, 'explicit-restart-driver')
        self.tick()
        self.assertEqual(self.state()['state'], 'waiting_for_agent')

    def test_error_stops_without_retries_and_explicit_start_keeps_saved_progress(self):
        self.ready(); self.driver.start({'run_id': self.rid}, 'error-start')
        with patch.object(self.coordinator, 'continue_run', side_effect=RuntimeError('owner unavailable')) as fail:
            self.tick(); self.tick()
            self.assertEqual(fail.call_count, 1)
        self.assertFalse(self.state()['enabled'])
        self.assertIn('owner unavailable', self.state()['last_result']['reason'])
        self.driver.start({'run_id': self.rid}, 'reviewed-start')
        self.tick()
        self.assertEqual(self.state()['state'], 'waiting_for_agent')

    def test_two_lost_driver_commits_reuse_saved_coordinator_request(self):
        self.ready(); self.driver.start({'run_id': self.rid}, 'lost-start')
        original = self.app.store.mutation
        def interrupt(key, *args, **kwargs):
            if key.endswith(':driver-result'):
                raise RuntimeError('lost driver result')
            return original(key, *args, **kwargs)
        for _ in range(2):
            self.driver = Driver(self.coordinator)
            with patch.object(self.app.store, 'mutation', side_effect=interrupt):
                self.driver.poll()
            self.assertEqual(self.driver.fault, 'lost driver result')
        self.driver = Driver(self.coordinator)
        self.tick()
        self.assertEqual(self.state()['serial'], 1)
        self.assertEqual(self.state()['state'], 'waiting_for_agent')
        self.assertTrue(self.app.store.verify_history()['ok'])


@unittest.skip("Historical coupled-cycle contract retired 2026-11-30; independent owner and snapshot tests replace dispatch-from-dream acceptance")
class NativeDriverTests(unittest.TestCase):
    setUp = execution.CaptureCoordinatorTests.setUp
    spawn = execution.CaptureCoordinatorTests.spawn
    finish = execution.CaptureCoordinatorTests.finish
    prepare_cycle = execution.CaptureCoordinatorTests.prepare_cycle

    def test_same_real_capture_handle_is_polled_once_and_next_tick_is_rate_limited(self):
        rid = self.prepare_cycle()
        c = Coordinator(self.app, self.worker, SimpleNamespace(child=None)); d = Driver(c)
        d.start({'run_id': rid}, 'native-driver-start')
        with self.spawn(stall=True):
            d.poll()
        child = self.worker.child
        self.assertIsNotNone(child)
        with patch.object(c, 'continue_run', wraps=c.continue_run) as cont:
            d.poll(); cont.assert_not_called()
        d.next_poll = 0; d.poll()
        self.assertIs(self.worker.child, child)
        self.assertIsNone(d.fault)
        c.control({'run_id': rid, 'action': 'pause'}, 'native-driver-pause')
        self.assertIsNotNone(child.poll())
        d.next_poll = 0; d.poll()
        self.assertFalse(self.app.run(rid)['execution_driver']['enabled'])


@unittest.skip("Historical coupled-cycle contract retired 2026-11-30; independent owner and snapshot tests replace dispatch-from-dream acceptance")
class PopulationDriverTests(unittest.TestCase):
    setUp = media.PopulationTests.setUp
    native = media.PopulationTests.native
    setup_round = media.PopulationTests.setup_round
    complete = media.PopulationTests.complete

    def test_releases_then_advances_frozen_population_and_holds_at_metadata_boundary(self):
        self.setup_round(); self.complete(self.first, 0, 2, registered=True)
        d = Driver(self.c); d.start({'run_id': self.rid}, 'population-driver-start')
        receipt = self.app.run(self.first)['media_ingest']['receipt']
        receipt['launch']['registered'] = False
        with patch.object(media_ingest, 'invoke', return_value=receipt):
            d.poll()
        d.next_poll = 0; d.poll()
        result = self.app.run(self.rid)['execution_driver']
        second = result['last_result']['child_id']
        self.assertNotEqual(second, self.first)
        self.complete(second, 2, 4)
        d.next_poll = 0; d.poll()
        self.assertIsNone(d.fault)
        state = self.app.run(self.rid)['execution_driver']
        self.assertTrue(state['enabled'])
        self.assertEqual(state['last_result']['failure_scope'], 'stage')
        self.assertEqual(state['last_result']['media_population']['cursor'], 4)
        with patch.object(media_ingest, 'invoke') as no_retry:
            d.next_poll = 0; d.poll()
            d.next_poll = 0; d.poll()
            no_retry.assert_not_called()
        self.assertTrue(self.app.store.verify_history()['ok'])
