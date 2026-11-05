import json,os,shutil,subprocess,sys,time,unittest
from pathlib import Path
from unittest.mock import patch
import test_card_owner
from dreamer import card_execution,card_owner
from dreamer.store import Refusal,encoded

class CardExecutionTests(unittest.TestCase):
    def setUp(self):
        test_card_owner.CardOwnerTests.setUp(self)
        self.config.update(root=str(self.root.resolve()),profile=str(self.root.resolve()/'profile'),node=shutil.which('node'))
        self.m['owner_config']=self.config
        with self.app.store.connect(write=True) as db:db.execute('UPDATE runs SET manifest=? WHERE id=?',(encoded(self.m),self.rid))
        report=test_card_owner.CardOwnerTests.report(self,True)
        with patch('dreamer.card_owner.invoke',return_value=report):card_owner.advance(self.app,{'run_id':self.rid,'action':'check'},'execution-import-readback')
        self.c={'electron':sys.executable,'api_base':'http://127.0.0.1:1','files':{}}
        guard=patch('dreamer.card_execution.configuration',return_value=self.c);guard.start();self.addCleanup(guard.stop)
        self.worker=card_execution.Execution(self.app);self.addCleanup(self.worker.close)
        self.p={'run_id':self.rid,'image_limit':1,'seconds':600,'author':'Synthetic fixture','authorize_paid_requests':True,'resume_paused':False}
        self.native_popen=subprocess.Popen
    def spawn(self,stall=False,delay=.2):
        def launch(argv,**kw):
            self.argv=argv;self.opts=kw
            return self.native_popen([sys.executable,'-B',str(Path(__file__).with_name('execution_child_fixture.py')),json.dumps({'id':self.m['native_run'],'packetHash':self.m['packet_sha256'],'stall':stall,'delay':delay})],**kw)
        return patch('dreamer.card_execution.subprocess.Popen',side_effect=launch)
    def finish(self):
        end=time.monotonic()+3
        while self.worker.child and time.monotonic()<end:self.worker.poll();time.sleep(.01)
        self.assertIsNone(self.worker.child)
    def execution(self):return self.app.run(self.rid)['units'][0]['result']['execution']
    def test_owned_pipe_worker_nonblocking_permits_and_repeat_key(self):
        with self.spawn():
            begin=time.monotonic();r=self.worker.start(self.p,'execution-real-pipe');self.assertLess(time.monotonic()-begin,1)
        pid=self.worker.child.pid
        self.assertEqual(self.worker.start(self.p,'execution-real-pipe')['execution_key'],r['execution_key'])
        self.assertEqual(self.worker.child.pid,pid)
        self.finish();e=self.execution();self.assertEqual(e['state'],'observed');self.assertEqual(len(e['permits']),1)
        self.assertEqual(e['receipt']['imageCount'],1);self.assertEqual(self.app.run(self.rid)['status'],'acknowledged')
        self.assertEqual(set(self.opts['env']),{'PATH','HOME','UV_THREADPOOL_SIZE','HAPA_DREAMER_ROLE'})
        self.assertTrue(self.opts['start_new_session']);self.assertEqual(self.argv[1],str(Path(card_execution.__file__).resolve().parents[1]/'scripts/builder_execute.cjs'))
        with self.assertRaises(ProcessLookupError):os.kill(pid,0)
        summary=next(x for x in self.app.runs()['items'] if x['id']==self.rid);self.assertEqual(summary['artwork_execution']['permits_consumed'],1)
        self.assertTrue(self.app.store.verify_history()['ok'])
    def test_two_interruptions_preserve_allocation_require_readback_and_never_autostart(self):
        for n in range(2):
            with self.spawn(True):self.worker.start(self.p,'execution-interrupt-'+str(n))
            child=self.worker.child;self.worker.close('fixture_interruption');self.assertIsNotNone(child.poll())
            self.assertEqual(self.execution()['state'],'awaiting_receipt')
            with self.assertRaises(Refusal):self.worker.start(self.p,'execution-blind-'+str(n))
            with patch('dreamer.card_control.invoke',return_value={'workerActive':False,'pauseRequested':False,'pendingCalls':[],'nativeDispatch':False}):
                self.worker.reconcile({'run_id':self.rid},'execution-reconcile-'+str(n))
            self.assertEqual(self.execution()['state'],'observed')
        events=self.app.run(self.rid)['history'];self.assertEqual(sum(e['type']=='card_execution.allocated' for e in events),2)
    def test_permission_withdrawal_and_request_limit_before_permit(self):
        with self.spawn():self.worker.start(self.p,'execution-withdrawal')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        self.finish()
        with self.app.store.connect() as db:e=card_execution.unit(db,self.rid)['execution']
        self.assertEqual(len(e['permits']),0);self.assertEqual(e['state'],'awaiting_receipt')
    def test_expired_window_and_duplicate_permit_do_not_authorize(self):
        with self.spawn(True):self.worker.start(self.p,'execution-expiry')
        message={'type':'permit','nonce':'a'*32,'request_hash':'b'*64}
        self.worker._message(message)
        with self.assertRaises(Refusal):self.worker._message(message)
        self.assertEqual(len(self.execution()['permits']),1)
        self.worker.context['deadline']=time.time()-1;self.worker.poll();self.assertIsNone(self.worker.child)
        self.assertEqual(self.execution()['reason'],'deadline')
    def test_explicit_allocation_required_and_startup_passive(self):
        self.worker.poll();self.assertIsNone(self.worker.child)
        for edit in ({'authorize_paid_requests':False},{'seconds':30},{'image_limit':0},{'resume_paused':None}):
            with self.assertRaises(Refusal):self.worker.start({**self.p,**edit},'execution-invalid-'+str(edit))
        self.assertNotIn('execution',self.app.run(self.rid)['units'][0]['result'])
    def test_real_native_engine_retains_image_across_two_registration_interruptions(self):
        node=shutil.which('node');root=test_card_owner.OWNER.parent.parent
        if not node or not root.is_dir():self.skipTest('Native modules unavailable')
        p=subprocess.run([node,str(Path(__file__).with_name('card_execution_fixture.cjs')),str(Path(self.m['folder'])/'packet.json'),str(self.root.resolve()/'native-execution'),str(root)],capture_output=True,text=True,timeout=8,env={'PATH':'/usr/bin:/bin','HAPA_DREAMER_ROLE':'execution-fixture'})
        self.assertEqual(p.returncode,0,p.stderr);r=json.loads(p.stdout);self.assertEqual(r['fetches'],1);self.assertEqual(r['interruptions'],2)

    def test_http_stays_responsive_during_owned_execution(self):
        import http.client,select
        child=None
        try:
            child=self.native_popen([sys.executable,'-B',str(Path(__file__).with_name('execution_http_fixture.py'))],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={'PATH':'/usr/bin:/bin','HAPA_DREAMER_FIXTURE':'execution-http'},start_new_session=True)
            self.assertTrue(select.select([child.stdout],[],[],5)[0],'Fixture readiness expired')
            line=child.stdout.readline();self.assertTrue(line,'Fixture exited before readiness');ready=json.loads(line)
            def request(method,path,p=None,key=None):
                c=http.client.HTTPConnection('127.0.0.1',ready['port'],timeout=2)
                try:
                    headers={'Authorization':'Bearer '+ready['token'],'Content-Type':'application/json'}
                    if key:headers['Idempotency-Key']=key
                    c.request(method,path,json.dumps(p) if p is not None else None,headers);r=c.getresponse();raw=r.read();self.assertEqual(r.status,200,raw);return json.loads(raw)
                finally:c.close()
            started=time.monotonic();request('POST','/v1/dreamer/card-owner/execute',ready['payload'],'http-native-execution');self.assertLess(time.monotonic()-started,1)
            started=time.monotonic();request('GET','/health');self.assertLess(time.monotonic()-started,.5)
            state=request('GET','/v1/dreamer/runs/detail?id='+ready['run_id'])['units'][0]['result']['execution'];self.assertEqual(state['state'],'running')
            end=time.monotonic()+5
            while state['state']=='running' and time.monotonic()<end:
                time.sleep(.05);state=request('GET','/v1/dreamer/runs/detail?id='+ready['run_id'])['units'][0]['result']['execution']
            self.assertEqual(state['state'],'observed');self.assertEqual(len(state['permits']),1)
        finally:
            if child:
                child.terminate()
                try:child.wait(timeout=3)
                except subprocess.TimeoutExpired:child.kill();child.wait(timeout=2)
                child.stdout.close();child.stderr.close()

    def test_registration_rechecks_permission_without_charging_image_allowance(self):
        with self.spawn(True):self.worker.start(self.p,'execution-registration')
        self.worker._message({'type':'registration','nonce':'c'*32,'request_hash':'d'*64})
        self.assertEqual(len(self.execution()['permits']),0)
        self.assertEqual(len(self.execution()['registrations']),1)
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):self.worker._message({'type':'registration','nonce':'e'*32,'request_hash':'f'*64})
