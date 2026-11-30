"""Dreamer request lifecycle over synthetic native receipts and real catalog checks."""
import copy
import json
import sqlite3
import unittest
from unittest.mock import patch
import test_media_delivery as fixtures
from dreamer import media_ingest as ingest,cycle_owners,discovery
from dreamer.service import Dreamer
from dreamer.store import Refusal


class IngestTests(unittest.TestCase):
    def setUp(self):
        fixtures.DeliveryTests.setUp(self)
        self.owner={'root':str(self.root),'python':'fixture-python','files':{}}
        self.calls=[];self.dispatched=set();self.current=None
        self.patch_config=patch.object(ingest,'configuration',return_value=self.owner);self.patch_config.start();self.addCleanup(self.patch_config.stop)
        self.patch_invoke=patch.object(ingest,'invoke',side_effect=self.native);self.patch_invoke.start();self.addCleanup(self.patch_invoke.stop)

    def native(self,c,args):
        self.calls.append(args)
        if args[0]=='prepare':
            from pathlib import Path
            p=json.loads(Path(args[1]).read_text())
            if self.current is None:self.current={'ok':True,'request_id':p['request_id'],'manifest':{'deadline':9999999999,'max_items':p['max_items']},'execution':{'state':'prepared','attempts':[]},'cycle':None,'counts':{},'execution_holds':[]}
        elif args[0]=='dispatch':
            self.dispatched.add(args[-1]);self.current.update(launch={'running':True,'registered':True,'state':'running','runs':1},execution={'state':'executing','attempts':[{}]})
        elif args[0]=='inspect':
            self.current.update(launch={'running':False,'registered':True,'state':'not running','runs':1},execution={'state':'complete_with_exceptions','attempts':[{}]},cycle={'id':'c1','state':'complete_with_exceptions'},counts={'indexed':4})
        elif args[0]=='stop':self.current.update(stop_requested=True,launch={'running':False,'registered':True,'state':'not running'})
        return copy.deepcopy(self.current)

    def prepare(self):return ingest.prepare(self.app,{'purpose':'Synthetic acquisition journey','max_items':4},'ingest-prepare-0001')['run_id']
    def advance(self,rid,action,key=None):return ingest.advance(self.app,{'run_id':rid,'action':action},key or 'ingest-action-'+action)

    def test_video_revision_backup_only_survives_native_packet(self):
        from pathlib import Path
        request={'purpose':'Preserve current video without deep analysis','mode':'revisions','lane':'video','uuids':['known-video'],'backup_only':True}
        result=ingest.prepare(self.app,request,'video-revision-backup-only')
        m=self.app.run(result['run_id'])['manifest'];p=json.loads(Path(m['packet']).read_text())
        self.assertIs(p['backup_only'],True);self.assertIs(m['backup_only'],True)
        self.assertEqual(p['uuids'],['known-video']);self.assertIn('deep analysis is explicitly deferred',m['scope'])
        with self.assertRaises(Refusal):ingest.prepare(self.app,{**request,'lane':'stills'},'bad-backup-only-lane')

    def test_explicit_retained_original_repair_has_distinct_scope(self):
        request={'purpose':'Repair an already verified retained still','mode':'revisions','lane':'stills','uuids':['known-id'],'reuse_retained_originals':True}
        r=ingest.prepare(self.app,request,'retained-repair')
        m=self.app.run(r['run_id'])['manifest']
        from pathlib import Path
        packet=json.loads(Path(m['packet']).read_text())
        self.assertIs(packet['reuse_retained_originals'],True)
        self.assertIs(m['reuse_retained_originals'],True)
        self.assertIn('No new PhotoKit byte export',m['scope'])
        with self.assertRaises(Refusal):ingest.prepare(self.app,{**request,'lane':'video'},'wrong-repair-lane')
        with self.assertRaises(Refusal):ingest.prepare(self.app,{**request,'reuse_retained_originals':'yes'},'wrong-repair-type')

    def test_prepare_dispatch_readback_exact_evidence_and_cycle_outcome(self):
        rid=self.prepare();self.assertEqual(self.calls,[])
        self.advance(rid,'prepare');self.assertEqual(self.app.run(rid)['status'],'prepared')
        self.advance(rid,'dispatch');self.assertEqual(self.app.run(rid)['status'],'running')
        with self.app.store.connect() as db:self.assertFalse(cycle_owners.outcome(self.app,db,{'id':rid})['satisfied'])
        with sqlite3.connect(self.journal) as db:db.execute("UPDATE items SET state='indexed'")
        self.advance(rid,'inspect');result=self.app.run(rid)
        self.assertEqual(result['media_ingest']['verified_indexed_items'],4)
        ids=[r['observation']['id'] for item in result['media_ingest']['resources'] for r in item['resources']]
        self.assertEqual(ids,['o1','o2','o3','o3'])
        with self.app.store.connect() as db:self.assertTrue(cycle_owners.outcome(self.app,db,{'id':rid})['satisfied'])
        self.assertEqual(ingest.latest(self.app)['run']['id'],rid)
        with self.app.store.connect() as db:discovery._permit(self.app,db,'run',result)

    def test_dispatch_ack_loss_reuses_native_request_key(self):
        rid=self.prepare();self.advance(rid,'prepare');original=self.app.store.event
        def fail(db,typ,payload,key):
            if typ=='media_ingest.action_result':raise RuntimeError('lost commit')
            return original(db,typ,payload,key)
        with patch.object(self.app.store,'event',side_effect=fail):
            with self.assertRaises(RuntimeError):self.advance(rid,'dispatch')
        self.app=Dreamer(self.data);self.advance(rid,'dispatch')
        self.assertEqual(len(self.dispatched),1)
        count=len(self.calls);self.advance(rid,'dispatch');self.assertEqual(len(self.calls),count)
        with self.assertRaises(Refusal):self.advance(rid,'stop','ingest-action-dispatch')

    def test_transport_failure_preserves_request_for_inspection(self):
        rid=self.prepare();self.advance(rid,'prepare')
        with patch.object(ingest,'invoke',side_effect=Refusal('timeout','Inspect the same request.')):
            result=self.advance(rid,'dispatch')
        self.assertEqual(result['state'],'needs_attention');saved=self.app.run(rid)
        self.assertIsNotNone(saved['media_ingest']['receipt']);self.assertIn('Inspect',saved['media_ingest']['error'])
        self.advance(rid,'stop');self.assertEqual(self.app.run(rid)['status'],'stopped')

    def test_preparation_ack_loss_can_inspect_same_native_request(self):
        rid=self.prepare()
        def lost(c,args):
            self.native(c,args)
            raise Refusal('timeout','Preparation acknowledgement lost.')
        with patch.object(ingest,'invoke',side_effect=lost):self.advance(rid,'prepare')
        self.assertIsNone(self.app.run(rid)['media_ingest']['receipt'])
        self.advance(rid,'inspect')
        self.assertEqual(self.app.run(rid)['media_ingest']['receipt']['request_id'],self.current['request_id'])
        self.assertEqual(sum(a[0]=='prepare' for a in self.calls),1)

    def test_previous_exit_does_not_mask_running_job(self):
        rid=self.prepare();self.advance(rid,'prepare')
        self.current['last_launch_exit']={'state':'held','error':'Earlier launch'}
        self.advance(rid,'dispatch')
        self.assertEqual(self.app.run(rid)['status'],'running')

    def test_reconciled_interruption_keeps_old_hold_visible_without_masking_continuation(self):
        rid=self.prepare();self.advance(rid,'prepare')
        self.current.update(last_launch_exit={'state':'held','at':10,'error':'Earlier interrupted coordinator'},execution={'state':'yielded','attempts':[{'state':'interrupted'}],'reconciled_at':20})
        self.advance(rid,'reconcile');saved=self.app.run(rid)
        self.assertEqual(saved['status'],'yielded');self.assertEqual(saved['media_ingest']['receipt']['last_launch_exit']['error'],'Earlier interrupted coordinator')
        self.current['last_launch_exit']['at']=30
        self.advance(rid,'reconcile','newer-native-hold');self.assertEqual(self.app.run(rid)['status'],'held')

    def test_partial_native_result_cannot_satisfy_cycle(self):
        rid=self.prepare();self.advance(rid,'prepare');self.advance(rid,'inspect')
        self.assertEqual(self.app.run(rid)['media_ingest']['verified_indexed_items'],3)
        with self.app.store.connect() as db:self.assertFalse(cycle_owners.outcome(self.app,db,{'id':rid})['satisfied'])

    def test_failed_index_exposes_reason_and_preserves_backup_receipt(self):
        rid=self.prepare();self.advance(rid,'prepare')
        with sqlite3.connect(self.journal) as db:db.execute("UPDATE items SET state='failed',error='external_media_unavailable' WHERE uuid='u1'")
        self.advance(rid,'inspect')
        item=self.app.run(rid)['media_ingest']['resources'][0]
        self.assertEqual(item['state'],'failed');self.assertEqual(item['error'],'external_media_unavailable')
        self.assertTrue(item['original_receipt']['recorded']);self.assertFalse(item['satisfied'])

    def test_changed_owner_prevents_dispatch_but_saved_run_remains(self):
        rid=self.prepare();self.advance(rid,'prepare')
        self.patch_config.stop()
        with patch.object(ingest,'configuration',return_value={**self.owner,'changed':True}):
            with self.assertRaises(Refusal):self.advance(rid,'dispatch')
        self.assertEqual(self.app.run(rid)['manifest']['native_request'],self.current['request_id'])

    def test_reviewed_code_update_allows_inspection_and_stop_without_renewing_execution(self):
        self.owner['files']={'dreamer_ingest/launch.py':'old-reviewed-code'}
        rid=self.prepare();self.advance(rid,'prepare')
        frozen=copy.deepcopy(self.app.run(rid)['manifest'])
        self.owner['files']={'dreamer_ingest/launch.py':'new-reviewed-code'}
        from pathlib import Path
        Path(frozen['packet']).unlink()
        self.advance(rid,'inspect');self.advance(rid,'stop')
        self.assertEqual(self.app.run(rid)['status'],'stopped')
        self.assertEqual(self.app.run(rid)['manifest'],frozen)
        self.patch_invoke.target.invoke.assert_called_with(self.owner,['stop',frozen['native_request']])
        self.advance(rid,'release')
        self.patch_invoke.target.invoke.assert_called_with(self.owner,['release',frozen['native_request']])
        for action in ('prepare','dispatch','reconcile'):
            with self.assertRaises(Refusal):self.advance(rid,action,'changed-code-'+action)
        self.assertFalse(self.dispatched)

    def test_stop_never_follows_a_changed_owner_identity(self):
        rid=self.prepare();self.advance(rid,'prepare');before=len(self.calls)
        for field in ('root','python','entrypoint'):
            with patch.object(ingest,'configuration',return_value={**self.owner,field:'other-owner'}):
                with self.assertRaises(Refusal):self.advance(rid,'stop','changed-'+field)
        self.assertEqual(len(self.calls),before)

    def test_control_revision_is_pinned_between_intent_and_invocation(self):
        self.owner['files']={'dreamer_ingest/launch.py':'old-code'}
        rid=self.prepare();self.advance(rid,'prepare');before=len(self.calls)
        first={**self.owner,'files':{'dreamer_ingest/launch.py':'reviewed-code'}}
        second={**self.owner,'files':{'dreamer_ingest/launch.py':'another-revision'}}
        with patch.object(ingest,'configuration',side_effect=[first,second]):
            result=self.advance(rid,'stop')
        self.assertEqual(result['state'],'needs_attention')
        self.assertIn('Owner changed before dispatch',result['error'])
        self.assertEqual(len(self.calls),before)

    def test_video_selection_uses_video_route_packet_and_cycle_criterion(self):
        rid=ingest.prepare(self.app,{'purpose':'New video journey','max_items':4,'lane':'video','max_video_seconds':120},'video-ingest-prepare')['run_id']
        self.patch_config.target.configuration.assert_called_with(self.app,'video','new')
        self.advance(rid,'prepare')
        from pathlib import Path
        packet=json.loads(Path(self.app.run(rid)['manifest']['packet']).read_text())
        self.assertEqual(packet['max_video_seconds'],120)
        with sqlite3.connect(self.journal) as db:db.execute("UPDATE items SET state='indexed_partial'")
        with patch.object(ingest.media_delivery,'configuration',wraps=ingest.media_delivery.configuration) as route:
            self.advance(rid,'inspect');route.assert_called_with(self.app,'video')
        run=self.app.run(rid);self.assertIn('speech/audio',run['media_ingest']['scope'])
        with self.app.store.connect() as db:outcome=cycle_owners.outcome(self.app,db,{'id':rid})
        self.assertTrue(outcome['satisfied']);self.assertEqual(outcome['criterion'],'new_videos_indexed_with_catalog_evidence')

    def test_video_length_and_lane_validation(self):
        for value in [0,3601,True,'600']:
            with self.assertRaises(Refusal):ingest.prepare(self.app,{'purpose':'Invalid','max_items':1,'lane':'video','max_video_seconds':value},'invalid-video')
        with self.assertRaises(Refusal):ingest.prepare(self.app,{'purpose':'Invalid','max_items':1,'lane':'unknown'},'invalid-lane')


if __name__=='__main__':unittest.main()
