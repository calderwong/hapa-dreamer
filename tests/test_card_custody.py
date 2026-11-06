import contextlib,io,json,shutil,subprocess,time,unittest
from pathlib import Path
from unittest.mock import patch
import test_card_owner
from dreamer import card_custody
from dreamer.service import Dreamer
from dreamer.store import Refusal


class CardCustodyTests(unittest.TestCase):
    def setUp(self):
        test_card_owner.CardOwnerTests.setUp(self)
        self.custody_guard=patch('dreamer.card_custody.configuration',return_value={'api_base':'http://127.0.0.1:8797','files':{}})
        self.custody_guard.start();self.addCleanup(self.custody_guard.stop)
        packet=json.loads((Path(self.m['folder'])/'packet.json').read_text());self.source=packet['cards'][0]['record']
        report=test_card_owner.CardOwnerTests.report(self,True)
        test_card_owner.CardOwnerTests.action(self,'check','custody-import-ack',report)
    def report(self,action,exists=False):
        return {'ok':True,'exists':exists,'source':self.source,'receipt':{'cardId':'native'} if exists else None,'action':action,'publication':{'state':'not_checked','durableAcknowledgement':False}}
    def call(self,action,key,exists=False):
        with patch('dreamer.card_custody.invoke',return_value=self.report(action,exists)):
            return card_custody.operate(self.app,{'run_id':self.rid,'source':self.source,'action':action},key)
    def test_check_create_queue_and_replay_keep_artwork_separate(self):
        original=self.app.run(self.rid)['status'];self.assertEqual(self.call('check','custody-first')['state'],'ready')
        result=self.call('create','custody-create',True);self.assertEqual(result['state'],'origin_verified')
        with patch('dreamer.card_custody.invoke',side_effect=AssertionError('duplicate write')):
            self.assertEqual(self.call('create','custody-create',True),result)
        q=self.app.queue()['items'][0];self.assertEqual(q['state'],'owner_design_ready');self.assertTrue(q['body']['custody_receipt']['exists'])
        self.assertEqual(self.app.run(self.rid)['status'],original);self.assertFalse(q['body']['custody_receipt']['publication']['durableAcknowledgement'])
        with self.assertRaises(Refusal):self.call('create','custody-extra-write',True)

    def test_paused_queue_blocks_birth_but_preserves_readback(self):
        from test_queue_control import decide
        self.call('check','custody-before-pause');decide(self.app,'pause','custody-paused')
        with self.assertRaises(Refusal) as e:self.call('create','custody-held-create',True)
        self.assertEqual(e.exception.code,'queue_admission_held')
        self.assertEqual(self.call('check','custody-paused-check')['state'],'ready')
        self.assertEqual(self.app.run(self.rid)['units'][0]['result']['custody'][self.source['id']]['attempts'],[])
    def test_two_interruptions_preserve_consumed_attempt_and_reconcile(self):
        self.call('check','custody-precheck')
        for i,action in enumerate(['create','check']):
            with patch('dreamer.card_custody.time.time',return_value=time.time()+i*76),patch('dreamer.card_custody.invoke',side_effect=SystemExit(73)):
                with self.assertRaises(SystemExit):card_custody.operate(self.app,{'run_id':self.rid,'source':self.source,'action':action},'custody-lost-'+str(i))
            self.app=Dreamer(self.data)
        with patch('dreamer.card_custody.time.time',return_value=time.time()+152):
            with self.assertRaises(Refusal):self.call('create','custody-no-blind-retry')
            self.assertEqual(self.call('check','custody-reconcile',True)['state'],'origin_verified')
        entry=self.app.run(self.rid)['units'][0]['result']['custody'][self.source['id']]
        self.assertEqual(len(entry['attempts']),1);self.assertEqual(entry['checks'],3);self.assertTrue(self.app.store.verify_history()['ok'])
    def test_source_owner_deadline_and_foreign_selection_hold(self):
        self.call('check','custody-gates-check')
        with patch('dreamer.card_custody.configuration',return_value={'changed':True}):
            with self.assertRaises(Refusal):self.call('create','custody-route-drift')
        with patch('dreamer.card_custody.time.time',return_value=time.time()+90000):
            with self.assertRaises(Refusal):self.call('create','custody-expired')
        with self.assertRaises(Refusal):card_custody.operate(self.app,{'run_id':self.rid,'source':{**self.source,'revision':2},'action':'check'},'custody-wrong-revision')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):self.call('create','custody-withdrawn')
    def test_import_required_and_checks_do_not_reset(self):
        with self.app.store.connect(write=True) as db:
            row=db.execute('SELECT result FROM units WHERE run_id=?',(self.rid,)).fetchone();u=json.loads(row[0]);u['receipt']=None;db.execute('UPDATE units SET result=? WHERE run_id=?',(json.dumps(u),self.rid))
        with self.assertRaises(Refusal):self.call('check','custody-no-import')
    def test_cli_uses_shared_journal(self):
        from dreamer.__main__ import main
        p=self.root/'custody.json';p.write_text(json.dumps({'run_id':self.rid,'source':self.source,'action':'check'}));out=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'card-owner-custody',str(p),'--request-key','custody-cli']),patch('dreamer.card_custody.invoke',return_value=self.report('check')),contextlib.redirect_stdout(out):
            self.assertEqual(main(),0)
        self.assertEqual(json.loads(out.getvalue())['state'],'ready')
    def test_real_native_birth_survives_two_interruptions_without_artwork(self):
        root=test_card_owner.OWNER.parent.parent;node=shutil.which('node')
        if not root.is_dir() or not node:self.skipTest('Native owner fixture unavailable')
        result=subprocess.run([node,str(Path(__file__).with_name('card_custody_fixture.cjs')),str(Path(self.m['folder'])/'packet.json'),str(self.root.resolve()/'custody-native-fixture'),str(root)],capture_output=True,text=True,timeout=15,env={'PATH':'/usr/bin:/bin','HAPA_DREAMER_ROLE':'custody-fixture'})
        self.assertEqual(result.returncode,0,result.stderr);r=json.loads(result.stdout);self.assertEqual(r['nativeCoreCreates'],1);self.assertEqual(r['providerCalls'],0);self.assertTrue(r['pauseUnchanged'])
