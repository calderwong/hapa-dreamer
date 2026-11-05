import json,sqlite3,unittest
from unittest.mock import patch
import test_media,test_discovery
from dreamer import media,media_dates as dates,native_discovery as native,discovery
from dreamer.store import Refusal

class CaptureDatesTests(unittest.TestCase):
    def setUp(self):
        self.f=test_media.MediaTests();self.f.setUp();self.addCleanup(self.f.doCleanups);self.app=self.f.app
    def photos(self,uuid,body):
        with sqlite3.connect(self.f.path) as db:db.execute('UPDATE photos_backup_assets SET metadata=? WHERE uuid=?',(json.dumps(body),uuid))
    def meta(self,payload):
        with sqlite3.connect(self.f.path) as db:
            db.execute("INSERT INTO observations SELECT 'meta1',analysis,asset,revision,'image_metadata',stream,start_us,end_us,bbox,?,artifact,producer,uncertainty,created FROM observations WHERE id='o1'",(json.dumps({'timestamps':payload}),))
    def capture(self,asset='a1',revision='same-content'):
        return dates.capture_dates(self.app.sources,[(asset,revision)])[(asset,revision)]
    def test_precise_zoned_dates_conflicts_and_unknowns(self):
        a=dates.assertion('2020:01:02 12:00:00.123','Exif','-08:00')
        self.assertEqual(dates.iso(a['start_us']),'2020-01-02T20:00:00.123000+00:00')
        self.assertEqual(a['end_us']-a['start_us'],1000)
        for value in ['2020-01-02','2020-01-02T12:00:00',123,True,'bad','2020-01-01T01:00:00.1234567Z']:
            self.assertEqual(dates.assertion(value,'fixture')['state'],'unresolved')
        self.photos('u1',{'date':'2020-01-01T00:00:00Z','creation_date':'2021-01-01T00:00:00Z'})
        self.assertEqual(self.capture()['state'],'conflicting_capture_assertions')
    def test_hash_binding_identity_and_occurrence_multiplicity(self):
        self.photos('u1',{'date':'2020-01-01T00:00:00Z','uuid':'u1'})
        self.assertEqual(self.capture()['capture_time'],'2020-01-01T00:00:00+00:00')
        self.assertIsNone(self.capture(revision='another-revision')['capture_time'])
        self.photos('u1',{'date':'2020-01-01T00:00:00Z','uuid':'different'})
        self.assertEqual(self.capture()['state'],'identity_conflict')
        self.assertEqual(self.capture('a3')['state'],'multiple_occurrences')
        self.assertEqual(self.capture('a3')['occurrences'],['u3','u4'])
        with sqlite3.connect(self.f.path) as db:db.execute("UPDATE photos_backup_files SET expected_sha='different' WHERE asset='a1'")
        self.assertIsNone(self.capture()['capture_time'])
    def test_rejected_current_metadata_is_not_revived_by_photos_fallback(self):
        self.photos('u1',{'date':'2020-01-01T00:00:00Z'})
        self.meta({'embedded_metadata':{'{Exif}':{'DateTimeOriginal':'2020:01:01 00:00:00','OffsetTimeOriginal':'+00:00'}}})
        self.assertIsNotNone(self.capture()['capture_time'])
        with sqlite3.connect(self.f.path) as db:
            db.execute("INSERT INTO reviews VALUES('r','meta1',NULL,'rejected',NULL,'Reviewer','human','Wrong clock','2026-01-02')")
            db.execute("INSERT INTO reviews VALUES('r2','meta1','r','comment',NULL,'Reviewer','human','Still rejected','2026-01-03')")
        self.assertEqual(self.capture()['state'],'metadata_rejected')
        self.assertIsNone(self.capture()['capture_time'])
    def test_current_analysis_selection_does_not_reuse_obsolete_metadata(self):
        self.meta({'photos_original_metadata':{'date':'1999-01-01T00:00:00Z'}})
        with sqlite3.connect(self.f.path) as db:
            db.execute("INSERT INTO analyses SELECT 'new-analysis',asset,revision,recipe,created,coverage,metadata FROM analyses WHERE id='n1'")
        self.photos('u1',{'date':'2023-01-01T00:00:00Z'})
        self.assertEqual(self.capture()['capture_time'],'2023-01-01T00:00:00+00:00')
        self.assertIsNone(self.capture()['metadata_observation'])
    def test_order_pages_native_and_saved_capture_semantics(self):
        self.photos('u1',{'date':'2020-01-01T00:00:00Z'});self.photos('u2',{'date':'2024-01-01T00:00:00Z'})
        before=self.f.path.read_bytes();f={'date_kind':'capture_time','sort':'newest'}
        a=native.search(self.app,'photos-catalog','useful',limit=1,filters=f)
        b=native.search(self.app,'photos-catalog','useful',a['next_cursor'],a['watermark'],1,filters=f)
        self.assertEqual([a['items'][0]['id'],b['items'][0]['id']],['o2','o1'])
        c=native.search(self.app,'photos-catalog','useful',b['next_cursor'],b['watermark'],1,filters=f)
        self.assertEqual(c['items'][0]['capture_dates']['state'],'multiple_occurrences');self.assertIsNone(c['items'][0]['sort_time'])
        selected=native.search(self.app,'photos-catalog','useful',filters={**f,'from':'2023-01-01'})
        self.assertEqual([r['id'] for r in selected['items']],['o2'])
        v=media.read(self.app.sources,'o2');saved=self.app.pin_media({'observation_id':'o2','digest':v['digest']},'capture-date-pin')
        result=discovery.search(self.app,{'date_kind':'capture_time','from':'2023-01-01'})
        self.assertEqual([r['id'] for r in result['items']],[saved['id']]);self.assertEqual(result['items'][0]['capture_time'],'2024-01-01T00:00:00+00:00')
        self.assertEqual(before,self.f.path.read_bytes())
    def test_bounds_refuse_instead_of_partial_capture_dates(self):
        with self.assertRaises(Refusal):dates.capture_dates(self.app.sources,[('a1','same-content')]*81)
        self.photos('u1',{'date':'2020-01-01T00:00:00Z','unrelated':'x'*48000})
        with self.assertRaises(Refusal):self.capture()

