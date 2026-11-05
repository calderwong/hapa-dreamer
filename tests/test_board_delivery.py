import json,shutil,hashlib,sqlite3,time,unittest
from pathlib import Path
from unittest.mock import patch
import test_work as fixtures
from dreamer import board_delivery as delivery
from dreamer.service import Dreamer
from dreamer.store import Refusal

PATCH=Path('/Users/calderwong/Documents/Codex/2026-05-27/can-you-generate-me-some-concept/hapa-overwatch-kanban')
FILES=['src/overwatch-core.mjs','src/avatar-board-contract.mjs','src/proposal-contract.mjs','bin/guarded-proposal.mjs']

class BoardDeliveryTests(unittest.TestCase):
    tearDown=fixtures.WorkTests.tearDown
    write=fixtures.WorkTests.write
    proposal=fixtures.WorkTests.proposal
    def setUp(self):
        if not (PATCH/'src/proposal-contract.mjs').is_file():self.skipTest('Reviewed native owner unavailable; integration unqualified')
        fixtures.WorkTests.setUp(self)
        self.root=self.root.resolve();self.data=self.root/'data';self.native=self.root/'native';self.node=Path(shutil.which('node')).resolve()
        for name in FILES:
            target=self.native/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((PATCH/name).read_bytes())
        self.events[0]['payload'].update(column='backlog',dependsOn=[]);self.events[1]['payload']['dependsOn']=[]
        self.log=self.native/'data/fixture/events.ndjson';self.log.parent.mkdir(parents=True);self.write()
        conf=self.native/'config/projects/fixture.json';conf.parent.mkdir(parents=True);conf.write_text(json.dumps({'id':'fixture','columns':[{'id':x} for x in ['backlog','ready','in_progress','review','blocked','done']],'actors':[{'id':'Fixture'}],'protocol':{'sourceTruthHierarchy':[]}}))
        self.config['board']['path']=str(self.log);(self.data/'sources.json').write_text(json.dumps(self.config));self.app=Dreamer(self.data);self.app.refresh(['board'],'board-delivery-fixture-refresh')
        st=self.node.stat();c={'root':str(self.native),'node':str(self.node),'node_identity':[st.st_dev,st.st_ino],'files':{name:hashlib.sha256((self.native/name).read_bytes()).hexdigest() for name in FILES+['config/projects/fixture.json']},'projects':{'fixture':str(self.log)}}
        (self.data/'board-owner.json').write_text(json.dumps(c));self.saved=self.app.save_record(self.proposal(),'board-delivery-fixture-proposal');self.rid=delivery.prepare(self.app,{'record_id':self.saved['id'],'revision':1,'author':'Fixture'},'board-delivery-fixture-prepare')['run_id']
    def action(self,action,key):return delivery.advance(self.app,{'run_id':self.rid,'action':action},key)
    def native_events(self):return [json.loads(x) for x in self.log.read_text().splitlines()]
    def test_exact_apply_readback_projection_and_replay(self):
        before=self.log.read_bytes();self.assertEqual(self.action('check','board-check')['state'],'ready');self.assertEqual(before,self.log.read_bytes())
        result=self.action('apply','board-apply');self.assertTrue(result['ok'],result);self.assertEqual(result['state'],'needs_reconciliation');self.assertEqual(self.action('apply','board-apply'),result)
        check=self.action('check','board-readback');self.assertTrue(check['ok'],check);self.assertEqual(check['state'],'acknowledged');self.assertEqual(len(self.native_events()),3)
        self.assertEqual(self.native_events()[-1]['payload']['changes']['acceptance']['after'][-1],'Retain the exact revision.')
        self.app.refresh(['board'],'board-final-snapshot');task=next(e for e in self.app.evidence(source='board')['items'] if e['native_id']=='a');self.assertIn('Retain the exact revision.',json.loads(task['excerpt'])['acceptance'])
        self.assertEqual(self.app.store.verify_history()['ok'],True)
        run=self.app.run(self.rid);self.assertTrue(run['delivery_telemetry']['acknowledged']);self.assertEqual(run['delivery_telemetry']['owner'],'hapa-overwatch-kanban');self.assertEqual(run['prepared_event']['id'],self.rid)
        self.assertEqual(self.app.record(self.saved['id'])['board_delivery']['id'],self.rid)
        self.assertEqual(len([e for e in run['history'] if e['type']=='board_delivery.action_result']),3)
        self.assertFalse(any(e['type'].startswith('knowledge.') for e in run['history']))
    def test_intervening_native_event_never_overwritten(self):
        self.action('check','board-conflict-precheck');self.log.write_text(self.log.read_text()+json.dumps({'id':'external','type':'task_comment','task_id':'a','payload':{'body':'Another decision'}})+'\n');before=self.log.read_bytes()
        out=self.action('apply','board-conflict-apply');self.assertFalse(out['ok']);self.assertEqual(out['error']['code'],'board_changed');self.assertEqual(before,self.log.read_bytes())
    def test_two_lost_acknowledgements_reconcile_same_event(self):
        self.action('check','board-ambiguity-precheck');original=delivery.invoke
        def lost(m,apply):original(m,apply);raise SystemExit(73)
        with patch('dreamer.board_delivery.invoke',side_effect=lost):
            with self.assertRaises(SystemExit):self.action('apply','board-lost-write')
        self.app=Dreamer(self.data)
        with patch('dreamer.delivery.time.time',return_value=time.time()+31),patch('dreamer.board_delivery.invoke',side_effect=lost):
            with self.assertRaises(SystemExit):self.action('check','board-lost-readback')
        self.app=Dreamer(self.data)
        with patch('dreamer.delivery.time.time',return_value=time.time()+62):self.assertEqual(self.action('check','board-final-readback')['state'],'acknowledged')
        self.assertEqual(len(self.native_events()),3)
    def test_source_withdrawal_and_payload_drift_refuse_before_child(self):
        with self.app.store.connect() as db:row=db.execute('SELECT manifest FROM runs WHERE id=?',(self.rid,)).fetchone();m=json.loads(row[0])
        (Path(m['folder'])/'event.json').write_text('{}')
        with patch('dreamer.board_delivery.invoke') as invoke:
            with self.assertRaises(Refusal):self.action('check','board-drift-check')
            invoke.assert_not_called()
    def test_reprepare_and_owner_scope_cannot_reset_consumption(self):
        with self.assertRaises(Refusal):delivery.prepare(self.app,{'record_id':self.saved['id'],'revision':1,'author':'Fixture'},'board-reprepare')
        self.assertEqual(len(self.native_events()),2)

    def test_restriction_and_shared_owner_lease_block_dispatch_without_spend(self):
        with patch('dreamer.board_delivery.invoke',side_effect=SystemExit(73)):
            with self.assertRaises(SystemExit):self.action('check','board-inflight-check')
        with patch('dreamer.board_delivery.invoke') as invoke:
            with self.assertRaises(Refusal) as e:self.action('check','board-overlap-check')
            self.assertEqual(e.exception.code,'delivery_in_flight');invoke.assert_not_called()
        self.app.store.mutation('board-source-withdrawal',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        with patch('dreamer.board_delivery.invoke') as invoke:
            with self.assertRaises(Refusal):self.action('check','board-withdrawn-check')
            invoke.assert_not_called()
        summary=next(r for r in self.app.runs()['items'] if r['id']==self.rid)
        self.assertIn('visibility',summary);self.assertEqual(summary['delivery_telemetry']['apply_attempts'],0)
