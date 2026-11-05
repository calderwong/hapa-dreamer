import contextlib,io,json,subprocess,shutil,time,unittest
from pathlib import Path
from unittest.mock import patch,MagicMock
import test_card_owner
from dreamer import card_control
from dreamer.service import Dreamer
from dreamer.store import Refusal

class CardControlTests(unittest.TestCase):
    def setUp(self):test_card_owner.CardOwnerTests.setUp(self)
    def receipt(self,action,pause=False):return {'ok':True,'owner':'hapa-avatar-builder','id':self.m['native_run'],'packetHash':self.m['packet_sha256'],'action':action,'pauseRequested':pause,'workerActive':False,'nativeDispatch':False,'attempts':0,'pendingCalls':[]}
    def call(self,action,key):
        with patch('dreamer.card_control.invoke',return_value=self.receipt(action,action=='pause')):
            return card_control.operate(self.app,{'run_id':self.rid,'action':action},key)
    def test_pause_is_separate_from_import_and_replay_cannot_dispatch(self):
        before=self.app.run(self.rid)['status'];r=self.call('pause','control-pause-key')
        self.assertEqual(self.app.run(self.rid)['status'],before);self.assertTrue(r['receipt']['pauseRequested'])
        with patch('dreamer.card_control.invoke',side_effect=AssertionError('repeated dispatch')):
            self.assertEqual(card_control.operate(self.app,{'run_id':self.rid,'action':'pause'},'control-pause-key'),r)
        self.assertEqual(self.app.run(self.rid)['delivery_telemetry']['apply_attempts'],0)
        with self.assertRaises(Refusal):self.call('resume','control-resume-denied')
    def test_two_interruptions_resolve_by_readback_preserving_history(self):
        original=self.app.run(self.rid)['status']
        for n in range(2):
            key='control-interrupted-'+str(n)
            with patch('dreamer.card_control.invoke',side_effect=SystemExit(73)):
                with self.assertRaises(SystemExit):card_control.operate(self.app,{'run_id':self.rid,'action':'pause'},key)
            with self.assertRaises(Refusal):self.call('pause',key)
            with patch('dreamer.card_control.time.time',return_value=time.time()+76):
                with self.assertRaises(Refusal):self.call('pause',key+'-blind')
                self.call('check',key+'-readback')
            self.assertEqual(self.app.run(self.rid)['status'],original)
        self.assertTrue(self.app.store.verify_history()['ok'])
    def test_owner_change_and_source_withdrawal_refuse_before_dispatch(self):
        with patch('dreamer.card_owner.configuration',return_value={'changed':True}):
            with self.assertRaises(Refusal):self.call('pause','control-owner-drift')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):self.call('pause','control-withdrawn')
    def test_child_uses_pinned_owner_and_rejects_mismatching_receipt(self):
        c={'node':'/fixture/node','root':'/fixture/builder','profile':'/fixture/profile'};m={**self.m,'owner_config':c}
        with patch('dreamer.card_owner.invoke_command') as call:
            card_control.invoke(m,'pause')
        argv=call.call_args.args[1];self.assertEqual(argv[-1],'pause');self.assertEqual(call.call_args.args[3],'card-owner-control');validate=call.call_args.args[2]
        self.assertTrue(validate(self.receipt('pause',True))['pauseRequested'])
        with self.assertRaises(Refusal):validate(self.receipt('pause',False))
    def test_real_native_module_pause_retains_designs_without_media_or_provider(self):
        owner=test_card_owner.OWNER.parent.parent;node=shutil.which('node')
        if not owner.is_dir() or not node:self.skipTest('Native fixture module unavailable')
        result=subprocess.run([node,str(Path(__file__).with_name('card_control_fixture.cjs')),str(Path(self.m['folder'])/'packet.json'),str(self.root.resolve()/'control-native-fixture'),str(owner)],capture_output=True,text=True,timeout=5,env={'PATH':'/usr/bin:/bin','HAPA_DREAMER_ROLE':'control-fixture'})
        self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(json.loads(result.stdout)['providerCalls'],0)

    def test_cli_uses_same_control_journal(self):
        from dreamer.__main__ import main
        payload=self.root/'control.json';payload.write_text(json.dumps({'run_id':self.rid,'action':'check'}));out=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'card-owner-control',str(payload),'--request-key','control-cli-check']),patch('dreamer.card_control.invoke',return_value=self.receipt('check')),contextlib.redirect_stdout(out):
            self.assertEqual(main(),0)
        self.assertFalse(json.loads(out.getvalue())['receipt']['pauseRequested'])
        self.assertEqual(self.app.run(self.rid)['units'][0]['result']['control']['state'],'observed')
