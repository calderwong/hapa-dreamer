import copy
import unittest
from dreamer import cycle
from dreamer.store import Refusal, encoded
import test_cycle as fixtures


class BriefingTests(unittest.TestCase):
    setUp = fixtures.CycleTests.setUp
    prepare = fixtures.CycleTests.prepare

    def handoff(self):
        self.rid = self.prepare([{'step': 9, 'action': 'author'}, {'step': 6, 'action': 'context'}])
        cycle.advance(self.app, {'run_id': self.rid, 'step': 9, 'records': [self.narrative]}, 'briefing-lore')
        out = cycle.advance(self.app, {'run_id': self.rid, 'step': 6}, 'briefing-context')
        self.original = self.app.record(out['outputs'][0]['id'])
        return {'id': self.original['id'], 'expected_revision': 1, 'kind': 'context', 'title': self.original['title'],
                'source_refs': self.original['source_refs'], 'body': {**copy.deepcopy(self.original['body']), 'briefing': {
                    'summary': 'One source-linked creative entry was saved; it is Lore, not an observed event.',
                    'remaining': 'No artwork or native publication has occurred.',
                    'next_action': 'Review the saved Lore before selecting a Card design.',
                    'author': 'Fixture reviewer', 'basis_steps': [9]}}}

    def test_amendment_retains_frozen_cycle_and_exact_old_edition_with_replay(self):
        p = self.handoff(); before = self.app.run(self.rid)
        saved = self.app.save_record(p, 'briefing-amendment')
        head = self.app.store.verify_history()
        self.assertEqual(saved, self.app.save_record(p, 'briefing-amendment'))
        self.assertEqual(head, self.app.store.verify_history())
        original = self.app.record(self.original['id'], 1)
        current = self.app.record(saved['id'])
        self.assertEqual(original['digest'], self.original['digest'])
        self.assertEqual(current['revision'], 2)
        self.assertEqual(current['body']['stages'], original['body']['stages'])
        self.assertEqual(self.app.run(self.rid)['units'], before['units'])
        self.assertLessEqual(len(encoded(current['body']).encode()), 24000)
        with self.assertRaises(Refusal) as e: self.app.save_record(p, 'stale-briefing')
        self.assertEqual(e.exception.code, 'stale_revision')

    def test_frozen_facts_cannot_be_rewritten_or_detached(self):
        p = self.handoff(); before = self.app.store.verify_history()
        for field, value in [('stages', []), ('targets', []), ('cycle_id', 'different'), ('schema', 'untyped'), ('generated_at', 'new')]:
            edited = copy.deepcopy(p); edited['body'][field] = value
            with self.assertRaises(Refusal): self.app.save_record(edited, 'briefing-tamper-'+field)
        edited = copy.deepcopy(p); edited['source_refs'] = []
        with self.assertRaises(Refusal): self.app.save_record(edited, 'briefing-detach-source')
        self.assertEqual(before, self.app.store.verify_history())

    def test_basis_and_whole_packet_limits_preserve_existing_acceptance(self):
        p = self.handoff(); before = self.app.store.verify_history()
        for field, value in [('summary', 'word '*501), ('author', ' '), ('basis_steps', [6]), ('basis_steps', [2]), ('basis_steps', [9, 9]), ('basis_steps', [True])]:
            edited = copy.deepcopy(p); edited['body']['briefing'][field] = value
            with self.assertRaises(Refusal): self.app.save_record(edited, 'briefing-invalid-'+field)
        # Character limits alone do not bound UTF-8 bytes: the whole packet does.
        edited = copy.deepcopy(p); edited['body']['briefing'].update(summary='🪷'*5999, remaining='界'*1999, next_action='界'*1999)
        with self.assertRaises(Refusal) as e: self.app.save_record(edited, 'briefing-byte-limit')
        self.assertEqual(e.exception.code, 'context_limit')
        self.assertEqual(before, self.app.store.verify_history())

    def test_withdrawal_blocks_amendment_and_initial_context_cannot_be_forged(self):
        p = self.handoff(); forged = copy.deepcopy(p); forged.pop('id'); forged.pop('expected_revision')
        with self.assertRaises(Refusal) as e: self.app.save_record(forged, 'briefing-forged-cycle')
        self.assertEqual(e.exception.code, 'context_cycle_route')
        with self.app.store.connect(write=True) as db: db.execute('UPDATE evidence SET restricted=1 WHERE id=?', (self.ev,))
        before = self.app.store.verify_history()
        with self.assertRaises(Refusal): self.app.save_record(p, 'briefing-withdrawn')
        self.assertEqual(before, self.app.store.verify_history())
