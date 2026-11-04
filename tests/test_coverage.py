import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from dreamer.service import Dreamer
from dreamer.store import Store


class CoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-coverage-');self.data=Path(self.tmp.name);Store(self.data).initialize()
        (self.data/'sources.json').write_text(json.dumps({'ledger':{'kind':'ledger','path':'fixture-not-opened'}}));self.app=Dreamer(self.data)
    def tearDown(self):self.tmp.cleanup()
    def test_missing_families_are_unknown_scope_not_zero_capture(self):
        before=self.app.store.verify_history();r=self.app.source_coverage()
        self.assertEqual(r['denominators']['known_families'],12);self.assertIsNone(r['denominators']['remote_total'])
        self.assertEqual(r['denominators']['families_with_saved_index'],0)
        self.assertTrue(all(i['disposition']=='unavailable_in_dreamer' and i['last_capture'] is None for i in r['items']))
        self.assertEqual(before,self.app.store.verify_history())
    def test_stale_observations_preserve_counts_without_inventing_capture_time(self):
        snap={'id':'ledger','kind':'ledger','status':'available','watermark':'fixture-watermark','observed_at':'2026-01-02','records':[],
            'body':{'sources':[{'source':'Codex','messages':7,'unknown_time':2,'unresolved_origin':1}], 'edition':{'edition':'reading:fixture','created_at':'2026-01-01'}}}
        with patch.object(self.app.sources,'inspect',return_value=snap):self.app.refresh(['ledger'],'coverage-fixture-refresh')
        with patch.object(self.app.sources,'inspect',side_effect=OSError('fixture unavailable')):self.app.refresh(['ledger'],'coverage-fixture-stale')
        r=self.app.source_coverage();row=next(i for i in r['items'] if i['source']=='Codex')
        self.assertEqual(r['denominators']['families_with_saved_index'],1);self.assertEqual(row['disposition'],'partial')
        self.assertEqual(row['observations'][0]['indexed_messages'],7);self.assertEqual(row['observations'][0]['snapshot_status'],'stale')
        self.assertIsNone(row['last_capture']);self.assertEqual(row['observations'][0]['reading_edition_created_at'],'2026-01-01')


if __name__=='__main__':unittest.main()
