from datetime import datetime, timedelta, timezone
import contextlib
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
from types import SimpleNamespace
from dreamer import cycle
from dreamer.service import Dreamer
from dreamer.store import Store, Refusal, encoded


class CycleTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-cycle-')
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.data=self.root/'data';Store(self.data).initialize()
        source=self.root/'intent.md';source.write_text('Preserve what works and finish the connected user journey.')
        (self.data/'sources.json').write_text(json.dumps({'intent':{'kind':'document','path':str(source),'title':'Intent'}}))
        self.app=Dreamer(self.data);self.app.refresh(['intent'],'cycle-fixture-refresh')
        self.ev=self.app.evidence()['items'][0]['id']
        self.narrative={'kind':'narrative_entry','title':'Continuity','source_refs':[self.ev],'body':{'text':'A remembered path becomes useful when someone can walk it.','layer':'lore'}}
        card=self.app.save_record({'kind':'card_design','title':'The Finisher','source_refs':[self.ev],'body':{'name':'The Finisher','description':'Complete a connected journey.','flavor_text':'Let the next step leave a footprint.','abilities':[],'parameters':[],'no_parameters_reason':'Narrative design only','image_prompt':'A small lantern beside a finished bridge, luminous turquoise and warm amber.'}},'cycle-fixture-card')
        self.cardset=self.app.save_record({'kind':'card_set','title':'Delivery Cards','body':{'members':[{'id':card['id'],'revision':1}]}},'cycle-fixture-set')
    def prepare(self, stages, key='cycle-fixture-prepare'):
        return cycle.prepare(self.app,{'purpose':'Connect lore, Cards and handoff','sources':['intent'],'source_refs':[self.ev],
            'deadline':(datetime.now(timezone.utc)+timedelta(minutes=15)).isoformat(),'stages':stages},key)['run_id']
    def stages(self):
        return [{'step':9,'action':'author'}, {'step':10,'action':'card_queue','set_id':self.cardset['id'],'set_revision':1,'model':'model-a','depends_on':[9]}, {'step':11,'action':'dashboard'}, {'step':6,'action':'context'}]
    def test_composed_outputs_queue_and_context_share_exact_editions(self):
        rid=self.prepare(self.stages());before=self.app.store.verify_history()
        self.assertEqual(len(self.app.run(rid)['units']),12)
        self.assertEqual(before,self.app.store.verify_history())
        with self.assertRaises(Refusal) as e:cycle.advance(self.app,{'run_id':rid,'step':10},'dependency-not-ready')
        self.assertEqual(e.exception.code,'no_eligible_stage')
        a=cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'author-cycle-narrative')
        b=cycle.advance(self.app,{'run_id':rid,'step':10},'prepare-cycle-cards')
        self.assertEqual(len(self.app.queue()['items']),1)
        self.assertEqual(self.app.run(b['outputs'][0]['id'])['manifest']['set_id'],self.cardset['id'])
        cycle.advance(self.app,{'run_id':rid,'step':11},'project-cycle-dashboard')
        c=cycle.advance(self.app,{'run_id':rid,'step':6},'compile-cycle-handoff')
        self.assertEqual(c['state'],'completed_for_scope')
        context=self.app.record(c['outputs'][0]['id'])['body']
        self.assertEqual(len(context['stages']),12)
        self.assertEqual(context['outputs'][0]['id'],a['outputs'][0]['id'])
        self.assertLess(len(encoded(context).encode()),24000)
        run=self.app.run(rid);self.assertEqual(run['cycle_telemetry']['accepted'],5)
        self.assertTrue(all(u['result']['attempts']<=1 for u in run['units']))
        self.assertTrue(self.app.store.verify_history()['ok'])
    def test_two_interrupted_transactions_leave_no_orphans_and_reuse_commits(self):
        rid=self.prepare(self.stages());original=self.app.store.event
        def interrupt(db,typ,payload,key):
            if typ=='cycle.unit_accepted':raise RuntimeError('interrupted after child output, before cycle commit')
            return original(db,typ,payload,key)
        for stage,payload,key in [(9,{'records':[self.narrative]},'resume-cycle-narrative'),(10,{},'resume-cycle-card-queue')]:
            before=self.app.store.verify_history();q=len(self.app.queue()['items']);r=len(self.app.records()['items'])
            with patch.object(self.app.store,'event',side_effect=interrupt):
                with self.assertRaises(RuntimeError):cycle.advance(self.app,{'run_id':rid,'step':stage,**payload},key)
            self.app=Dreamer(self.data)
            self.assertEqual(self.app.store.verify_history(),before)
            self.assertEqual(len(self.app.queue()['items']),q);self.assertEqual(len(self.app.records()['items']),r)
            receipt=cycle.advance(self.app,{'run_id':rid,'step':stage,**payload},key)
            committed=self.app.store.verify_history();self.app=Dreamer(self.data)
            self.assertEqual(receipt,cycle.advance(self.app,{'run_id':rid,'step':stage,**payload},key))
            self.assertEqual(committed,self.app.store.verify_history())
    def test_native_hold_does_not_block_independent_outputs_or_become_completion(self):
        rid=self.prepare([{'step':7,'action':'native'},{'step':9,'action':'author'},{'step':6,'action':'context'}])
        cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'native-held-narrative')
        result=cycle.advance(self.app,{'run_id':rid,'step':6},'native-held-context')
        self.assertEqual(result['state'],'waiting_for_owner')
        packet=self.app.record(result['outputs'][0]['id'])['body']
        self.assertEqual(next(s for s in packet['stages'] if s['step']==7)['state'],'held')
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid},'cannot-pretend-done')
    def test_pause_resume_cancel_retains_outputs_and_expiry_never_renews(self):
        rid=self.prepare(self.stages())
        cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'pause-after-narrative')
        for i in range(2):
            cycle.control(self.app,{'run_id':rid,'action':'pause'},'cycle-pause-'+str(i))
            with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid},'paused-no-admit-'+str(i))
            self.app=Dreamer(self.data)
            cycle.control(self.app,{'run_id':rid,'action':'resume'},'cycle-resume-'+str(i))
        cycle.control(self.app,{'run_id':rid,'action':'cancel'},'cycle-final-cancel')
        self.assertEqual(self.app.run(rid)['cycle_telemetry']['accepted'],2)
        with self.assertRaises(Refusal):cycle.control(self.app,{'run_id':rid,'action':'resume'},'cannot-resume-cancel')
        other=self.prepare([{'step':6,'action':'context'}],'cycle-expiry-prepare')
        cycle.control(self.app,{'run_id':other,'action':'pause'},'cycle-expiry-pause')
        with patch('dreamer.cycle.time.time',return_value=time.time()+90000):
            with self.assertRaises(Refusal) as e:cycle.control(self.app,{'run_id':other,'action':'resume'},'cannot-renew-deadline')
            self.assertEqual(e.exception.code,'deadline_expired')
    def test_short_lease_and_commit_reserve_rollback_all_domain_writes(self):
        rid=self.prepare(self.stages());before=self.app.store.verify_history()
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'lease_seconds':.1},'cycle-short-lease')
        self.assertEqual(before,self.app.store.verify_history())
        with patch.object(cycle, 'time', SimpleNamespace(time=time.time, monotonic=Mock(side_effect=[10,10,15]))):
            with self.assertRaises(Refusal) as e:cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'cycle-reserve-fault')
        self.assertEqual(e.exception.code,'lease_exhausted');self.assertEqual(before,self.app.store.verify_history())
    def test_withdrawn_evidence_is_visible_and_blocks_content_on_all_readers(self):
        rid=self.prepare(self.stages())
        cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'before-cycle-restriction')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        run=self.app.run(rid)
        self.assertIn('visibility',run);self.assertNotIn(self.narrative['body']['text'],encoded(run))
        self.assertTrue(all('withheld' in u['result'] for u in run['units']))
        summary=next(r for r in self.app.runs()['items'] if r['id']==rid);self.assertIn('visibility',summary)
        from dreamer.discovery import search
        found=search(self.app,{'type':'run'})
        self.assertNotIn('Connect lore',encoded(found))
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':10},'restricted-cycle-admit')
    def test_link_later_and_cli_preserve_exact_outputs(self):
        rid=self.prepare([{'step':9,'action':'author'},{'step':6,'action':'context'}])
        r=self.app.save_record(self.narrative,'existing-narrative-edition')
        payload={'run_id':rid,'step':9,'outputs':[r]};path=self.root/'advance.json';path.write_text(json.dumps(payload))
        from dreamer.__main__ import main
        out=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'cycle-advance',str(path),'--request-key','cli-link-output']),contextlib.redirect_stdout(out):self.assertEqual(main(),0)
        result=json.loads(out.getvalue());self.assertEqual(result['outputs'][0]['id'],r['id'])
        self.assertEqual(next(u for u in self.app.run(rid)['units'] if u['stage']=='9')['result']['origin'],'reused')
        self.app.save_record({**self.narrative,'id':r['id'],'expected_revision':1,'title':'Later edition'},'later-narrative-edition')
        handoff=cycle.advance(self.app,{'run_id':rid,'step':6},'old-exact-handoff')
        self.assertEqual(self.app.record(handoff['outputs'][0]['id'])['body']['outputs'][0]['revision'],1)

    def test_advance_reuses_checked_state_but_new_request_checks_access(self):
        rid=self.prepare([{'step':9,'action':'author'},{'step':6,'action':'context'}])
        with patch.object(cycle,'permission',wraps=cycle.permission) as checked:
            result=cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative],
                'finish_stage':False,'remaining_work':'More source reading remains.'},'initial-author-check')
            # The first advance also changes pending attention reconciliation.
            self.assertEqual(checked.call_count,2)
        payload={'run_id':rid,'step':9,'outputs':result['outputs'],
                 'finish_stage':False,'remaining_work':'More source reading remains.'}
        with patch.object(cycle,'permission',wraps=cycle.permission) as checked:
            cycle.advance(self.app,payload,'same-state-check-once')
            self.assertEqual(checked.call_count,1)
        with self.app.store.connect(write=True) as db:
            db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):
            cycle.advance(self.app,payload,'new-request-checks-restriction')

if __name__=='__main__':unittest.main()
