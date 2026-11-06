"""Saved-result composition; real local domain transactions, no native dispatch."""
import json,unittest
from unittest.mock import patch
from dreamer import cycle
from dreamer.service import Dreamer
from dreamer.store import Refusal,encoded
import test_card_owner,test_cycle_owners


class CompositionTests(unittest.TestCase):
    setUp=test_card_owner.CardOwnerTests.setUp
    report=test_card_owner.CardOwnerTests.report
    action=test_card_owner.CardOwnerTests.action

    def prepare(self,owners=None,records=None,key='composition'):
        return test_cycle_owners.prepare(self,[{'step':10,'action':'compose','outputs':records or [self.cardset],
             'owner_runs':owners or [{'id':self.art}]},{'step':11,'action':'dashboard'},{'step':6,'action':'context'}],['intent'],[self.ev],key)

    def test_reuses_queue_records_and_frozen_handoff_without_clones(self):
        before=self.app.queue()['items'];rid=self.prepare()
        a=cycle.advance(self.app,{'run_id':rid,'step':10},'composed-queue')
        self.assertEqual(a['accepted_step'],10);self.assertEqual(self.app.queue()['items'],before)
        cycle.advance(self.app,{'run_id':rid,'step':11},'composed-dashboard')
        result=cycle.advance(self.app,{'run_id':rid,'step':6},'composed-context')
        body=self.app.record(result['outputs'][0]['id'])['body'];stage=next(s for s in body['stages'] if s['step']==10)
        self.assertEqual(stage['owner_progress']['members'][0]['criterion'],'existing_frozen_queue')
        self.assertTrue(any(t.get('id')==self.art for t in body['targets']))
        self.assertEqual(len(body['targets']),len({(t['kind'],t['id'],t.get('revision')) for t in body['targets']}))
        self.assertEqual(stage['outputs'][0]['digest'],self.cardset['digest'])
        self.assertTrue(next(t for t in body['targets'] if t['id']==self.art)['manifest_digest'])
        self.assertEqual(result['state'],'completed_for_scope')
        with patch('dreamer.cycle_owners.composition_outcome',side_effect=AssertionError('recomputed accepted request')):
            self.assertEqual(a,cycle.advance(self.app,{'run_id':rid,'step':10},'composed-queue'))
        self.assertEqual(self.app.queue()['items'],before)

    def test_partial_group_keeps_independent_criteria_and_quiet_rechecks(self):
        self.action('check','composition-import',self.report(True))
        rid=self.prepare([{'id':self.art},{'id':self.rid}])
        a=cycle.advance(self.app,{'run_id':rid,'step':10},'composition-partial')
        self.assertIsNone(a['accepted_step'])
        members=self.app.run(rid)['owner_progress'][0]['members'];self.assertEqual([m['satisfied'] for m in members],[True,False])
        telemetry=self.app.run(rid)['cycle_telemetry'];self.assertEqual(telemetry['owner_outcomes_linked'],2);self.assertEqual(telemetry['owner_outcomes_met'],1)
        cycle.advance(self.app,{'run_id':rid,'step':10},'composition-unchanged')
        before=self.app.store.verify_history()
        with self.assertRaises(Refusal) as caught:cycle.advance(self.app,{'run_id':rid,'step':10},'composition-no-loop')
        self.assertEqual(caught.exception.code,'owner_outcome_unchanged');self.assertEqual(before,self.app.store.verify_history())
        cycle.advance(self.app,{'run_id':rid,'step':11},'composition-independent')
        handoff=cycle.advance(self.app,{'run_id':rid,'step':6},'composition-held-context')
        body=self.app.record(handoff['outputs'][0]['id'])['body']
        self.assertTrue({self.art,self.rid}<={t['id'] for t in body['targets']})

    def test_two_interruptions_then_replay_preserve_existing_work(self):
        rid=self.prepare();original=self.app.store.event;before=self.app.store.verify_history();queue=self.app.queue()['items']
        def stop(db,typ,*args):
            if typ=='cycle.unit_accepted':raise RuntimeError('interrupt before acceptance')
            return original(db,typ,*args)
        for _ in range(2):
            with patch.object(self.app.store,'event',side_effect=stop):
                with self.assertRaises(RuntimeError):cycle.advance(self.app,{'run_id':rid,'step':10},'composition-recover')
            self.app=Dreamer(self.data);self.assertEqual(before,self.app.store.verify_history());self.assertEqual(queue,self.app.queue()['items'])
        cycle.advance(self.app,{'run_id':rid,'step':10},'composition-recover')
        self.assertEqual(test_cycle_owners.unit(self,rid)['result']['attempts'],1)

    def test_changed_queue_source_and_wrong_group_refuse(self):
        with self.assertRaises(Refusal):self.prepare([{'id':self.art},{'id':self.art}])
        with self.assertRaises(Refusal):self.prepare([{'id':self.art,'manifest_digest':'changed'}])
        with self.assertRaises(Refusal):test_cycle_owners.prepare(self,[{'step':7,'action':'compose','owner_runs':[{'id':self.art}]}],['intent'],[self.ev])
        rid=self.prepare()
        with self.app.store.connect(write=True) as db:
            row=db.execute('SELECT id,body FROM queue WHERE run_id=?',(self.art,)).fetchone();b=json.loads(row['body']);b['prompt']='Changed prompt';db.execute('UPDATE queue SET body=? WHERE id=?',(encoded(b),row['id']))
        result=cycle.advance(self.app,{'run_id':rid,'step':10},'composition-mismatch');self.assertIsNone(result['accepted_step'])
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':10},'composition-private')
