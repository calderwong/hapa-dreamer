"""Saved native census/controls qualification without Photos or media access."""
import contextlib
import io
import json
import sqlite3
import time
import unittest
from unittest.mock import patch
import test_media_delivery as fixtures
import test_media
from dreamer.media_coverage import coverage,open_work
from dreamer.__main__ import main


class CoverageTests(unittest.TestCase):
    tearDown = test_media.MediaTests.tearDown
    def setUp(self):
        fixtures.DeliveryTests.setUp(self)
        self.census = {'visible_photos': 4, 'admitted_photos': 4, 'unadmitted_photos': 0,
                       'visible_videos': 4, 'admitted_videos': 2, 'unadmitted_videos': 2,
                       'frozen_at': 10, 'icloud_server_complete': None}
        with sqlite3.connect(self.journal) as db:
            db.execute('ALTER TABLE cycles ADD COLUMN inventory TEXT')
            db.execute('UPDATE cycles SET inventory=?', (json.dumps(self.census),))
            db.execute('CREATE TABLE calls(id TEXT PRIMARY KEY,cycle TEXT,state TEXT,result TEXT)')
        self.write('status.json', {'cycle': {'id': 'c1'}, 'observed_at': 30, 'index_recovery': 'Old cutoff only'})
        self.write('control.json', {'pause': True, 'index_paused': False, 'updated': 20})
        self.write('access.json', {'authorization_status': 3, 'full_access': True, 'job_permission_verified': False, 'observed_at': 5})
        self.write('evidence-recovery.json', {'state': 'complete', 'verified_at': 12, 'scope': 'old cutoff'})
    def write(self, name, data):
        p = self.journal.parent / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data))
    def extend(self):
        self.write('whole-scope/frozen-identifiers.json', {'uuids': ['u1','u2','u3','u4'], 'at': 40})
        for n in range(2):
            summary = {'visible_videos': 4, 'admitted_videos': 1, 'unadmitted_videos': 1 if n == 0 else 0,
                       'frozen_at': 40 + n, 'total_admitted': 3 + n}
            self.write(f'whole-scope/{n}/accepted.json', summary)
            with sqlite3.connect(self.journal) as db:
                db.execute('INSERT INTO calls VALUES(?,?,?,?)', ('whole-visible-20261029-' + str(n), 'c1', 'accepted', json.dumps({k:v for k,v in summary.items() if k != 'total_admitted'})))
        self.write('whole-scope/latest.json', summary)
        self.write('whole-scope/complete.json', summary)
    def test_initial_and_extended_census_keep_distinct_denominators_and_holds(self):
        self.extend()
        before = {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        out = coverage(self.app)
        a, b = out['lanes']
        self.assertEqual(a['state'], 'held')
        self.assertEqual(b['initial_census']['admitted_videos'], 2)
        self.assertEqual(b['extended_census']['membership_count'], 4)
        self.assertEqual(b['extended_census']['journal_members_matched'], 4)
        self.assertEqual(b['extended_census']['membership_frozen_at'], 40)
        self.assertEqual(b['extended_census']['last_page_at'], 41)
        self.assertEqual(b['current_cycle_counts']['pending'], 1)
        self.assertIn('deadline_expired', [x['code'] for x in b['holds']])
        self.assertIn('pause', [x['code'] for x in b['holds']])
        self.assertFalse(a['receipts']['permission']['data']['job_permission_verified'])
        self.assertTrue(any(x['resource']=='Live Photo motion' and x['count'] is None for x in a['excluded_resources']))
        self.assertEqual(b['receipts']['recovery']['data']['scope'], 'old cutoff')
        self.assertFalse(out['dispatch'])
        self.assertEqual(out['revision'], coverage(self.app)['revision'])
        self.assertEqual(before, {str(p): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
    def test_wrong_cycle_or_changed_receipt_does_not_certify_extension(self):
        self.extend()
        with sqlite3.connect(self.journal) as db: db.execute("UPDATE calls SET cycle='another'")
        out = coverage(self.app)['lanes'][1]
        self.assertEqual(out['extended_census']['state'], 'needs_reconciliation')
        self.assertEqual(out['initial_census']['visible_videos'], 4)
        self.assertEqual(out['current_cycle_items'], 4)
    def test_retained_census_survives_a_later_finite_acquisition(self):
        self.extend()
        newer = {**self.census, 'visible_videos': 5, 'admitted_videos': 1, 'unadmitted_videos': 0}
        with sqlite3.connect(self.journal) as db:
            db.execute("INSERT INTO cycles VALUES('c2','complete',99,100,'cfg2',NULL,99,?)", (json.dumps(newer),))
            db.execute("INSERT INTO items VALUES('u5','c2','{}','indexed',NULL,NULL,NULL,NULL,99)")
        before = self.journal.read_bytes()
        lane = coverage(self.app)['lanes'][1]
        self.assertEqual(lane['cycle']['id'], 'c2')
        self.assertEqual(lane['current_cycle_items'], 1)
        whole = lane['extended_census']
        self.assertEqual(whole['state'], 'complete')
        self.assertEqual(whole['native_cycle']['id'], 'c1')
        self.assertFalse(whole['is_latest_cycle'])
        self.assertEqual(whole['initial_admitted'], 2)
        self.assertEqual(whole['journal_members_matched'], 4)
        self.assertEqual(self.journal.read_bytes(), before)
    def test_mixed_census_owners_still_require_reconciliation(self):
        self.extend()
        with sqlite3.connect(self.journal) as db:
            db.execute("INSERT INTO cycles VALUES('c2','complete',99,100,'cfg2',NULL,99,?)", (json.dumps(self.census),))
            db.execute("UPDATE calls SET cycle='c2' WHERE id='whole-visible-20261029-1'")
        self.assertEqual(coverage(self.app)['lanes'][1]['extended_census']['state'], 'needs_reconciliation')
    def test_explicit_continuation_keeps_old_cycle_history_and_current_controls(self):
        with sqlite3.connect(self.journal) as db:
            row=db.execute("SELECT config_sha,deadline FROM cycles WHERE id='c1'").fetchone()
        self.write('control.json', {'pause':False,'index_paused':False})
        status={'cycle':{'id':'some-later-cycle'},'owning_cycle':'c1','state':'running','error':None,
                'coordinator':{'heartbeat':time.time()},'semantic_progress':{'assets':4,'planned_us':100,'processed_us':20},
                'task_continuation':{'schema':'hapa.video-task-continuation.v1','cycle':'c1',
                    'original':{'config_sha':row[0],'deadline':row[1]},'task_expires':False,
                    'frozen_membership':{'count':4},'isolated_holds':{}}}
        self.write('status.json',status)
        lane=coverage(self.app)['lanes'][1]
        self.assertEqual(lane['state'],'running')
        self.assertTrue(lane['cycle']['deadline_expired'])
        self.assertFalse(lane['continuation']['task_expires'])
        self.assertEqual(lane['progress']['semantic_progress']['processed_us'],20)
        self.write('control.json',{'pause':True})
        self.assertIn('pause',[x['code'] for x in coverage(self.app)['lanes'][1]['holds']])
        self.write('control.json',{'pause':False})
        status['coordinator']['heartbeat']=1;self.write('status.json',status)
        self.assertIn('continuation_observation_not_current',[x['code'] for x in coverage(self.app)['lanes'][1]['holds']])
    def test_missing_and_duplicate_membership_are_explicit(self):
        self.extend()
        self.write('whole-scope/frozen-identifiers.json', {'uuids': ['u1','u1','u3','u4'], 'at':40})
        self.assertEqual(coverage(self.app)['lanes'][1]['extended_census']['state'], 'needs_reconciliation')
        self.write('whole-scope/frozen-identifiers.json', {'uuids': ['u1','u2','u3','missing'], 'at':40})
        self.assertEqual(coverage(self.app)['lanes'][1]['extended_census']['state'], 'needs_reconciliation')
    def test_unavailable_controls_and_stale_status_keep_other_facts(self):
        (self.journal.parent/'control.json').unlink()
        self.write('status.json', {'cycle': {'id':'older'}, 'counts': {'indexed': 99999}})
        result = coverage(self.app)['lanes'][0]
        self.assertIn('controls_unknown', [x['code'] for x in result['holds']])
        self.assertEqual(result['receipts']['status']['state'], 'needs_reconciliation')
        self.assertNotIn('data', result['receipts']['status'])
        self.assertEqual(result['current_cycle_items'], 4)
    def test_oversize_redirected_receipts_and_schema_drift_are_visible(self):
        (self.journal.parent/'control.json').write_text(' ' * 65537)
        self.assertEqual(coverage(self.app)['lanes'][0]['receipts']['controls']['code'], 'source_limit')
        (self.journal.parent/'access.json').unlink()
        (self.journal.parent/'access.json').symlink_to(self.journal.parent/'status.json')
        self.assertEqual(coverage(self.app)['lanes'][0]['receipts']['permission']['code'], 'media_scope_redirected')
        with sqlite3.connect(self.journal) as db: db.execute("UPDATE cycles SET inventory='[]'")
        self.assertEqual(coverage(self.app)['lanes'][0]['state'], 'unavailable')
    def test_cli_reuses_same_read_only_projection(self):
        output=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'media-coverage']),contextlib.redirect_stdout(output):
            self.assertEqual(main(),0)
        self.assertEqual(json.loads(output.getvalue())['revision'],coverage(self.app)['revision'])

    def test_open_work_retains_items_across_expired_windows_and_pages(self):
        with sqlite3.connect(self.journal) as db:
            db.execute("INSERT INTO cycles VALUES('c2','complete',99,100,'cfg2',NULL,99,?)",(json.dumps(self.census),))
            db.execute("INSERT INTO items VALUES('u5','c2','{}','indexed',NULL,NULL,NULL,NULL,99)")
        before=self.journal.read_bytes()
        lane=coverage(self.app)['lanes'][0]
        self.assertEqual(lane['current_cycle_counts'],{'indexed':1})
        self.assertEqual(lane['all_work_counts']['pending'],1)
        self.assertEqual(lane['work_state'],'open')
        self.assertFalse(lane['task_expires'])
        first=open_work(self.app,limit=2)
        self.assertEqual([i['title'] for i in first['items']],['1.jpg','2.jpg'])
        tail=open_work(self.app,after=first['next_cursor'],limit=2)
        self.assertEqual([i['uuid'] for i in tail['items']],['u3','u4'])
        self.assertIsNone(tail['next_cursor'])
        self.assertEqual(self.journal.read_bytes(),before)

    def test_revision_check_does_not_replace_acquisition_census_or_selection(self):
        from dreamer.media_delivery import inventory,controls
        from dreamer.sources import readonly
        with sqlite3.connect(self.journal) as db:
            db.execute('ALTER TABLE cycles ADD COLUMN slot TEXT')
            db.execute("INSERT INTO cycles(id,state,created,deadline,config_sha,updated,slot) VALUES('revision-cycle','complete',9999,99999,'pin',9999,'dreamer-revision:request')")
        result=coverage(self.app)['lanes'][0]
        self.assertEqual(result['cycle']['id'],'c1')
        self.assertEqual(result['current_cycle_items'],4)
        self.assertEqual(inventory(self.app)['cycle']['id'],'c1')
        with readonly(self.journal) as db:
            self.assertEqual(controls(db,'revision-cycle')['id'],'revision-cycle')

if __name__=='__main__': unittest.main()
