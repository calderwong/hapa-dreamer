"""Backlog membership, resume and stop tests; synthetic native results, no workers."""
import json
import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import test_media_ingest as fixtures
from test_cycle_execution import source
from dreamer import cycle, media_ingest, cycle_owners, cycle_media_backlog as backlog
from dreamer.cycle_execution import Coordinator
from dreamer.store import Refusal, encoded, digest


class BacklogTests(unittest.TestCase):
    setUp = fixtures.IngestTests.setUp
    native = fixtures.IngestTests.native

    def setup_backlog(self, held=True):
        source(self.app)
        with sqlite3.connect(self.journal) as db:
            db.executescript('CREATE TABLE calls(id PRIMARY KEY); DELETE FROM items;')
            for n in range(11):
                db.execute('INSERT INTO items VALUES(?,?,?,?,?,?,?,?,?)', (f'pending-{n:02}', 'c1', '{}', 'pending', None, None, None, None, 3))
            if held: db.execute("INSERT INTO calls VALUES('pending-10-backup')")
        with sqlite3.connect(self.path) as db:
            if not db.execute("SELECT 1 FROM sqlite_master WHERE name='photos_backup_files'").fetchone():
                db.execute('CREATE TABLE photos_backup_files(uuid TEXT)')
        self.first = media_ingest.prepare(self.app, {'purpose':'Previous metadata scope','max_items':1}, 'backlog-prior-request')['run_id']
        self.complete(self.first, [])
        self.rid = cycle.prepare(self.app, {'purpose':'Whole journal continuation','sources':['fixture'], 'stages':[{'step':7,'action':'execute','request':{'run_id':self.first}}]}, 'backlog-parent-cycle')['run_id']
        self.c = Coordinator(self.app, SimpleNamespace(child=None), SimpleNamespace(child=None))
        self.before = self.journal.read_bytes()
        self.attached = self.c.media_backlog({'run_id':self.rid,'lane':'stills'}, 'backlog-attach-all')

    def complete(self, rid, uuids, registered=False):
        # Fixture represents an already verified owner result. Verification of
        # originals/catalog/search is covered by test_media_revisions.
        m = self.app.run(rid)['manifest']
        value = {'receipt':{'request_id':m['native_request'],'cycle':{'id':'fixture-revision','state':'complete'},
                  'counts':{'indexed':len(uuids)},'execution':{'state':'complete'},'launch':{'running':False,'registered':registered}},
                 'resources':[{'uuid':u,'satisfied':True} for u in uuids], 'pending':None,'error':None}
        def save(db):
            db.execute("UPDATE runs SET status='complete' WHERE id=?", (rid,))
            db.execute("UPDATE units SET status='complete',result=? WHERE run_id=?", (encoded(value),rid))
            return {'ok':True}
        self.app.store.mutation('fixture-complete-'+rid+'-'+str(registered),{},save)

    def proceed(self, key): return self.c.continue_run({'run_id':self.rid},key)

    def test_whole_membership_two_batches_and_preserved_failed_attempt(self):
        self.setup_backlog()
        b = self.attached['backlog']; self.assertEqual((b['target'],b['eligible'],b['held']), (11,10,1))
        one = self.proceed('backlog-first-batch'); child = one['child_id']
        ids = self.app.run(child)['manifest']['uuids']; self.assertEqual(len(ids),8)
        current=self.app.run(self.rid);unit=next(u for u in current['units'] if u['stage']=='7')
        plan=next(p for p in current['manifest']['stages'] if p['step']==7)
        plan={**plan,'execution':{**plan['execution'],'media_population':{'round_id':'prior-metadata-round'}}}
        with self.app.store.connect() as db:
            view=cycle_owners.stage_outcome(self.app,db,plan,unit)
        self.assertEqual(view['selected'],11);self.assertFalse(view['satisfied'])
        self.complete(child,ids)
        checkpoint = self.proceed('backlog-first-checkpoint'); self.assertEqual(checkpoint['operation'],'backlog_checkpoint')
        self.assertEqual(backlog.detail(self.app,self.rid)['backlog']['cursor'],8)
        two = self.proceed('backlog-second-batch'); second = two['child_id']; ids2 = self.app.run(second)['manifest']['uuids']
        self.assertEqual(len(ids2),2); self.assertFalse(set(ids)&set(ids2))
        self.complete(second,ids2); self.proceed('backlog-second-checkpoint')
        result=self.proceed('backlog-finish-eligible'); self.assertEqual(result['state'],'held')
        detail=backlog.detail(self.app,self.rid)
        self.assertEqual(detail['backlog']['cursor'],10); self.assertEqual(len(detail['batches']),2)
        self.assertEqual(detail['items'][-1]['state'],'held')
        self.assertEqual(self.journal.read_bytes(),self.before)
        self.assertNotEqual(next(u for u in self.app.run(self.rid)['units'] if u['stage']=='7')['status'],'accepted')
        self.assertEqual(self.proceed('backlog-held-no-repeat')['state'],'waiting_for_agent')

    def test_finished_acquisition_completes_without_dispatch_or_full_library_claim(self):
        self.setup_backlog(held=False)
        for n in range(2):
            child=self.proceed('complete-batch-'+str(n))['child_id']
            self.complete(child,self.app.run(child)['manifest']['uuids'])
            self.proceed('complete-checkpoint-'+str(n))
        with patch.object(media_ingest,'prepare') as prepare, patch.object(media_ingest,'advance') as advance:
            result=self.proceed('complete-frozen-acquisition')
            self.assertEqual(result['accepted_step'],7)
            prepare.assert_not_called();advance.assert_not_called()
        run=self.app.run(self.rid);unit=next(u for u in run['units'] if u['stage']=='7')
        self.assertEqual(unit['status'],'accepted')
        self.assertEqual(unit['result']['media_backlog']['state'],'complete')
        with self.app.store.connect() as db:
            plan=next(p for p in run['manifest']['stages'] if p['step']==7)
            outcome=cycle_owners.stage_outcome(self.app,db,plan,unit)
            self.assertTrue(outcome['satisfied']);self.assertEqual(outcome['accepted'],11)
            ref=unit['result']['media_backlog'];frozen=backlog.load(self.app,db,ref)
            saved=backlog.committed_batches(db,ref,frozen)
            with patch.object(backlog,'committed_batches',return_value=saved[1:]):
                self.assertFalse(backlog.acquisition_complete(db,ref,frozen))
        self.assertEqual(self.journal.read_bytes(),self.before)

    def test_reviewed_owner_change_only_between_completed_batches(self):
        self.owner['files'] = {'dreamer_ingest/revisions.py':'a'*64}
        self.setup_backlog()
        one = self.proceed('revision-first'); child = one['child_id']
        old = self.app.run(child)['manifest']['owner_config']
        current = {**old, 'files': {**old['files'], next(iter(old['files'])): 'f'*64}}
        payload = {'run_id':self.rid, 'action':'reconcile_owner', 'previous_digest':digest(old),
                   'current_digest':digest(current), 'reason':'Reviewed grouping repair; same owner and limits.'}
        with patch.object(media_ingest, 'configuration', return_value=current):
            with self.assertRaisesRegex(Refusal, 'Finish and checkpoint'):
                self.c.media_backlog(payload, 'revision-too-early')
        self.complete(child, self.app.run(child)['manifest']['uuids'])
        self.proceed('revision-checkpoint')
        frozen = self.app.run(self.rid)['manifest']
        with patch.object(media_ingest, 'configuration', return_value=current):
            revised = self.c.media_backlog(payload, 'revision-reviewed')
            self.assertEqual(revised['backlog']['cursor'], 8)
            self.assertEqual(revised['backlog']['owner_digest'], digest(current))
            next_ = self.proceed('revision-next')
            self.assertEqual(self.app.run(next_['child_id'])['manifest']['owner_config'], current)
        self.assertEqual(self.app.run(self.rid)['manifest'], frozen)
        self.assertEqual(self.app.run(child)['manifest']['owner_config'], old)
        self.assertEqual(self.journal.read_bytes(), self.before)

    def test_reuses_exact_held_result_without_native_retry(self):
        self.setup_backlog();uid='pending-10'
        child=media_ingest.prepare(self.app,{'purpose':'Already completed held identity','mode':'revisions','lane':'stills','uuids':[uid]},'resolved-existing')['run_id']
        payload={'run_id':self.rid,'action':'resolve_held','uuid':uid,'child_id':child,'reason':'Reuse exact completed edition; no retry.'}
        with self.assertRaisesRegex(Refusal,'Inspect the exact completed'):
            self.c.media_backlog(payload,'resolve-before-finish')
        self.complete(child,[uid])
        def fixture_receipt(db):
            r=json.loads(db.execute('SELECT result FROM units WHERE run_id=?',(child,)).fetchone()[0])
            r['receipt']['items']=[{'uuid':uid,'state':'indexed','result':{'edition':'existing-edition'}}]
            db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded(r),child))
            return {'ok':True}
        self.app.store.mutation('fixture-edition',{},fixture_receipt)
        calls=len(self.calls)
        result=self.c.media_backlog(payload,'resolve-existing')
        self.assertEqual(result['backlog']['held_remaining'],0)
        detail=backlog.detail(self.app,self.rid)
        self.assertEqual(detail['items'][-1]['state'],'indexed')
        self.assertEqual(detail['batches'][0]['start'],10)
        self.assertTrue(detail['batches'][0]['reused_held'])
        self.assertEqual(self.c.media_backlog(payload,'resolve-existing-again')['reused'],True)
        self.assertEqual(len(self.calls),calls)
        self.assertEqual(self.journal.read_bytes(),self.before)

    def test_lost_prepare_parent_commit_reuses_child_and_pause_stops(self):
        self.setup_backlog(); save=self.c.save_native
        def fail(rid,uid,changes,key,accepted=False):
            if key.endswith(':result'): raise RuntimeError('lost parent write')
            return save(rid,uid,changes,key,accepted)
        with patch.object(self.c,'save_native',side_effect=fail):
            with self.assertRaises(RuntimeError):self.proceed('backlog-lost-response')
        with self.app.store.connect() as db: count=db.execute('SELECT count(*) FROM runs').fetchone()[0]
        self.assertTrue(self.proceed('backlog-lost-response')['recovered'])
        recovered=self.proceed('backlog-recover-same-request')
        with self.app.store.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM runs').fetchone()[0],count)
        self.assertEqual(backlog.detail(self.app,self.rid)['backlog']['active_child'],recovered['child_id'])
        self.c.control({'run_id':self.rid,'action':'pause'},'backlog-pause-existing')
        with self.assertRaises(Refusal):self.proceed('backlog-paused-no-dispatch')

    def test_changed_native_item_holds_before_duplicate_acquisition(self):
        self.setup_backlog()
        with sqlite3.connect(self.journal) as db:db.execute("INSERT INTO calls VALUES('pending-00-backup')")
        with patch.object(media_ingest,'prepare') as prepare:
            result=self.proceed('backlog-native-changed')
            self.assertEqual(result['state'],'held');self.assertIn('pending-00',result['reason']);prepare.assert_not_called()

    def test_pending_or_registered_owner_cannot_be_replaced(self):
        self.setup_backlog()
        child=self.proceed('backlog-new-child')['child_id'];ids=self.app.run(child)['manifest']['uuids']
        self.complete(child,ids,True)
        with patch.object(media_ingest,'advance',return_value={'run_id':child,'state':'complete'}) as action:
            result=self.proceed('backlog-release-first')
            self.assertEqual(action.call_args.args[1]['action'],'release')
        self.assertEqual(backlog.detail(self.app,self.rid)['backlog']['cursor'],0)
        self.assertEqual(result['owner_action'],'release')


if __name__=='__main__': unittest.main()
