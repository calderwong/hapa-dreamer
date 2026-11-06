import json,tempfile,time,unittest
from pathlib import Path
from datetime import datetime,timezone,timedelta
from unittest.mock import patch
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal
from dreamer.watches import schedules
class WatchTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix='dreamer-watch-');self.root=Path(self.tmp.name);self.data=self.root/'data';Store(self.data).initialize()
  self.source=self.root/'source.md';self.source.write_text('Hapa original intention')
  (self.data/'sources.json').write_text(json.dumps({'fixture':{'kind':'document','path':str(self.source),'title':'Hapa fixture'}}))
  self.app=Dreamer(self.data);self.app.refresh(['fixture'],'watch-fixture-refresh')
  self.p={'sources':['fixture'],'purpose':'Observe Hapa intention changes','query':'Hapa','max_checks':4,'interval_seconds':60,'freshness_seconds':3600,'deadline':(datetime.now(timezone.utc)+timedelta(hours=2)).isoformat()}
  self.rid=self.app.prepare_watch(self.p,'prepare-watch-test')['run_id'];self.clock=time.time()
 def tearDown(self):self.tmp.cleanup()
 def control(self,action):return self.app.control_watch({'run_id':self.rid,'action':action},'control-watch-'+action)
 def check(self,n):
  with patch('dreamer.watches.time.time',return_value=self.clock+n*61):return self.app.check_watch({'run_id':self.rid},'check-watch-'+str(n))
 def test_quiet_timestamps_changes_and_budget(self):
  self.control('enable');self.assertFalse(self.check(0)['notify'])
  self.app.refresh(['fixture'],'watch-refresh-unchanged');self.assertFalse(self.check(1)['notify'])
  self.source.write_text('Hapa changed intention');self.app.refresh(['fixture'],'watch-refresh-changed')
  changed=self.check(2);self.assertTrue(changed['notify']);self.assertTrue(changed['changed']);self.assertEqual(self.check(2),changed)
  complete=self.check(3);self.assertEqual(complete['state'],'completed');self.assertFalse(complete['changed']);self.assertTrue(complete['notify'])
  with self.assertRaises(Refusal):self.control('resume')
  self.assertEqual(self.app.run(self.rid)['watch']['checks'],4)
 def test_pause_reopen_cancel_and_not_due(self):
  with self.assertRaises(Refusal):self.check(0)
  self.control('enable');self.check(0)
  with patch('dreamer.watches.time.time',return_value=self.clock+10):
   r=self.app.check_watch({'run_id':self.rid},'check-too-soon');self.assertEqual(r['state'],'not_due');self.assertFalse(r['consumed'])
  self.control('pause');self.app=Dreamer(self.data)
  with self.assertRaises(Refusal):self.check(1)
  self.assertEqual(self.app.run(self.rid)['watch']['checks'],1)
  self.control('resume');self.check(1);self.control('cancel');self.app=Dreamer(self.data)
  with self.assertRaises(Refusal):self.check(2)
  self.assertEqual(self.app.run(self.rid)['watch']['effective_state'],'cancelled')
 def test_stale_source_and_expiry(self):
  self.control('enable')
  with patch('dreamer.watches.time.time',return_value=self.clock+4000):
   r=self.app.check_watch({'run_id':self.rid},'check-stale-source');self.assertTrue(r['notify']);self.assertEqual(r['reason'],'source_attention')
  with patch('dreamer.watches.time.time',return_value=self.clock+4061):self.assertFalse(self.app.check_watch({'run_id':self.rid},'check-stale-again')['notify'])
  with patch('dreamer.watches.time.time',return_value=self.clock+8000):
   r=self.app.check_watch({'run_id':self.rid},'check-expired-watch');self.assertEqual(r['state'],'deadline_expired');self.assertFalse(r['consumed'])
  self.assertEqual(self.app.run(self.rid)['watch']['checks'],2)
 def test_two_interrupted_transactions_and_replay(self):
  self.control('enable');base=self.app.store.verify_history()
  for i in range(2):
   original=self.app.store.event
   def interrupt(*a,**kw):original(*a,**kw);raise RuntimeError('Interrupted before commit')
   with patch.object(self.app.store,'event',side_effect=interrupt):
    with self.assertRaises(RuntimeError):self.check(i)
   self.app=Dreamer(self.data);self.assertEqual(self.app.store.verify_history(),base)
   result=self.check(i);self.assertEqual(self.check(i),result);base=self.app.store.verify_history()
  self.assertEqual(self.app.run(self.rid)['watch']['checks'],2)
 def test_route_and_restriction_changes(self):
  self.control('enable')
  with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1')
  r=self.check(0);self.assertTrue(r['notify']);self.assertEqual(r['observation']['sources'][0]['restricted_count'],1);self.assertNotIn('original intention',json.dumps(r))
  self.app.sources.config['fixture']['path']=str(self.root/'elsewhere.md');self.assertEqual(self.check(1)['observation']['sources'][0]['state'],'route_changed')
 def test_schedule_inventory_bounded_no_prompts(self):
  root=self.root/'automations';p=root/'a';p.mkdir(parents=True)
  (p/'automation.toml').write_text('name="Hapa Narrative"\nstatus="PAUSED"\nprompt="secret Hapa prompt"\n')
  got=schedules(root);self.assertTrue(got['complete']);self.assertTrue(got['items'][0]['hapa_related']);self.assertNotIn('secret',json.dumps(got))
  (p/'automation.toml').write_text('X'*16385);self.assertFalse(schedules(root)['complete'])
