"""Connected cycle outcomes over existing journals; synthetic receipts, no dispatch."""
import json
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from dreamer import cycle, cycle_owners, card_owner, research
from dreamer.service import Dreamer
from dreamer.store import Refusal, encoded, now
import test_card_owner
import test_research
import test_knowledge
import test_board_delivery


def prepare(test, stages, sources, refs, key='owner-cycle'):
    return cycle.prepare(test.app, {'purpose':'Follow exact owner outcomes', 'sources':sources, 'source_refs':refs,
        'stages':stages, 'deadline':(datetime.now(timezone.utc)+timedelta(minutes=15)).isoformat()}, key)['run_id']


def unit(test, rid, step=10):
    return next(u for u in test.app.run(rid)['units'] if u['stage']==str(step))


class ArtworkCycleTests(unittest.TestCase):
    setUp=test_card_owner.CardOwnerTests.setUp
    report=test_card_owner.CardOwnerTests.report
    action=test_card_owner.CardOwnerTests.action
    def start_cycle(self, extra=None):
        return prepare(self, [{'step':10,'action':'owner_run','owner_run':{'id':self.rid}}, *(extra or [])], ['intent'], [self.ev])
    def complete_report(self):
        r=self.report(True);r['workerActive']=False
        for c in r['cards']:
            c.update(image={'sha256':'b'*64,'width':1024,'height':1536}, registration={'cardId':c['id'],'custody':{'fixture':'owner-reported only'}})
        return r
    def test_unchanged_owner_stops_repeated_observations_then_accepts_changed_receipt(self):
        self.action('check','no-progress-import',self.report(True));rid=self.start_cycle()
        cycle.advance(self.app,{'run_id':rid,'step':10},'no-progress-first')
        first=unit(self,rid)['result'];history=self.app.store.verify_history()
        # Passive reads have fresh clocks but cannot advance or append a receipt.
        self.assertFalse(self.app.run(rid)['owner_progress'][0]['changed_since_recorded'])
        self.assertEqual(history,self.app.store.verify_history())
        stopped=cycle.advance(self.app,{'run_id':rid,'step':10},'no-progress-stop')
        self.assertEqual(stopped['state'],'no_progress')
        self.assertEqual(unit(self,rid)['result']['outputs'],first['outputs'])
        self.assertEqual(self.app.run(rid)['cycle_telemetry']['accepted'],1)
        self.assertEqual(unit(self,rid)['result']['attempts'],2)
        stable=self.app.store.verify_history()
        for i in range(2):
            self.app=Dreamer(self.data)
            with self.assertRaises(Refusal) as error:cycle.advance(self.app,{'run_id':rid,'step':10},'no-progress-again-'+str(i))
            self.assertEqual(error.exception.code,'owner_outcome_unchanged')
            self.assertEqual(stable,self.app.store.verify_history())
            self.assertEqual(unit(self,rid)['result']['attempts'],2)
        self.assertEqual(stopped,cycle.advance(self.app,{'run_id':rid,'step':10},'no-progress-stop'))
        cycle.control(self.app,{'run_id':rid,'action':'pause'},'no-progress-pause')
        self.assertEqual(cycle.control(self.app,{'run_id':rid,'action':'resume'},'no-progress-resume')['state'],'no_progress')
        self.assertEqual(unit(self,rid)['result']['attempts'],2)
        self.action('check','no-progress-real-art',self.complete_report())
        self.assertTrue(self.app.run(rid)['owner_progress'][0]['changed_since_recorded'])
        out=cycle.advance(self.app,{'run_id':rid,'step':10},'no-progress-accepted')
        self.assertEqual(out['state'],'completed_for_scope');self.assertFalse(unit(self,rid)['result']['no_progress'])
        self.assertEqual(unit(self,rid)['result']['attempts'],3)

    def test_no_progress_survives_two_interruptions_and_independent_context(self):
        self.action('check','independent-import',self.report(True));rid=self.start_cycle([{'step':11,'action':'dashboard'},{'step':6,'action':'context'}])
        cycle.advance(self.app,{'run_id':rid,'step':10},'independent-first')
        original=self.app.store.event;before=self.app.store.verify_history()
        def fail(db,typ,*args):
            if typ=='cycle.no_progress':raise RuntimeError('interrupted before no-progress commit')
            return original(db,typ,*args)
        for _ in range(2):
            with patch.object(self.app.store,'event',side_effect=fail):
                with self.assertRaises(RuntimeError):cycle.advance(self.app,{'run_id':rid,'step':10},'independent-stop')
            self.app=Dreamer(self.data)
            self.assertEqual(before,self.app.store.verify_history());self.assertEqual(unit(self,rid)['result']['attempts'],1)
        stopped=cycle.advance(self.app,{'run_id':rid,'step':10},'independent-stop')
        self.assertEqual(stopped['state'],'running')
        cycle.advance(self.app,{'run_id':rid,'step':11},'independent-dashboard')
        context=cycle.advance(self.app,{'run_id':rid,'step':6},'independent-context')
        self.assertEqual(context['state'],'no_progress')
        body=self.app.record(context['outputs'][0]['id'])['body']
        self.assertEqual(next(s for s in body['stages'] if s['step']==10)['state'],'no_progress')
        self.assertEqual(self.app.run(rid)['cycle_telemetry']['accepted'],3)
        with patch('dreamer.cycle.time.time',return_value=time.time()+90000):
            self.assertEqual(cycle.advance(self.app,{'run_id':rid,'step':10},'no-progress-expired')['state'],'deadline_expired')
        self.assertEqual(unit(self,rid)['result']['attempts'],2)

    def test_outcome_comparison_ignores_read_clocks_but_preserves_control_changes(self):
        a={'observed_at':'one','owner_updated_at':'one','checked_at':1,'state':'held','receipt_digest':'a','control':{'observed_at':'one','pauseRequested':True}}
        b={**a,'observed_at':'two','owner_updated_at':'two','checked_at':2,'control':{'observed_at':'two','pauseRequested':True}}
        self.assertEqual(cycle_owners.outcome_digest(a),cycle_owners.outcome_digest(b))
        b['control']['pauseRequested']=False
        self.assertNotEqual(cycle_owners.outcome_digest(a),cycle_owners.outcome_digest(b))
    def test_import_is_not_artwork_and_snapshot_does_not_change_with_owner(self):
        self.action('check','import-readback',self.report(True))
        rid=self.start_cycle([{'step':6,'action':'context'}])
        before=len(self.app.queue()['items'])
        with patch('dreamer.card_owner.invoke',side_effect=AssertionError('Cycle must not dispatch')):
            held=cycle.advance(self.app,{'run_id':rid,'step':10},'observe-import-only')
            self.assertIsNone(held['accepted_step']);self.assertEqual(unit(self,rid)['status'],'held')
            c=cycle.advance(self.app,{'run_id':rid,'step':6},'save-held-context')
        snapshot=self.app.record(c['outputs'][0]['id'])['body']
        self.assertFalse(next(s for s in snapshot['stages'] if s['step']==10)['owner_progress']['satisfied'])
        self.action('check','artwork-readback',self.complete_report())
        self.app=Dreamer(self.data)
        current=self.app.run(rid)
        self.assertTrue(current['owner_progress'][0]['satisfied'])
        self.assertEqual(current['status'],'waiting_for_owner') # reading is passive
        self.assertEqual(snapshot,self.app.record(c['outputs'][0]['id'])['body'])
        with patch('dreamer.card_owner.invoke',side_effect=AssertionError('No native call')):
            result=cycle.advance(self.app,{'run_id':rid,'step':10},'record-complete-outcome')
        self.assertEqual(result['state'],'running')
        # A changed owner outcome invalidates the old partial handoff.
        result=cycle.advance(self.app,{'run_id':rid,'step':6},'save-complete-context')
        self.assertEqual(result['state'],'completed_for_scope')
        self.assertEqual(before,len(self.app.queue()['items']))
        self.assertEqual(self.app.run(rid)['cycle_telemetry']['owner_outcomes_met'],1)
    def test_queue_waits_without_repreparing_and_completion_is_explicit(self):
        rid=prepare(self,[{'step':10,'action':'card_queue','set_id':self.cardset['id'],'set_revision':1,
            'model':'fixture-model','settings':{'width':1024,'height':1536},'completion':'owner_registered'}],['intent'],[self.ev])
        queued=cycle.advance(self.app,{'run_id':rid,'step':10},'queue-and-wait')
        self.assertEqual(queued['state'],'waiting_for_owner');art=queued['outputs'][0]['id']
        count=len(self.app.queue()['items'])
        other=card_owner.prepare(self.app,{'illustration_run':art,'quality':'low','author':'Fixture'},'linked-handoff')['run_id']
        self.rid=other;self.m=self.app.run(other)['manifest']
        self.action('check','queue-design-readback',self.report(True))
        cycle.advance(self.app,{'run_id':rid,'step':10},'queue-observe-import')
        self.assertEqual(len(self.app.queue()['items']),count)
        self.action('check','queue-art-readback',self.complete_report())
        out=cycle.advance(self.app,{'run_id':rid,'step':10},'queue-observe-complete')
        self.assertEqual(out['state'],'completed_for_scope');self.assertEqual(out['outputs'],queued['outputs'])
        self.assertEqual(len(self.app.queue()['items']),count)
    def test_two_interrupted_observations_replay_once_and_respect_pause_expiry(self):
        self.action('check','retained-art-readback',self.complete_report());rid=self.start_cycle()
        original=self.app.store.event
        def fail(db,typ,*args):
            if typ=='cycle.unit_accepted':raise RuntimeError('interrupted before commit')
            return original(db,typ,*args)
        before=self.app.store.verify_history()
        for _ in range(2):
            with patch.object(self.app.store,'event',side_effect=fail):
                with self.assertRaises(RuntimeError):cycle.advance(self.app,{'run_id':rid,'step':10},'retry-observe')
            self.assertEqual(before,self.app.store.verify_history());self.assertEqual(unit(self,rid)['result']['attempts'],0)
        cycle.control(self.app,{'run_id':rid,'action':'pause'},'pause-before-owner-acceptance')
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':10},'no-paused-acceptance')
        cycle.control(self.app,{'run_id':rid,'action':'resume'},'resume-cycle-only')
        result=cycle.advance(self.app,{'run_id':rid,'step':10},'retry-observe');before=self.app.store.verify_history()
        self.assertEqual(result,cycle.advance(Dreamer(self.data),{'run_id':rid,'step':10},'retry-observe'));self.assertEqual(before,self.app.store.verify_history())
        later=prepare(self,[{'step':10,'action':'owner_run','owner_run':{'id':self.rid}}],['intent'],[self.ev],'expiry-owner-cycle')
        with patch('dreamer.cycle.time.time',return_value=time.time()+90000):
            self.assertEqual(cycle.advance(self.app,{'run_id':later,'step':10},'expired-observation')['state'],'deadline_expired')
        self.assertEqual(unit(self,later)['status'],'pending')
    def test_old_or_partial_receipt_cannot_complete_new_execution(self):
        receipt=self.complete_report();receipt['cards'][0]['registration']['custody']=None
        self.action('check','missing-custody',receipt);rid=self.start_cycle()
        self.assertFalse(self.app.run(rid)['owner_progress'][0]['satisfied'])
        self.action('check','all-custody',self.complete_report())
        with self.app.store.connect(write=True) as db:
            u=json.loads(db.execute('SELECT result FROM units WHERE run_id=?',(self.rid,)).fetchone()[0]);u['execution']={'state':'observed','updated_at':(datetime.now(timezone.utc)+timedelta(seconds=2)).isoformat(),'image_limit':1,'permits':[]}
            db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded(u),self.rid))
        self.assertFalse(self.app.run(rid)['owner_progress'][0]['satisfied'])
        with self.app.store.connect(write=True) as db:
            u['checked_at']=time.time()+3;db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded(u),self.rid))
        self.assertTrue(self.app.run(rid)['owner_progress'][0]['satisfied'])
    def test_exact_kind_manifest_and_withdrawal_guard_all_paths(self):
        with self.assertRaises(Refusal):prepare(self,[{'step':4,'action':'owner_run','owner_run':{'id':self.rid}}],['intent'],[self.ev],'wrong-kind')
        with self.assertRaises(Refusal):prepare(self,[{'step':10,'action':'owner_run','owner_run':{'id':self.rid,'manifest_digest':'bad'}}],['intent'],[self.ev],'wrong-manifest')
        rid=self.start_cycle([{'step':6,'action':'context'}]);cycle.advance(self.app,{'run_id':rid,'step':10},'link-before-withdraw')
        c=cycle.advance(self.app,{'run_id':rid,'step':6},'context-before-withdraw')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        self.assertIn('visibility',self.app.run(rid))
        with self.assertRaises(Refusal):self.app.record(c['outputs'][0]['id'])
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':10},'withdrawn-observe')


