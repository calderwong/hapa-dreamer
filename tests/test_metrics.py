import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from dreamer.service import Dreamer
from dreamer import metrics
from dreamer.metrics_files import scan_chunk,start_scan
from dreamer.metrics_cards import array_records,asset_flags

class MetricsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.app=Dreamer(self.root/'control');self.app.store.initialize();metrics.enable(self.app)
    def tearDown(self):self.tmp.cleanup()
    def value(self,n):return metrics.result([metrics.metric('count','Records',n)],[{'id':'one','name':'One','words':n}])
    def test_refresh_failure_retains_reading_and_pause_keeps_history(self):
        metrics.save(self.app,'turns',self.value(5));metrics.save(self.app,'turns',error='Owner unavailable')
        g=metrics.get(self.app,'turns')['groups'][0]
        self.assertEqual(g['metrics'][0]['value'],5);self.assertEqual(g['error'],'Owner unavailable')
        metrics.enable(self.app,False);self.assertEqual(metrics.get(self.app)['groups'][0]['metrics'][0]['value'],5)
    def test_daily_latest_reuses_catalog_and_per_record_history(self):
        for date,n in [('2026-11-05T18:00:00+00:00',3),('2026-11-05T19:00:00+00:00',4),('2026-11-06T18:00:00+00:00',4)]:
            with patch.object(metrics,'now',return_value=date):metrics.save(self.app,'turns',self.value(n))
        h=metrics.entity_history(self.app,'turns','one')['items'];self.assertEqual([i['words']for i in h],[4,4])
        with self.app.store.connect() as db:self.assertEqual(db.execute('select count(*) from metric_catalogs').fetchone()[0],1)
    def test_observer_updates_and_reopening_reuses_state(self):
        with self.app.store.connect(write=True) as db:db.execute("update metric_current set next_at=9999999999 where name!='turns'")
        with patch.object(metrics,'turns',return_value=self.value(7)),patch.object(metrics,'legacy_history',return_value={}):
            metrics.Observer(self.app).poll()
        reopened=Dreamer(self.app.store.root);self.assertEqual(metrics.get(reopened,'turns')['groups'][0]['metrics'][0]['value'],7)
        metrics.control(reopened,'refresh','turns')
        with patch.object(metrics,'turns',return_value=self.value(8)),patch.object(metrics,'legacy_history',return_value={}):metrics.Observer(reopened).poll()
        self.assertEqual(metrics.get(reopened,'turns')['groups'][0]['metrics'][0]['value'],8)
    def test_file_scan_resume_excludes_media_and_dependencies(self):
        root=self.root/'source';root.mkdir();(root/'node_modules').mkdir();(root/'node_modules'/'bad.js').write_text('ignored')
        for i in range(3200):(root/(str(i)+'.py')).write_text('a\nb\n')
        (root/'picture.jpg').write_bytes(b'image');state=start_scan();done=scan_chunk(root,state);self.assertFalse(done)
        state=json.loads(json.dumps(state));scan_chunk(root,state);state=json.loads(json.dumps(state))
        while not scan_chunk(root,state):pass
        self.assertEqual(state['lines'],6400);self.assertEqual(state['code_files'],3200)
    def test_native_json_cursor_at_record_boundary_and_media_references(self):
        p=self.root/'cards.json';p.write_text(json.dumps({'cards':[{'id':str(i),'text':'brace } quotation \\" unicode ☃','imageUrl':'art.png'}for i in range(12)]}))
        first=next(array_records(p,'cards'));remaining=list(array_records(p,'cards',first[1]))
        self.assertEqual(len([r for r,_,done in remaining if not done]),11);self.assertTrue(remaining[-1][2])
        self.assertEqual(asset_flags(first[0]),(True,False))
    def test_large_document_resumes_words_without_copy(self):
        root=self.root/'large';root.mkdir();text=('hello 世界 '+('x'*100)+'\n')*60000;(root/'large.md').write_text(text)
        state=start_scan();scan_chunk(root,state);self.assertTrue(state.get('large_file'));state=json.loads(json.dumps(state))
        while not scan_chunk(root,state):state=json.loads(json.dumps(state))
        self.assertEqual(state['document_words'],len(text.split()));self.assertEqual(state['documents'],1)
    def test_pacific_day(self):self.assertEqual(metrics.day('2026-11-06T01:00:00Z'),'2026-11-05')

if __name__=='__main__':unittest.main()
