import contextlib,io,json,time,unittest
from types import SimpleNamespace
from unittest.mock import patch
import test_cycle,test_card_owner,test_card_execution
from dreamer import queue_control,card_owner,card_execution
from dreamer.service import Dreamer
from dreamer.store import Refusal


def selection(app):
    return [{'id':x['id'],'version':x['version']} for x in app.queue()['items']]


def decide(app,action,key,items=None):
    return queue_control.operate(app,{'action':action,'items':selection(app) if items is None else items,
        'actor':'Synthetic operator','reason':'Fixture decision on exact saved scope.'},'queue-control-'+key)


class QueueControlTests(unittest.TestCase):
    def setUp(self):
        test_cycle.CycleTests.setUp(self)
        self.art=self.app.prepare_card_run({'set_id':self.cardset['id'],'set_revision':1,'model':'fixture'},'control-art')['run_id']

    def test_pause_resume_cancel_preserve_frozen_output_and_never_dispatch(self):
        original=self.app.run(self.art)['manifest'];decide(self.app,'pause','pause')
        with self.app.store.connect() as db:
            with self.assertRaises(Refusal):queue_control.require_admission(db,self.art)
        self.app=Dreamer(self.data);self.assertEqual(self.app.queue(admission='paused')['total'],1)
        decide(self.app,'resume','resume');decide(self.app,'cancel','cancel')
        with self.assertRaises(Refusal):decide(self.app,'resume','cancelled-cannot-resume')
        decide(self.app,'approve','approve-cancelled')
        self.assertEqual(self.app.queue()['items'][0]['admission'],'cancelled')
        self.assertEqual(self.app.run(self.art)['manifest'],original)
        events=[x for x in self.app.run(self.art)['history'] if x['type']=='card_queue.decision']
        self.assertEqual(len(events),4);self.assertTrue(all(not x['payload']['native_dispatch'] for x in events))

    def test_exact_batch_and_changed_version_refuse_atomically(self):
        self.app.prepare_card_run({'set_id':self.cardset['id'],'set_revision':1,'model':'other'},'control-other')
        frozen=selection(self.app);decide(self.app,'pause','one-only',frozen[:1]);before=self.app.store.verify_history()
        with self.assertRaises(Refusal):decide(self.app,'cancel','stale-batch',frozen)
        self.assertEqual(self.app.store.verify_history(),before)
        self.assertEqual(self.app.queue(admission='paused')['total'],1);self.assertEqual(self.app.queue(admission='open')['total'],1)

    def test_two_interruptions_roll_back_and_replay_retains_decision(self):
        frozen=selection(self.app)
        for i in range(2):
            before=self.app.store.verify_history()
            with patch.object(self.app.store,'event',side_effect=RuntimeError('fixture precommit interruption')):
                with self.assertRaises(RuntimeError):decide(self.app,'pause','interrupted-'+str(i),frozen)
            self.app=Dreamer(self.data);self.assertEqual(self.app.store.verify_history(),before);self.assertEqual(selection(self.app),frozen)
        result=decide(self.app,'pause','committed',frozen);before=self.app.store.verify_history()
        self.app=Dreamer(self.data);self.assertEqual(decide(self.app,'pause','committed',frozen),result);self.assertEqual(self.app.store.verify_history(),before)

    def test_rejection_and_withdrawal_keep_stop_controls_available(self):
        decide(self.app,'reject','reject');self.assertEqual(self.app.queue(blocker='review_rejected')['total'],1)
        with self.app.store.connect() as db:
            with self.assertRaises(Refusal):queue_control.require_admission(db,self.art)
        decide(self.app,'approve','approve');self.assertEqual(self.app.queue(review='approved')['total'],1)
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):decide(self.app,'approve','withdrawn-approval')
        decide(self.app,'cancel','withdrawn-cancel');q=self.app.queue()['items'][0]
        self.assertEqual(q['admission'],'cancelled');self.assertIn('visibility',q)
        self.assertNotIn('Fixture decision',json.dumps(q));self.assertEqual(self.app.queue(review='approved')['total'],0)

    def test_cli_decision_uses_existing_transaction_and_history(self):
        from dreamer.__main__ import main
        p=self.root/'decision.json';p.write_text(json.dumps({'action':'pause','items':selection(self.app),'actor':'Fixture','reason':'Pause only'}));output=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'queue-control',str(p),'--request-key','cli-pause']),contextlib.redirect_stdout(output):self.assertEqual(main(),0)
        self.assertFalse(json.loads(output.getvalue())['native_dispatch']);self.assertEqual(self.app.queue(admission='paused')['total'],1)


class QueueOwnerAdmissionTests(unittest.TestCase):
    def setUp(self):test_card_owner.CardOwnerTests.setUp(self)
    def report(self,fresh):return test_card_owner.CardOwnerTests.report(self,fresh)
    def test_pause_blocks_import_but_not_exact_readback(self):
        test_card_owner.CardOwnerTests.action(self,'check','check-before-pause');decide(self.app,'pause','hold-owner')
        with patch('dreamer.card_owner.invoke',side_effect=AssertionError('must not dispatch')):
            with self.assertRaises(Refusal) as e:card_owner.advance(self.app,{'run_id':self.rid,'action':'apply'},'held-apply')
        self.assertEqual(e.exception.code,'queue_admission_held')
        self.assertEqual(test_card_owner.CardOwnerTests.action(self,'check','allowed-check',self.report(True))['state'],'acknowledged')
        row=self.app.queue()['items'][0];self.assertEqual(row['admission'],'paused');self.assertGreater(row['version'],2)
        self.assertEqual(self.app.run(self.rid)['units'][0]['result']['attempts'],[])


class QueuePermitTests(unittest.TestCase):
    def setUp(self):test_card_execution.CardExecutionTests.setUp(self)
    def test_cancelled_allocation_never_starts_a_worker(self):
        decide(self.app,'cancel','no-new-allocation')
        with patch('dreamer.card_execution.subprocess.Popen',side_effect=AssertionError('no worker')):
            with self.assertRaises(Refusal) as e:self.worker.start(self.p,'cancelled-allocation')
        self.assertEqual(e.exception.code,'queue_admission_held')
        with self.app.store.connect() as db:self.assertNotIn('execution',card_execution.unit(db,self.rid))
    def test_cancel_blocks_new_permit_but_allows_already_admitted_result_registration(self):
        with self.app.store.connect(write=True) as db:
            u=card_execution.unit(db,self.rid);u['execution']={'key':'fixture-allocation','state':'running','image_limit':2,
                'deadline':time.time()+600,'permits':[{'nonce':'a'*32}],'registrations':[]};card_execution.write_unit(db,self.rid,u)
        decide(self.app,'cancel','cancel-next-request');self.worker.context={'run_id':self.rid,'key':'fixture-allocation','config':self.c};self.worker.seen=set()
        sink=io.BytesIO();self.worker.child=SimpleNamespace(stdin=sink)
        try:
            with self.assertRaises(Refusal) as e:self.worker._message({'type':'permit','nonce':'b'*32,'request_hash':'c'*64})
            self.assertEqual(e.exception.code,'queue_admission_held')
            self.worker._message({'type':'registration','nonce':'d'*32,'request_hash':'e'*64})
        finally:self.worker.child=None
        with self.app.store.connect() as db:e=card_execution.unit(db,self.rid)['execution']
        self.assertEqual(len(e['permits']),1);self.assertEqual(len(e['registrations']),1)