class ResearchCycleTests(unittest.TestCase):
    setUp=test_research.ResearchTests.setUp
    tearDown=test_research.ResearchTests.tearDown
    base=test_research.ResearchTests.base
    gap=test_research.ResearchTests.gap
    brief=test_research.ResearchTests.brief
    start=test_research.ResearchTests.start
    result=test_research.ResearchTests.result
    dossier=test_research.ResearchTests.dossier
    def test_cited_dossier_completes_local_research_without_claiming_knowledge_delivery(self):
        research_id=self.start(passes=1)['run_id']
        rid=prepare(self,[{'step':4,'action':'owner_run','owner_run':{'id':research_id}},{'step':6,'action':'context'}],['source'],[self.ref])
        cycle.advance(self.app,{'run_id':rid,'step':4},'observe-planned-research')
        self.assertEqual(unit(self,rid,4)['status'],'held')
        claim=research.claim(self.app,{'run_id':research_id,'worker':'Fixture','lease_seconds':10},'cycle-research-claim')
        research.submit(self.app,self.result(claim),'cycle-research-result')
        dossier=research.finish(self.app,{'run_id':research_id,'title':'Cycle result','dossier':self.dossier()},'cycle-dossier')
        cycle.advance(self.app,{'run_id':rid,'step':4},'observe-cited-research')
        c=cycle.advance(self.app,{'run_id':rid,'step':6},'cycle-research-context')
        stage=next(s for s in self.app.record(c['outputs'][0]['id'])['body']['stages'] if s['step']==4)
        self.assertEqual(stage['owner_progress']['dossier']['id'],dossier['id']);self.assertTrue(stage['owner_progress']['satisfied'])
        self.assertIn('knowledge delivery remain separate',stage['owner_progress']['reason'])


