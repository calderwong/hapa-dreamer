"""Search → saved native run → dated receipts, with no execution side effects."""
import json,unittest
from unittest.mock import patch
import test_capture_plan,test_media_delivery
from dreamer import capture_plan,discovery as d,media_delivery
from dreamer.store import Refusal,encoded


class CaptureRunSearchTests(unittest.TestCase):
    def setUp(self):
        self.f=test_capture_plan.CapturePlanTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
        self.app=self.f.app
        with patch.object(capture_plan,'invoke',return_value=self.f.result):
            self.preview=capture_plan.preview(self.app,{},'discovery-capture-preview')
        manifest={'kind':'capture_execution','source':'turns-ledger','owner':self.f.cfg,
                  'preview_id':self.preview['run_id'],'native_run':'bulk:fixture','source_refs':[]}
        with self.app.store.connect(write=True) as db:
            db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',('capture:fixture','observed','Capture local Codex conversations',encoded(manifest),'2026-01-01','2026-01-02',None))
            db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',('capture:fixture','capture','native_capture','observed',encoded({'receipt':{'latest':{'status':'complete_with_gaps'}},'committed_bytes':240}),'2026-01-02'))

    def test_search_frozen_selection_and_original_preview_are_passive(self):
        before=self.app.store.verify_history();native=self.f.database.read_bytes()
        with patch.object(capture_plan,'invoke') as invoke,patch('dreamer.capture_execution.native_read',return_value={'unavailable':'Owner offline'}):
            page=d.search(self.app,{'type':'run','q':'Capture'})
            self.assertEqual({r['id'] for r in page['items']},{self.preview['run_id'],'capture:fixture'})
            run=self.app.run('capture:fixture');self.assertEqual(run['units'][0]['result']['committed_bytes'],240)
            self.assertEqual(run['native_progress']['unavailable'],'Owner offline')
            self.assertEqual(self.app.run(run['manifest']['preview_id'])['id'],self.preview['run_id'])
            invoke.assert_not_called()
        self.assertEqual(self.app.store.verify_history(),before);self.assertEqual(self.f.database.read_bytes(),native)
        frozen=d.save(self.app,{'mode':'cohort','title':'Saved capture history','author':'Fixture','criteria':page['criteria'],'watermark':page['watermark'],'members':[d.target(r) for r in page['items']]},'capture-discovery-cohort')
        self.assertEqual(len(d.detail(self.app,frozen['id'])['items']),2)
        # Removing access invalidates continuation and every frozen member.
        self.app.sources.config.pop('turns-ledger')
        with self.assertRaises(Refusal):d.search(self.app,{'type':'run','q':'Capture'},after=1,watermark=page['watermark'])
        hidden=d.detail(self.app,frozen['id']);self.assertTrue(all(r.get('visibility') for r in hidden['items']))
        with self.assertRaises(Refusal):self.app.run('capture:fixture')

    def test_dated_preview_survives_code_change_and_missing_database_but_not_reroute(self):
        (self.f.native/'turn_ledger/__init__.py').write_text('# later owner code')
        self.f.database.rename(self.f.native/'offline.sqlite')
        self.assertEqual(len(d.search(self.app,{'type':'run'})['items']),2)
        self.assertEqual(self.app.run(self.preview['run_id'])['manifest']['inventory']['files'],3)
        self.app.sources.config['turns-ledger']['path']=str(self.f.native/'replacement.sqlite')
        hidden=d.search(self.app,{'type':'run'})
        self.assertFalse(hidden['items']);self.assertEqual({r['code'] for r in hidden['coverage']['excluded']},{'capture_owner_changed'})

    def test_failed_preview_without_owner_identity_remains_discoverable(self):
        with patch.object(capture_plan,'configuration',side_effect=Refusal('capture_owner_unconfigured','Not configured')):
            failed=capture_plan.preview(self.app,{},'failed-discovery-preview')
        page=d.search(self.app,{'type':'run','state':'preview_failed'})
        self.assertEqual([r['id'] for r in page['items']],[failed['run_id']])
        self.assertEqual(self.app.run(failed['run_id'])['manifest']['error']['code'],'capture_owner_unconfigured')


class MediaRunSearchTests(unittest.TestCase):
    def test_saved_outcome_opens_exact_evidence_and_reroute_invalidates_selection(self):
        f=test_media_delivery.DeliveryTests();f.setUp();self.addCleanup(f.doCleanups);app=f.app
        rid=f.prepare();media_delivery.advance(app,{'run_id':rid},'search-media-outcome')
        before=app.store.verify_history();native=f.path.read_bytes();journal=f.journal.read_bytes()
        page=d.search(app,{'type':'run','kind':'media_delivery'})
        self.assertEqual([r['id'] for r in page['items']],[rid])
        run=app.run(rid);observation=run['units'][0]['result']['resources'][0]['observation']['id']
        from dreamer.media import read
        self.assertEqual(read(app.sources,observation)['body']['observation']['id'],observation)
        self.assertEqual(app.store.verify_history(),before);self.assertEqual(f.path.read_bytes(),native);self.assertEqual(f.journal.read_bytes(),journal)
        frozen=d.save(app,{'mode':'cohort','title':'Media outcome','author':'Fixture','criteria':page['criteria'],'watermark':page['watermark'],'members':[d.target(page['items'][0])]},'media-discovery-cohort')
        app.sources.config['photos-catalog']['path']='different.sqlite'
        self.assertFalse(d.search(app,{'type':'run'})['items'])
        self.assertEqual(d.detail(app,frozen['id'])['items'][0]['visibility']['code'],'media_route_changed')
