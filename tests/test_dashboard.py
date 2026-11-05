import unittest
from unittest.mock import patch
from dreamer.dashboard import project
import test_intentions as intention_fixtures
import test_domain as domain_fixtures
import test_work as work_fixtures


class DashboardTests(unittest.TestCase):
    setUp = domain_fixtures.DomainTests.setUp
    tearDown = domain_fixtures.DomainTests.tearDown
    goal = intention_fixtures.IntentionTests.goal
    review = intention_fixtures.IntentionTests.review

    def test_exact_edition_outcomes_and_read_only_overview(self):
        goal = self.app.save_record(self.goal(), 'dashboard-intention')
        body = self.review(goal)
        body['body']['sections']['observed_results'] = {'disposition': 'documented', 'claims': [{
            'text': 'One exact source was inspected.', 'basis': 'direct_observation',
            'source_refs': [self.ref], 'observed_at': '2026-02-01T00:00:00Z',
            'time_note': 'Inspection time.', 'verification': {'verifier': 'Fixture reviewer',
            'method': 'Read source.', 'scope': 'One source.', 'limitations': 'No user acceptance.'}}]}
        review = self.app.save_record(body, 'dashboard-review')
        before = self.app.store.verify_history()
        result = self.app.overview()['dashboard']
        self.assertEqual(before, self.app.store.verify_history())
        item = result['intentions'][0]
        self.assertEqual(item['review']['id'], review['id'])
        self.assertEqual(item['outcomes']['observed_results']['claims'][0]['source_refs'], [self.ref])
        self.assertEqual(item['acceptance'], 'not_established_by_history_review')
        update = self.goal(status='superseded', change_reason='New direction.', change_evidence=[self.ref])
        update.update(id=goal['id'], expected_revision=1)
        self.app.save_record(update, 'dashboard-intention-revised')
        item = self.app.overview()['dashboard']['intentions'][0]
        self.assertEqual(item['assessment'], 'earlier_edition_only')
        self.assertIsNone(item['review'])
        self.assertEqual(item['earlier_review']['id'], review['id'])
        self.assertEqual(item['outcomes']['observed_results']['claims'], [])

    def test_withdrawn_evidence_cannot_leak_output_or_joined_claims(self):
        goal = self.app.save_record(self.goal(), 'dashboard-private-goal')
        self.app.save_record(self.review(goal), 'dashboard-private-review')
        self.app.store.mutation('dashboard-restrict', {}, lambda db: (
            db.execute('UPDATE evidence SET restricted=1 WHERE id=?', (self.ref,)) and {'ok': True}))
        result = self.app.overview()['dashboard']
        self.assertEqual(result['intentions'], [])
        self.assertEqual(result['recent_outputs'], [])
        self.assertEqual(result['scope']['records']['all']['unavailable'], 2)
        self.assertEqual(result['scope']['records']['history_review']['unavailable'], 1)

    def test_same_title_is_not_a_join_and_bounded_selection_is_explicit(self):
        one = self.app.save_record(self.goal(), 'dashboard-first-goal')
        two = self.app.save_record(self.goal(), 'dashboard-second-goal')
        self.app.save_record(self.review(one), 'dashboard-first-review')
        result = self.app.overview()['dashboard']
        by_id = {item['id']: item for item in result['intentions']}
        self.assertEqual(by_id[two['id']]['assessment'], 'no_review_in_selection')
        # Count exceeds the inspected set: no false claim of a complete census.
        rows = self.app.records(limit=100)['items']
        with patch.object(self.app, 'records', return_value={'items': rows}):
            result = project(self.app, {'goal': 150}, [], [])
        self.assertEqual(result['scope']['records']['all']['outside_selection'], 147)

    def test_run_attention_uses_effective_state(self):
        result = project(self.app, {}, [], [{'id': 'run-1', 'status': 'running',
                         'effective_state': 'expired', 'purpose': 'Expired review'}])
        self.assertEqual(result['attention'][0]['state'], 'expired')


class DashboardBoardTests(unittest.TestCase):
    setUp = work_fixtures.WorkTests.setUp
    tearDown = work_fixtures.WorkTests.tearDown
    write = work_fixtures.WorkTests.write

    def test_work_keeps_exact_snapshot_dependencies_and_read_does_not_refresh(self):
        native = self.log.read_bytes()
        initial = self.app.overview()['dashboard']
        self.assertEqual(self.log.read_bytes(), native)
        a = next(t for t in initial['next_work'] if t['id'] == 'a')
        self.assertEqual(a['unmet_dependencies'], ['b'])
        self.assertEqual(a['source_id'], 'board')
        self.events.append({'type': 'task_moved', 'task_id': 'b', 'payload': {'to': 'done'}})
        self.write()
        # Overview reads the saved watermark until an explicit source refresh.
        self.assertEqual(self.app.overview()['dashboard']['boards'][0]['watermark'], initial['boards'][0]['watermark'])
        self.app.refresh(['board'], 'dashboard-board-new')
        newer = self.app.overview()['dashboard']
        self.assertNotEqual(newer['boards'][0]['watermark'], initial['boards'][0]['watermark'])
        self.assertEqual([t['id'] for t in newer['next_work']], ['a'])
        self.assertEqual(newer['next_work'][0]['unmet_dependencies'], [])
        self.assertEqual(newer['boards'][0]['columns']['done'], 1)


if __name__ == '__main__':
    unittest.main()