class KnowledgeCycleTests(unittest.TestCase):
    setUp=test_knowledge.KnowledgeTests.setUp
    tearDown=test_knowledge.KnowledgeTests.tearDown
    base=test_knowledge.KnowledgeTests.base
    gap=test_knowledge.KnowledgeTests.gap
    brief=test_knowledge.KnowledgeTests.brief
    start=test_knowledge.KnowledgeTests.start
    result=test_knowledge.KnowledgeTests.result
    dossier=test_knowledge.KnowledgeTests.dossier
    def test_knowledge_requires_exact_readback_not_apply(self):
        rid=prepare(self,[{'step':4,'action':'owner_run','owner_run':{'id':self.rid}}],['source'],[self.ref])
        m=self.app.run(self.rid)['manifest'];receipt={'ok':True,'fresh':True,'documents':[m['article']]}
        for state,expected in [('needs_reconciliation',False),('acknowledged',True)]:
            with self.app.store.connect(write=True) as db:
                db.execute('UPDATE runs SET status=? WHERE id=?',(state,self.rid));db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded({'last_action':'check','receipt':receipt,'checked_at':time.time(),'attempts':[],'checks':1,'lease_until':0}),self.rid))
            self.assertEqual(self.app.run(rid)['owner_progress'][0]['satisfied'],expected)
        receipt['documents'][0]={**m['article'],'revision':'wrong'}
        with self.app.store.connect(write=True) as db:db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded({'last_action':'check','receipt':receipt,'attempts':[],'checks':1,'lease_until':0}),self.rid))
        self.assertFalse(self.app.run(rid)['owner_progress'][0]['satisfied'])


