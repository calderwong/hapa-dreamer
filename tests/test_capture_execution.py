import json,os,sqlite3,subprocess,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
import test_capture_plan
from dreamer import capture_execution as ce,capture_plan as cp
from dreamer.store import Refusal

class CaptureExecutionTests(unittest.TestCase):
    def setUp(self):
        test_capture_plan.CapturePlanTests.setUp(self)
        with sqlite3.connect(self.database) as db:
            db.executescript('''CREATE TABLE refresh_events(seq INTEGER PRIMARY KEY,cycle,kind,at,payload_json);
            CREATE TABLE bulk_runs(run_id,source_id,status,created_at,updated_at,active_seconds,initial_bytes,pause_requested,pid,error_code);
            CREATE TABLE bulk_files(run_id,ordinal,captured_bytes,done_bytes,status,attempts,error_code);
            CREATE TABLE bulk_events(seq INTEGER PRIMARY KEY,run_id,kind,recorded_at,payload_json);
            INSERT INTO refresh_events VALUES(1,'control','resume','2026-01-01','{}');''')
        self.result['source_set_digest']='b'*64
        with patch.object(cp,'invoke',return_value=self.result):self.preview=cp.preview(self.app,{},'capture-execution-preview')
        self.worker=ce.Execution(self.app);self.addCleanup(self.worker.close);self.real_popen=subprocess.Popen
        self.p={'preview_id':self.preview['run_id'],'seconds':30}
    def spawn(self,**options):
        def launch(argv,**kw):
            self.options=kw;self.argv=argv
            p=json.loads(argv[-1]);native='bulk:'+ce.digest(['bulk',p['owner']['native_source'],p['native_key']])[:32]
            return self.real_popen([sys.executable,'-E','-s','-B',str(Path(__file__).with_name('capture_execution_fixture.py')),json.dumps({'native_run':native,'source_set_digest':p['source_set_digest'],**options})],**kw)
        return patch('dreamer.capture_execution.subprocess.Popen',side_effect=launch)
    def finish(self):
        end=time.monotonic()+3
        while self.worker.child and time.monotonic()<end:self.worker.poll();time.sleep(.01)
        self.assertIsNone(self.worker.child)
    def test_real_child_completion_key_replay_and_native_receipt(self):
        with self.spawn():r=self.worker.start(self.p,'capture-start-fixture')
        child=self.worker.child;self.assertEqual(self.worker.start(self.p,'capture-start-fixture')['run_id'],r['run_id'])
        self.finish();run=self.app.run(r['run_id']);u=run['units'][0]['result']
        self.assertEqual(u['receipt']['latest']['status'],'complete');self.assertEqual(u['committed_bytes'],240)
        self.assertEqual(ce.latest(self.app)['latest']['id'],r['run_id']);self.assertTrue(self.app.store.verify_history()['ok'])
        self.assertEqual(self.options['env']['HAPA_DREAMER_ROLE'],'capture-execution');self.assertEqual(len(self.options['pass_fds']),1)
        with self.assertRaises(ProcessLookupError):os.kill(child.pid,0)
        self.assertTrue(all(x.closed for x in (child.stdin,child.stdout,child.stderr)))
        with self.assertRaises(Refusal):self.worker.start({'run_id':r['run_id'],'seconds':30},'no-complete-restart')
    def test_two_interruptions_require_readback_and_keep_same_native_scope(self):
        native=None
        for n in range(2):
            with self.spawn(stall=True):r=self.worker.start(self.p,'capture-interruption-'+str(n))
            child=self.worker.child;manifest=self.app.run(r['run_id'])['manifest']
            if native:self.assertEqual(native,manifest['native_run'])
            native=manifest['native_run'];self.worker.close('fixture_interruption');self.assertIsNotNone(child.poll())
            with self.assertRaises(Refusal):self.worker.start(self.p,'no-blind-restart-'+str(n))
            self.worker.reconcile({'run_id':r['run_id']},'capture-readback-'+str(n))
        self.assertEqual(self.app.run(r['run_id'])['units'][0]['result']['attempts'],2)
        with self.assertRaisesRegex(Refusal,'Two windows'):self.worker.start(self.p,'no-third-stall')
    def test_paused_owner_and_changed_preview_do_not_spawn(self):
        with sqlite3.connect(self.database) as db:db.execute("INSERT INTO refresh_events VALUES(2,'control','pause','2026-01-02','{}')")
        with patch.object(ce.subprocess,'Popen') as spawn,self.assertRaises(Refusal):self.worker.start(self.p,'capture-paused-test')
        spawn.assert_not_called();self.assertIsNone(ce.latest(self.app)['latest'])
    def test_active_lifetime_lock_blocks_second_controller_and_deadline_reaps(self):
        with self.spawn(stall=True):r=self.worker.start(self.p,'capture-lock-test')
        second=ce.Execution(self.app)
        with self.assertRaises(Refusal):second.reconcile({'run_id':r['run_id']},'capture-lock-readback')
        child=self.worker.child;self.worker.context['deadline']=time.time()-1;self.worker.poll();self.assertIsNotNone(child.poll())
        self.assertEqual(self.app.run(r['run_id'])['status'],'awaiting_receipt')
    def test_reconcile_is_repeatable_without_consuming_more_attempts(self):
        with self.spawn(stall=True):r=self.worker.start(self.p,'capture-repeat-check')
        self.worker.close('fixture_stop')
        for n in range(3):self.worker.reconcile({'run_id':r['run_id']},'repeat-check-'+str(n))
        u=self.app.run(r['run_id'])['units'][0]['result'];self.assertEqual(u['stalled'],1);self.assertEqual(u['attempts'],1)

    def test_native_readback_retains_publication_watermark(self):
        with sqlite3.connect(self.database) as db:
            db.execute("INSERT INTO bulk_runs VALUES('bulk:repair','source:codex-local-default','complete','today','today',1,0,0,NULL,NULL)")
            db.execute("INSERT INTO bulk_files VALUES('bulk:repair',1,240,240,'complete',3,NULL)")
            db.execute("INSERT INTO bulk_events VALUES(1,'bulk:repair','publication_result','today',?)",(json.dumps({'status':'publication_deferred','source_watermark':42}),))
        receipt=ce.native_read({'owner':{'database':str(self.database)},'native_run':'bulk:repair'})
        self.assertEqual(receipt['reading_publication']['receipt']['source_watermark'],42)
        self.assertEqual(receipt['file_states'],{'complete':1})
        self.assertEqual(receipt['consumed_attempts'],3)

    def test_cycle_requires_exact_completed_capture_and_retains_mining_gap(self):
        from dreamer import cycle_owners
        with self.spawn():r=self.worker.start(self.p,'capture-cycle-fixture')
        with self.app.store.connect() as db:
            ref=cycle_owners.freeze(self.app,db,{'id':r['run_id']},cycle_owners.KINDS[0])
            self.assertFalse(cycle_owners.outcome(self.app,db,ref)['satisfied'])
        self.finish()
        with self.app.store.connect() as db:
            out=cycle_owners.outcome(self.app,db,ref);self.assertTrue(out['satisfied']);self.assertIn('mining',out['reason'])
        with self.app.store.connect(write=True) as db:
            u=ce.unit(db,r['run_id']);u['receipt']['latest']['status']='complete_with_gaps'
            db.execute("UPDATE units SET result=? WHERE run_id=?",(json.dumps(u),r['run_id']))
        with self.app.store.connect() as db:self.assertFalse(cycle_owners.outcome(self.app,db,ref)['satisfied'])
