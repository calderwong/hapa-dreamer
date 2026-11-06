import contextlib
import io
import json
import unittest
from unittest.mock import patch
import test_cycle
from dreamer.store import Refusal, encoded


class CardQueueTests(unittest.TestCase):
    def setUp(self):
        test_cycle.CycleTests.setUp(self)
        self.run=self.app.prepare_card_run({'set_id':self.cardset['id'],'set_revision':1,'model':'fixture-model'},'queue-fixture')['run_id']
        with self.app.store.connect(write=True) as db:
            row=dict(db.execute('SELECT * FROM queue').fetchone());db.execute('DELETE FROM queue')
            # Same frozen design, distinct fixture queue occurrences, including beyond the old 200-row ceiling.
            self.body=json.loads(row['body'])
            for i in range(205):
                body={**self.body,'name':f'Card {i:03}','prompt':'A turquoise lantern' if i%2 else 'A warm bridge'}
                db.execute('INSERT INTO queue VALUES(?,?,?,?,?,?,?)',(f'queue-{i:03}',row['set_id'],row['run_id'],'owner_design_ready' if i%2 else 'needs_design_review',1,encoded(body),'2026-11-05T01:00:00+00:00'))

    def test_all_pages_reach_older_than_200_once_and_leave_history_unchanged(self):
        before=self.app.store.verify_history();page=self.app.queue(sort='name');ids=[]
        while True:
            ids.extend(x['id'] for x in page['items'])
            self.assertEqual(page['queue_total'],205)
            if page['next_cursor'] is None:break
            page=self.app.queue(sort='name',after=page['next_cursor'],watermark=page['watermark'])
        self.assertEqual(len(ids),205);self.assertEqual(len(set(ids)),205);self.assertEqual(ids[-1],'queue-204')
        self.assertEqual(before,self.app.store.verify_history())

    def test_filters_match_saved_prompt_and_exact_owner_dimensions(self):
        r=self.app.queue(q='TURQUOISE',state='owner_design_ready',model='fixture-model',run=self.run,set_id=self.cardset['id'],sort='name')
        self.assertEqual(r['total'],102);self.assertEqual(r['items'][0]['body']['name'],'Card 001')
        self.assertEqual(self.app.queue(model='other')['total'],0)
        self.assertEqual(self.app.queue(q='%')['total'],0)
        self.assertEqual(self.app.queue(q='Card 204')['items'][0]['body']['name'],'Card 204')

    def test_changed_receipt_or_filter_requires_new_watermark(self):
        p=self.app.queue(limit=1)
        with self.assertRaises(Refusal):self.app.queue(after=1)
        with self.assertRaises(Refusal):self.app.queue(sort='name',after=1,watermark=p['watermark'])
        with self.app.store.connect(write=True) as db:
            body={**self.body,'owner_receipt':{'state':'designed','handoff':'fixture-owner','observed_at':'2026-11-05T02:00:00+00:00'}}
            db.execute('UPDATE queue SET body=? WHERE id=?',(encoded(body),'queue-204'))
        with self.assertRaises(Refusal) as exc:self.app.queue(after=1,watermark=p['watermark'])
        self.assertEqual(exc.exception.code,'queue_changed')
        self.assertNotEqual(p['watermark'],self.app.queue()['watermark'])

    def test_source_restriction_precedes_matching_and_remains_visible(self):
        old=self.app.queue(limit=1)
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):self.app.queue(after=1,watermark=old['watermark'])
        self.assertEqual(self.app.queue(q='turquoise')['total'],0)
        r=self.app.queue(state='source_restricted');self.assertEqual(r['total'],205)
        self.assertEqual(r['coverage']['restricted_or_unavailable'],205)
        raw=json.dumps(r);self.assertNotIn('turquoise',raw);self.assertNotIn('fixture-model',raw)
        self.assertEqual(r['items'][0]['body']['name'],'Restricted design')

    def test_queue_age_is_not_receipt_age_and_bad_bounds_refuse(self):
        # Two actual frozen runs with distinct queued dates; updates do not rewrite their birth.
        other=self.app.prepare_card_run({'set_id':self.cardset['id'],'set_revision':1,'model':'second-model'},'second-queue-fixture')['run_id']
        with self.app.store.connect(write=True) as db:
            db.execute('UPDATE runs SET created_at=? WHERE id=?',('2026-01-01T00:00:00+00:00',self.run))
            db.execute('UPDATE runs SET created_at=? WHERE id=?',('2026-02-01T00:00:00+00:00',other))
            db.execute('UPDATE queue SET updated_at=? WHERE run_id=?',('2026-12-01T00:00:00+00:00',other))
        self.assertEqual(self.app.queue(sort='queued')['items'][0]['run_id'],self.run)
        self.assertEqual(self.app.queue(sort='updated')['items'][0]['run_id'],other)
        for kw in [{'limit':41},{'after':-1},{'sort':'random'},{'q':'x'*301}]:
            with self.assertRaises(Refusal):self.app.queue(**kw)
        with patch('dreamer.card_queue.MAX_ROWS',204):
            with self.assertRaises(Refusal) as exc:self.app.queue()
        self.assertEqual(exc.exception.code,'queue_scope_limit')

    def test_cli_uses_identical_queue_filters_and_page(self):
        from dreamer.__main__ import main
        out=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'queue','--q','Card 204','--sort','name','--source','intent','--review','__unknown__']),contextlib.redirect_stdout(out):
            self.assertEqual(main(),0)
        self.assertEqual(json.loads(out.getvalue()),self.app.queue(q='Card 204',sort='name',source='intent',review='__unknown__'))

    def test_frozen_concept_source_lore_and_review_filters(self):
        lore=self.app.save_record(self.narrative,'queue-lore')
        with self.app.store.connect(write=True) as db:
            row=db.execute('SELECT body FROM records WHERE id=? AND revision=1',(self.body['id'],)).fetchone()
            design={**json.loads(row[0]),'concept_id':'finish-together','card_type':'practice','review_state':'proposal',
                    'targets':[{'id':lore['id'],'revision':1}]}
            db.execute('UPDATE records SET body=? WHERE id=?',(encoded(design),self.body['id']))
        key=lore['id']+'@1'
        result=self.app.queue(concept='finish-together',card_type='practice',review='proposal',source='intent',lore=key)
        self.assertEqual(result['total'],205);self.assertEqual(result['labels']['lore'][key],'Continuity · edition 1')
        self.assertEqual(result['labels']['source']['intent'],'Intent')
        # A later design edition must not silently retag an already frozen run.
        self.app.save_record({'id':self.body['id'],'expected_revision':1,'kind':'card_design','title':'Changed',
                             'source_refs':[self.ev],'body':{**design,'review_state':'accepted'}},'queue-later-design')
        self.assertEqual(self.app.queue(review='accepted')['total'],0)
        self.assertEqual(self.app.queue(review='proposal')['total'],205)
        self.assertEqual(self.app.queue(concept='__unknown__')['total'],0)

    def test_lore_from_reused_set_occurrence_and_withdrawal_hides_facets(self):
        lore=self.app.save_record(self.narrative,'queue-occurrence-lore')
        with self.app.store.connect(write=True) as db:
            row=db.execute('SELECT body FROM records WHERE id=?',(self.cardset['id'],)).fetchone()
            body={**json.loads(row[0]),'targets':[{'id':lore['id'],'revision':1}]}
            db.execute('UPDATE records SET body=? WHERE id=?',(encoded(body),self.cardset['id']))
        key=lore['id']+'@1'
        self.assertEqual(self.app.queue(lore=key)['total'],205)
        self.assertEqual(self.app.queue(review='__unknown__')['total'],205)
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        result=self.app.queue()
        for field in ['concept','card_type','source','lore','review']:self.assertEqual(result['facets'][field],[])
        self.assertEqual(result['labels']['lore'],{});self.assertEqual(result['labels']['source'],{})
        self.assertNotIn('Continuity',json.dumps(result));self.assertNotIn('Intent',json.dumps(result))

    def test_queued_dates_are_inclusive_utc_and_unknown_is_not_a_match(self):
        with self.app.store.connect(write=True) as db:db.execute('UPDATE runs SET created_at=? WHERE id=?',('2026-11-05T23:30:00-08:00',self.run))
        self.assertEqual(self.app.queue(queued_from='2026-11-06',queued_to='2026-11-06')['total'],205)
        self.assertEqual(self.app.queue(queued_to='2026-11-05')['total'],0)
        for filters in [{'queued_from':'2026-02-30'},{'queued_from':'2026-11-06','queued_to':'2026-11-05'}]:
            with self.assertRaises(Refusal):self.app.queue(**filters)
        with self.app.store.connect(write=True) as db:db.execute('UPDATE runs SET created_at=? WHERE id=?',('unknown',self.run))
        self.assertEqual(self.app.queue(queued_to='2026-12-31')['total'],0)
        self.assertEqual(self.app.queue()['total'],205)
