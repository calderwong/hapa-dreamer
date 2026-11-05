"""One-child owner integration; only disposable synthetic research is withdrawn."""
import hashlib,json,runpy,sqlite3,time,unittest
from pathlib import Path
from unittest.mock import patch
import test_knowledge
from dreamer import knowledge,knowledge_withdrawal as w,discovery
from dreamer.service import Dreamer
from dreamer.store import Refusal

OWNER=Path('/Users/calderwong/Documents/Codex/2026-05-25/can-you-grab-my-1-amazon/hapa_second_brain/research_withdrawal.py')

class WithdrawalTests(unittest.TestCase):
    def setUp(self):
        self.f=test_knowledge.KnowledgeTests();self.f.setUp();self.addCleanup(self.f.tearDown)
        self.app=self.f.app
        for action in ['check','apply','check']:self.f.action(action,'withdrawal-original-'+action+str(time.monotonic_ns()))
        module=self.f.root/'research_withdrawal.py';module.write_bytes(OWNER.read_bytes())
        self.config={**self.f.config,'module':str(module),'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest()}
        (self.f.data/'knowledge-withdrawal-owner.json').write_text(json.dumps(self.config))
        self.payload={'delivery_run':self.f.rid,'author':'Fixture reviewer','reason':'The cited source was withdrawn; do not reuse this finding.'}
    def prepare(self):
        r=w.prepare(self.app,self.payload,'withdrawal-prepared');self.rid=r['run_id'];return r
    def action(self,action,key):return w.advance(self.app,{'run_id':self.rid,'action':action},key)
    def test_restricted_source_to_owner_notice_preserves_history_and_blocks_old_republish(self):
        original=self.app.run(self.f.rid);body=original['prepared_document']
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.f.ref,))
        summary=next(r for r in self.app.runs()['items'] if r['id']==self.f.rid);self.assertEqual(summary['visibility']['category'],'restriction')
        self.prepare();self.assertEqual(self.action('check','withdrawal-check')['state'],'ready')
        applied=self.action('apply','withdrawal-apply');self.assertEqual(applied['state'],'needs_reconciliation')
        self.assertEqual(self.action('apply','withdrawal-apply'),applied)
        self.assertEqual(self.action('check','withdrawal-readback')['state'],'acknowledged')
        run=self.app.run(self.rid);self.assertTrue(run['delivery_telemetry']['acknowledged']);self.assertNotIn(body,run['prepared_document'])
        with sqlite3.connect(self.f.native) as db:
            current=db.execute('SELECT body_md,related_json FROM wiki_articles').fetchone()
            self.assertIn('# Withdrawn research',current[0]);self.assertNotIn('Source intention found',current[0])
            self.assertEqual(json.loads(current[1])['manager'],'hapa.research-withdrawal/v1')
            self.assertEqual(db.execute('SELECT count(*) FROM protocol_document_revisions').fetchone()[0],2)
            self.assertEqual(db.execute('SELECT body_md FROM protocol_document_revisions WHERE revision_id=?',(original['manifest']['article']['revision'],)).fetchone()[0],body)
            self.assertEqual(db.execute("SELECT count(*) FROM article_fts WHERE article_fts MATCH '"+'"Source intention found"'+"'").fetchone()[0],0)
        with self.assertRaises(Refusal):knowledge.invoke(original['manifest'],True)
        self.assertEqual([r['id'] for r in discovery.search(self.app,{'kind':'knowledge_withdrawal'})['items']],[self.rid])
        parent=next(r for r in self.app.runs()['items'] if r['id']==self.f.rid)
        self.assertEqual(parent['knowledge_withdrawal']['status'],'acknowledged')
        with self.assertRaises(Refusal):w.prepare(self.app,self.payload,'withdrawal-no-budget-reset')
    def test_two_lost_receipts_reconcile_same_notice_without_duplicate_history(self):
        self.prepare();self.action('check','withdrawal-ambiguous-check');original=w.invoke
        def lost(m,apply):original(m,apply);raise SystemExit(73)
        with patch.object(w,'invoke',side_effect=lost),self.assertRaises(SystemExit):self.action('apply','withdrawal-lost-apply')
        with self.assertRaises(Refusal):self.action('apply','withdrawal-lost-apply')
        self.app=Dreamer(self.f.data)
        with patch('dreamer.delivery.time.time',return_value=time.time()+31),patch.object(w,'invoke',side_effect=lost),self.assertRaises(SystemExit):self.action('check','withdrawal-lost-check')
        with patch('dreamer.delivery.time.time',return_value=time.time()+62):self.assertEqual(self.action('check','withdrawal-final-check')['state'],'acknowledged')
        self.assertEqual(self.app.run(self.rid)['delivery_telemetry']['apply_attempts'],1)
        with sqlite3.connect(self.f.native) as db:self.assertEqual(db.execute('SELECT count(*) FROM protocol_document_revisions').fetchone()[0],2)
    def test_exact_revision_drift_and_changed_destination_refuse(self):
        self.prepare()
        with sqlite3.connect(self.f.native) as db:db.execute("UPDATE wiki_articles SET body_md='Outside modification'")
        self.assertFalse(self.action('check','withdrawal-drift-check')['ok'])
        with self.assertRaises(Refusal):self.action('apply','withdrawal-drift-apply')
        self.config['database_identity']=[0,0]
        (self.f.data/'knowledge-withdrawal-owner.json').write_text(json.dumps(self.config))
        with self.assertRaises(Refusal):self.action('check','withdrawal-other-owner')
    def test_native_atomic_failure_and_different_withdrawal_refuse(self):
        self.prepare();run=self.app.run(self.rid);request=json.loads((Path(run['manifest']['folder'])/'manifest.json').read_text());owner=runpy.run_path(str(OWNER),run_name='withdrawal_fixture')
        with sqlite3.connect(self.f.native) as db:
            db.execute("CREATE TRIGGER refuse_withdrawal BEFORE UPDATE ON wiki_articles BEGIN SELECT RAISE(ABORT,'fixture interruption'); END")
            with self.assertRaises(sqlite3.IntegrityError):owner['withdraw'](db,request,True)
            self.assertEqual(db.execute('SELECT count(*) FROM protocol_document_revisions').fetchone()[0],1)
            db.execute('DROP TRIGGER refuse_withdrawal');db.commit();owner['withdraw'](db,request,True)
            with self.assertRaises(ValueError):owner['withdraw'](db,{**request,'reason':'Different decision'},True)
            self.assertEqual(owner['withdraw'](db,request)['changed'],0)

    def test_cycle_distinguishes_historical_delivery_from_current_withdrawal(self):
        from datetime import datetime,timedelta,timezone
        from dreamer import cycle
        payload={'purpose':'Track delivered knowledge','sources':['source'],'source_refs':[self.f.ref],
                 'deadline':(datetime.now(timezone.utc)+timedelta(minutes=15)).isoformat(),
                 'stages':[{'step':4,'action':'owner_run','owner_run':{'id':self.f.rid}},
                           {'step':6,'action':'context'}]}
        rid=cycle.prepare(self.app,payload,'withdrawal-cycle')['run_id']
        cycle.advance(self.app,{'run_id':rid,'step':4},'withdrawal-cycle-delivery')
        saved=cycle.advance(self.app,{'run_id':rid,'step':6},'withdrawal-cycle-context')
        context=self.app.record(saved['outputs'][0]['id'])
        self.assertEqual(self.app.run(rid)['cycle_telemetry']['owner_outcomes_met'],1)
        self.prepare()
        pending=self.app.run(rid)['owner_progress'][0]
        self.assertEqual(pending['state'],'withdrawal_pending');self.assertFalse(pending['satisfied'])
        for action,key in [('check','cycle-withdraw-check'),('apply','cycle-withdraw-apply'),('check','cycle-withdraw-readback')]:self.action(action,key)
        before=self.app.store.verify_history();current=self.app.run(rid)
        self.assertEqual(current['owner_progress'][0]['state'],'withdrawn')
        self.assertTrue(current['owner_progress'][0]['changed_since_recorded'])
        self.assertEqual(current['cycle_telemetry']['owner_outcomes_met'],0)
        self.assertEqual(context,self.app.record(context['id']))
        self.assertEqual(before,self.app.store.verify_history())
        # A new cycle cannot complete knowledge delivery using the old receipt.
        newer=cycle.prepare(self.app,payload,'withdrawal-new-cycle')['run_id']
        outcome=cycle.advance(self.app,{'run_id':newer,'step':4},'withdrawal-new-observe')
        self.assertIsNone(outcome['accepted_step'])
        self.assertEqual(next(u for u in self.app.run(newer)['units'] if u['stage']=='4')['status'],'held')
