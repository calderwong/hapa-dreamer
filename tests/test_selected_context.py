import contextlib
import io
import json
import unittest
from unittest.mock import patch
import test_discovery as fixtures
from dreamer import discovery
from dreamer.store import Refusal, encoded


class SelectedContextTests(unittest.TestCase):
    setUp = fixtures.DiscoveryTests.setUp
    payload = fixtures.DiscoveryTests.payload
    freeze = fixtures.DiscoveryTests.freeze

    def test_selected_editions_and_original_watermarks_survive_new_heads(self):
        report = discovery.search(self.app, {'type': 'record'})
        _, frozen = self.freeze(report)
        self.app.save_record(self.payload('Later revision', id=self.entry['id'], expected_revision=1), 'selected-context-revise')
        before = self.app.store.verify_history()
        packet = self.app.context('Continue this review', 48000, frozen['id'], 'Verify the selected claim against its original evidence.')
        self.assertEqual(before, self.app.store.verify_history())
        item = packet['selection']['items'][0]
        self.assertEqual(item['revision'], 1)
        self.assertEqual(item['title'], 'First chronicle')
        self.assertEqual(packet['selection']['source_watermarks'], frozen['source_watermarks'])
        self.assertEqual(packet['latest_by_kind']['narrative_entry']['revision'], 2)
        self.assertEqual(packet['next_action_basis'], 'caller_proposed_not_execution_authority')
        self.assertEqual(packet['serialized_bytes'], len(encoded(packet).encode()))
        self.assertEqual(len(packet['stages']), 12)

    def test_restriction_keeps_identity_without_selected_content(self):
        _, frozen = self.freeze(discovery.search(self.app, {'type': 'record'}))
        self.app.store.mutation('selected-context-restrict', {}, lambda db: (
            db.execute('UPDATE evidence SET restricted=1 WHERE id=?', (self.ref,)) and {'ok': True}))
        packet = self.app.context(selection_id=frozen['id'])
        selected = packet['selection']
        self.assertEqual(selected['selected_count'], 1)
        self.assertEqual(selected['available_count'], 0)
        self.assertEqual(selected['items'][0]['id'], self.entry['id'])
        self.assertIn('visibility', selected['items'][0])
        self.assertNotIn('First chronicle', encoded(selected['items']))
        self.assertNotIn('Shared fact with caveat', encoded(packet))

    def test_query_not_cohort_and_missing_selection_refuse(self):
        query = discovery.save(self.app, {'mode':'query', 'title':'Saved criteria', 'author':'Fixture', 'criteria':{}}, 'context-query-only')
        for selection in [query['id'], 'discovery:missing']:
            with self.assertRaises(Refusal):self.app.context(selection_id=selection)
        for kwargs in [{'purpose':''}, {'purpose':'x'*501}, {'next_action':'x'*2001}]:
            with self.assertRaises(Refusal):self.app.context(**kwargs)

    def test_selection_is_mandatory_under_budget_pressure(self):
        for n in range(15):
            self.app.save_record(self.payload('Entry '+str(n)), 'context-selected-many-'+str(n))
        _, frozen = self.freeze(discovery.search(self.app, {'type':'record'}))
        full = self.app.context(selection_id=frozen['id'], max_bytes=48000)
        shorter = self.app.context(selection_id=frozen['id'], max_bytes=full['serialized_bytes']-600)
        self.assertEqual(shorter['selection']['items'], full['selection']['items'])
        self.assertLess(len(shorter['output_refs']), len(full['output_refs']))
        with self.assertRaises(Refusal):self.app.context(selection_id=frozen['id'], max_bytes=1024)

    def test_cli_uses_identical_frozen_membership(self):
        from dreamer.__main__ import main
        _, frozen = self.freeze(discovery.search(self.app, {'type':'record'}))
        stream = io.StringIO()
        with patch('sys.argv', ['dreamer','--data',str(self.data),'context','--selection-id',frozen['id'],'--purpose','Continue selected evidence','--max-bytes','48000']), contextlib.redirect_stdout(stream):
            main()
        packet = json.loads(stream.getvalue())
        self.assertEqual(packet['selection']['id'], frozen['id'])
        self.assertEqual(packet['selection']['items'][0]['revision'], 1)


if __name__ == '__main__':unittest.main()
