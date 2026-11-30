"""Late results update the same active dream without replaying native work."""
import contextlib
import io
import json
from unittest.mock import patch, Mock
from types import SimpleNamespace
import unittest
import test_cycle as fixture
from dreamer import cycle, agent_work
from dreamer.__main__ import main
from dreamer.store import Refusal

class AuthorUpdateTests(unittest.TestCase):
    setUp=fixture.CycleTests.setUp
    prepare=fixture.CycleTests.prepare

    def unit(self,rid,step):
        return next(u for u in self.app.run(rid)['units'] if int(u['stage'])==step)

    def active(self):
        rid=self.prepare([{'step':7,'action':'author'}, {'step':9,'action':'author'},
                          {'step':11,'action':'dashboard'}, {'step':6,'action':'context'}])
        first=cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'early-narrative')
        cycle.advance(self.app,{'run_id':rid,'step':11},'early-dashboard')
        cycle.advance(self.app,{'run_id':rid,'step':6},'early-context')
        return rid,first

    def test_update_preserves_history_and_claims_then_links_new_edition(self):
        rid,first=self.active();before=self.unit(rid,9)
        held_claim=agent_work.claim(self.app,{'run_id':rid,'step':7,'worker':'Notes worker'},'notes-owned')
        p={'run_id':rid,'action':'update_author_stage','step':9,'reason':'New Notes and media results arrived.'}
        result=cycle.control(self.app,p,'late-update')
        self.assertFalse(result['native_dispatch'])
        self.assertEqual(self.unit(rid,9)['status'],'pending')
        self.assertEqual(self.unit(rid,9)['result']['outputs'],before['result']['outputs'])
        self.assertEqual(self.unit(rid,9)['result']['attempts'],before['result']['attempts'])
        self.assertEqual(self.unit(rid,7)['result']['agent_work']['id'],held_claim['claim_id'])
        self.assertEqual(self.unit(rid,7)['result']['agent_work']['state'],'claimed')
        self.assertEqual(self.unit(rid,11)['status'],'pending')
        self.assertEqual(self.unit(rid,6)['status'],'pending')
        history=self.app.store.verify_history()
        self.assertEqual(cycle.control(self.app,p,'late-update'),result)
        with self.assertRaises(Refusal):cycle.control(self.app,p,'duplicate-new-key')
        self.assertEqual(self.app.store.verify_history(),history)
        saved=self.app.save_record({**self.narrative,'id':first['outputs'][0]['id'],
             'expected_revision':1,'title':'Updated narrative from new results'},'updated-narrative')
        cycle.advance(self.app,{'run_id':rid,'step':9,'outputs':[saved]},'link-updated-narrative')
        self.assertEqual([o['revision'] for o in self.unit(rid,9)['result']['outputs']],[1,2])
        self.assertEqual(self.unit(rid,9)['result']['attempts'],before['result']['attempts']+1)
        self.assertEqual(self.app.record(first['outputs'][0]['id'],1)['title'],'Continuity')

    def test_pause_terminal_non_author_and_source_restriction_remain_binding(self):
        rid,_=self.active();p={'run_id':rid,'action':'update_author_stage','step':9,'reason':'Late results.'}
        with self.assertRaises(Refusal):cycle.control(self.app,{**p,'step':11},'not-author')
        cycle.control(self.app,{'run_id':rid,'action':'pause'},'pause-author-update')
        with self.assertRaises(Refusal):cycle.control(self.app,p,'no-update-paused')
        cycle.control(self.app,{'run_id':rid,'action':'resume'},'resume-author-update')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):cycle.control(self.app,p,'no-update-withdrawn')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=0 WHERE id=?',(self.ev,))
        cycle.control(self.app,{'run_id':rid,'action':'cancel'},'cancel-author-update')
        with self.assertRaises(Refusal):cycle.control(self.app,p,'no-update-terminal')

    def test_cli_uses_same_control_and_dependency_rule(self):
        rid=self.prepare([{'step':9,'action':'author'}, {'step':10,'action':'author','depends_on':[9]},
                          {'step':6,'action':'context'}])
        cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'initial-author-edition')
        p={'run_id':rid,'action':'update_author_stage','step':9,'reason':'Include later source work.'}
        file=self.root/'control.json';file.write_text(json.dumps(p));out=io.StringIO()
        (self.data/'api-token').write_text('fixture-only-token')
        connection=Mock()
        def request(method,path,body,headers):
            self.assertEqual((method,path),('POST','/v1/dreamer/cycles/control'))
            self.assertEqual(json.loads(body),p)
            result=cycle.control(self.app,json.loads(body),headers['Idempotency-Key'])
            connection.getresponse.return_value=SimpleNamespace(status=200,read=lambda n:json.dumps(result).encode())
        connection.request.side_effect=request
        with patch('http.client.HTTPConnection',return_value=connection),patch('sys.argv',['dreamer','--data',str(self.data),'cycle-control',str(file),'--request-key','cli-update']),contextlib.redirect_stdout(out):
            self.assertEqual(main(),0)
        connection.close.assert_called_once()
        self.assertTrue(json.loads(out.getvalue())['accepted_outputs_retained'])
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':10,'outputs':[self.cardset]},'dependent-waits')
        self.assertTrue(self.app.run(rid)['cycle_telemetry']['author_updates_supported'])

if __name__=='__main__':unittest.main()
