import json
from pathlib import Path
import shutil
import subprocess
import time
import unittest
from unittest.mock import patch
import test_cycle
from dreamer import card_owner
from dreamer.service import Dreamer
from dreamer.store import Refusal

OWNER=Path('/Users/calderwong/Desktop/hapa-avatar-builder/cli/hell-week-designs.cjs').resolve()

class CardOwnerTests(unittest.TestCase):
    def setUp(self):
        test_cycle.CycleTests.setUp(self)
        self.config={'fixture':'no native writes'}
        self.guard=patch('dreamer.card_owner.configuration',return_value=self.config);self.guard.start();self.addCleanup(self.guard.stop)
        self.art=self.app.prepare_card_run({'set_id':self.cardset['id'],'set_revision':1,'model':'fixture-model','settings':{'width':1024,'height':1536}},'owner-art')['run_id']
        self.p={'illustration_run':self.art,'author':'Fixture','quality':'low'}
        self.rid=card_owner.prepare(self.app,self.p,'owner-prepare')['run_id']
        self.m=self.app.run(self.rid)['manifest']
    def report(self,fresh):
        p=json.loads((Path(self.m['folder'])/'packet.json').read_text())
        return {'ok':True,'owner':'hapa-avatar-builder','id':self.m['native_run'],'nativeDispatch':False,'packetHash':self.m['packet_sha256'],'fresh':fresh,
            'cards':[{'id':'native-card-'+str(i),'source':x['record'],'promptSha256':x['prompt_sha256'],'state':'designed','image':None,'registration':None} for i,x in enumerate(p['cards'])] if fresh else []}
    def action(self,action,key,report=None):
        with patch('dreamer.card_owner.invoke',return_value=report or self.report(False)):
            return card_owner.advance(self.app,{'run_id':self.rid,'action':action},key)
    def test_exact_packet_validates_in_real_owner_without_dispatch(self):
        if not OWNER.is_file() or not shutil.which('node'):self.skipTest('Native owner or Node unavailable')
        result=subprocess.run([shutil.which('node'),str(OWNER),'prepare',str(Path(self.m['folder'])/'packet.json'),'--dry-run'],capture_output=True,text=True,timeout=5,env={'PATH':'/usr/bin:/bin','HAPA_DREAMER_ROLE':'card-owner-test'})
        self.assertEqual(result.returncode,0,result.stderr);out=json.loads(result.stdout)
        self.assertEqual(out['packetHash'],self.m['packet_sha256']);self.assertEqual(out['id'],self.m['native_run']);self.assertFalse(out['nativeDispatch'])
    def test_handoff_readback_projects_queue_and_reuses_run(self):
        self.assertEqual(self.action('check','owner-check')['state'],'ready')
        applied=self.action('apply','owner-apply');self.assertEqual(applied['state'],'needs_reconciliation')
        self.assertEqual(self.action('apply','owner-apply'),applied)
        self.assertEqual(self.action('check','owner-readback',self.report(True))['state'],'acknowledged')
        row=self.app.queue()['items'][0];self.assertEqual(row['state'],'owner_design_ready');self.assertEqual(row['body']['owner_receipt']['source']['id'],row['body']['id'])
        self.assertEqual(self.app.run(self.art)['card_owner_delivery']['id'],self.rid)
        with self.assertRaises(Refusal):card_owner.prepare(self.app,self.p,'owner-repeat-prepare')
        self.assertTrue(self.app.store.verify_history()['ok'])
    def test_mismatching_receipt_does_not_project_false_progress(self):
        r=self.report(True);r['cards'][0]['source']['digest']='a'*64
        with self.assertRaises(Refusal):card_owner.validate_report(self.m,r,False)
        r=self.report(True);r['cards']=[]
        with self.assertRaises(Refusal):card_owner.validate_report(self.m,r,False)
        self.assertEqual(self.app.queue()['items'][0]['state'],'needs_design_review')
    def test_two_lost_acknowledgements_preserve_attempt_and_require_check(self):
        self.action('check','owner-check-before-loss')
        def lost(*args):raise SystemExit(73)
        with patch('dreamer.card_owner.invoke',side_effect=lost):
            with self.assertRaises(SystemExit):card_owner.advance(self.app,{'run_id':self.rid,'action':'apply'},'owner-lost-apply')
        with self.assertRaises(Refusal):self.action('apply','owner-lost-apply')
        self.app=Dreamer(self.data)
        with patch('dreamer.delivery.time.time',return_value=time.time()+76),patch('dreamer.card_owner.invoke',side_effect=lost):
            with self.assertRaises(SystemExit):card_owner.advance(self.app,{'run_id':self.rid,'action':'check'},'owner-lost-check')
        with patch('dreamer.delivery.time.time',return_value=time.time()+152):
            self.assertEqual(self.action('check','owner-final-check',self.report(True))['state'],'acknowledged')
        self.assertEqual(self.app.run(self.rid)['delivery_telemetry']['apply_attempts'],1)
    def test_payload_change_and_source_withdrawal_block_dispatch(self):
        packet=Path(self.m['folder'])/'packet.json';old=packet.read_bytes();packet.write_text('{}')
        with self.assertRaises(Refusal):self.action('check','owner-tampered')
        packet.write_bytes(old)
        self.app.store.mutation('owner-withdraw',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,)) and {'ok':True}))
        with self.assertRaises(Refusal):self.action('check','owner-restricted')
        row=next(r for r in self.app.runs()['items'] if r['id']==self.rid);self.assertEqual(row['delivery_telemetry']['apply_attempts'],0);self.assertIn('visibility',row)
    def test_config_drift_and_unsupported_settings_do_not_fall_back(self):
        with patch('dreamer.card_owner.configuration',return_value={'changed':True}):
            with self.assertRaises(Refusal):self.action('check','owner-drift')
        other=self.app.prepare_card_run({'set_id':self.cardset['id'],'set_revision':1,'model':'Undecided model','settings':{}},'owner-invalid-art')['run_id']
        with self.assertRaises(Refusal):card_owner.prepare(self.app,{**self.p,'illustration_run':other},'owner-invalid-model')
    def test_child_configuration_and_cleanup_are_bounded(self):
        from unittest.mock import MagicMock
        proc=MagicMock();proc.pid=987654321;proc.returncode=0;proc.communicate.return_value=(json.dumps(self.report(False)).encode(),b'')
        m={**self.m,'owner_config':{'node':'/fixture/node','root':'/fixture/builder'}}
        with patch('dreamer.card_owner.subprocess.Popen',return_value=proc) as spawn,patch('dreamer.card_owner.os.killpg') as kill:
            card_owner.invoke(m,False)
        argv=spawn.call_args.args[0];self.assertEqual(argv[:3],['/fixture/node','/fixture/builder/cli/hell-week-designs.cjs','check'])
        opts=spawn.call_args.kwargs;self.assertTrue(opts['start_new_session']);self.assertEqual(set(opts['env']),{'PATH','HOME','HAPA_DREAMER_ROLE'});self.assertNotIn('shell',opts)
        proc.communicate.assert_called_once_with(timeout=60);proc.wait.assert_called();kill.assert_called();proc.stdout.close.assert_called()
