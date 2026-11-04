from datetime import datetime,timedelta,timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal


class ReviewTests(unittest.TestCase):
    def setUp(self):
        if os.environ.get('HAPA_DREAMER_ROLE')=='review-interruption-fixture':raise RuntimeError('Fixture child cannot orchestrate tests')
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-review-');self.root=Path(self.tmp.name);self.data=self.root/'data';Store(self.data).initialize()
        cfg={}
        for i in range(3):
            p=self.root/f'source-{i}.md';p.write_text(f'Owner intention {i}: preserve evidence.')
            cfg[f'source-{i}']={'kind':'document','path':str(p),'title':f'Owner {i}'}
        (self.data/'sources.json').write_text(json.dumps(cfg));self.app=Dreamer(self.data);self.app.refresh(list(cfg),'review-fixture-refresh')
        self.payload={'purpose':'Review fixture source coverage','sources':list(cfg),'deadline':(datetime.now(timezone.utc)+timedelta(minutes=15)).isoformat()}
        self.prepared=self.app.prepare_review(self.payload,'review-fixture-prepare');self.rid=self.prepared['run_id']
    def tearDown(self):self.tmp.cleanup()
    def test_two_process_interruptions_reuse_accepted_units_and_receipts(self):
        worker=Path(__file__).with_name('review_interrupt_worker.py')
        for i in range(2):
            key=f'interrupted-review-step-{i}'
            child=None
            try:
                child=subprocess.Popen([sys.executable,'-B',str(worker),str(self.data),self.rid,key],cwd=Path(__file__).resolve().parents[1],env={'PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1','HAPA_DREAMER_ROLE':'review-interruption-fixture'},stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                self.assertEqual(child.wait(timeout=5),73)
            finally:
                if child and child.poll() is None:
                    child.terminate()
                    try:child.wait(timeout=2)
                    except subprocess.TimeoutExpired:child.kill();child.wait(timeout=2)
            app=Dreamer(self.data);run=app.run(self.rid)
            self.assertEqual(sum(u['status']=='accepted' for u in run['units']),i+1)
            before=app.store.verify_history();receipt=app.advance_review({'run_id':self.rid},key)
            self.assertEqual(receipt['accepted_unit'],f'{i:03d}')
            self.assertEqual(before,app.store.verify_history())
        result=Dreamer(self.data).advance_review({'run_id':self.rid},'final-review-step')
        self.assertEqual(result['state'],'completed')
        self.assertTrue(all(u['result']['attempts']==1 for u in self.app.run(self.rid)['units']))
    def test_pause_resume_cancel_and_deadline_do_not_erase_outputs(self):
        self.app.advance_review({'run_id':self.rid},'first-before-pause')
        self.app.control_review({'run_id':self.rid,'action':'pause'},'pause-review-001')
        with self.assertRaises(Refusal):self.app.advance_review({'run_id':self.rid},'paused-advance')
        self.app.control_review({'run_id':self.rid,'action':'resume'},'resume-review-001')
        self.app.control_review({'run_id':self.rid,'action':'cancel'},'cancel-review-001')
        with self.assertRaises(Refusal):self.app.control_review({'run_id':self.rid,'action':'resume'},'cancelled-resume')
        self.assertEqual(sum(u['status']=='accepted' for u in self.app.run(self.rid)['units']),1)
        another=self.app.prepare_review(self.payload,'expiring-review')
        with patch('dreamer.review.time.time',return_value=time.time()+90000):
            result=self.app.advance_review({'run_id':another['run_id']},'expired-advance')
        self.assertEqual(result['state'],'deadline_expired');self.assertFalse(result['admitted'])
    def test_short_lease_refuses_and_source_changes_do_not_move_frozen_target(self):
        before=self.app.store.verify_history()
        with self.assertRaises(Refusal) as error:self.app.advance_review({'run_id':self.rid,'lease_seconds':.1},'insufficient-lease')
        self.assertEqual(error.exception.code,'lease_insufficient');self.assertEqual(before,self.app.store.verify_history())
        frozen=self.app.run(self.rid)['manifest']['sources'][0]['watermark']
        (self.root/'source-0.md').write_text('New evidence belongs to a later delta.')
        self.app.refresh(['source-0'],'changed-source-refresh')
        self.app.advance_review({'run_id':self.rid},'frozen-target-step')
        self.assertEqual(self.app.run(self.rid)['units'][0]['result']['watermark'],frozen)
    def test_failure_before_commit_leaves_unit_pending(self):
        before=self.app.store.verify_history()
        with patch('dreamer.review.observation',side_effect=RuntimeError('fixture interruption before commit')):
            with self.assertRaises(RuntimeError):self.app.advance_review({'run_id':self.rid},'precommit-fault')
        self.assertEqual(before,self.app.store.verify_history());self.assertEqual(self.app.run(self.rid)['units'][0]['status'],'pending')
    def test_restriction_holds_run_and_hides_prior_output(self):
        self.app.advance_review({'run_id':self.rid},'before-restriction')
        self.app.store.mutation('fixture-review-restrict',{},lambda db:(db.execute('UPDATE evidence SET restricted=1') and {'ok':True}))
        result=self.app.advance_review({'run_id':self.rid},'restricted-advance')
        self.assertEqual(result['state'],'needs_review')
        run=self.app.run(self.rid);self.assertIn('withheld',run['units'][0]['result'])
        with self.assertRaises(Refusal):self.app.control_review({'run_id':self.rid,'action':'pause'},'cannot-hide-hold')


if __name__=='__main__':unittest.main()