class BoardCycleTests(unittest.TestCase):
    setUp=test_board_delivery.BoardDeliveryTests.setUp
    tearDown=test_board_delivery.BoardDeliveryTests.tearDown
    write=test_board_delivery.BoardDeliveryTests.write
    proposal=test_board_delivery.BoardDeliveryTests.proposal
    def test_board_receipt_pins_exact_event(self):
        rid=prepare(self,[{'step':5,'action':'owner_run','owner_run':{'id':self.rid}}],['board'],[])
        m=self.app.run(self.rid)['manifest'];receipt={'ok':True,'fresh':True,'state':'acknowledged','schema':'hapa.board-proposal-apply.v1','project_id':m['baseline']['project_id'],'event_id':m['event_id'],'event_digest':m['event_digest'],'proposal':{'owner':'hapa-dreamer',**m['record']}}
        with self.app.store.connect(write=True) as db:
            db.execute("UPDATE runs SET status='acknowledged' WHERE id=?",(self.rid,));db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded({'last_action':'check','receipt':receipt,'attempts':[],'checks':1,'lease_until':0}),self.rid))
        self.assertTrue(self.app.run(rid)['owner_progress'][0]['satisfied'])
        receipt['event_digest']='another event'
        with self.app.store.connect(write=True) as db:db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded({'last_action':'check','receipt':receipt,'attempts':[],'checks':1,'lease_until':0}),self.rid))
        self.assertFalse(self.app.run(rid)['owner_progress'][0]['satisfied'])