class FreshnessTests(unittest.TestCase):
    def test_successful_check_advances_freshness_failure_does_not(self):
        f=test_discovery.DiscoveryTests();f.setUp();self.addCleanup(f.doCleanups)
        old=discovery.search(f.app,{'type':'evidence','date_kind':'freshness_time'})
        with patch('dreamer.sources.now',return_value='2030-01-02T00:00:00+00:00'):
            f.app.refresh(['fixture'],'freshness-success')
        new=discovery.search(f.app,{'type':'evidence','date_kind':'freshness_time'})
        self.assertEqual(new['items'][0]['freshness_time'],'2030-01-02T00:00:00+00:00')
        self.assertEqual(old['items'][0]['discovery_time'],new['items'][0]['discovery_time'])
        self.assertNotEqual(old['watermark'],new['watermark'])
        with patch.object(f.app.sources,'inspect',side_effect=OSError('unavailable')):f.app.refresh(['fixture'],'freshness-failure')
        failed=discovery.search(f.app,{'type':'evidence','date_kind':'freshness_time'})
        self.assertEqual(failed['items'][0]['freshness_time'],new['items'][0]['freshness_time'])
        self.assertIn('stale',failed['items'][0]['freshness_basis'])
        saved=discovery.save(f.app,{'mode':'query','title':'Fresh observations','author':'Fixture','criteria':{'date_kind':'freshness_time'},'native':{'groups':['media'],'filters':{'date_kind':'capture_time','sort':'newest'}}},'freshness-saved-query')
        q=discovery.detail(f.app,saved['id']);self.assertEqual(q['criteria']['date_kind'],'freshness_time');self.assertEqual(q['native']['filters']['date_kind'],'capture_time')
