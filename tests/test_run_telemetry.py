import unittest
from unittest.mock import patch
import test_cycle, test_review, test_media_ingest
from dreamer import cycle,queue_control
from dreamer.store import encoded
from dreamer.run_telemetry import seconds


class CycleProgressTests(unittest.TestCase):
    setUp=test_cycle.CycleTests.setUp
    prepare=test_cycle.CycleTests.prepare
    stages=test_cycle.CycleTests.stages
    def test_shared_dependency_readiness_and_no_progress_does_not_refresh_advance(self):
        rid=self.prepare(self.stages());before=self.app.store.verify_history()
        t=self.app.run(rid)['progress'];self.assertEqual((t['requested'],t['eligible'],t['committed']),(4,2,0))
        self.assertEqual(before,self.app.store.verify_history())
        cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'telemetry-actual-output')
        t=self.app.run(rid)['progress'];self.assertEqual((t['admitted'],t['committed'],t['eligible']),(1,1,2))
        with self.app.store.connect(write=True) as db:self.app.store.event(db,'cycle.no_progress',{'run_id':rid},'telemetry-observation-only')
        later=self.app.run(rid)['progress'];self.assertEqual(t['last_durable_advance'],later['last_durable_advance']);self.assertIsNone(later['eta_seconds']);self.assertIsNone(later['protection']['lag_units'])
        before=self.app.store.verify_history();summary=next(x for x in self.app.runs()['items'] if x['id']==rid)['progress']
        for k in ['requested','eligible','admitted','committed','output_watermark']:self.assertEqual(summary[k],later[k])
        self.assertEqual(before,self.app.store.verify_history())
    def test_withdrawal_keeps_counts_but_no_private_model_watermarks_or_outputs(self):
        rid=self.prepare(self.stages());cycle.advance(self.app,{'run_id':rid,'step':9,'records':[self.narrative]},'telemetry-private-output')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        t=self.app.run(rid)['progress'];self.assertEqual(t['committed'],1);self.assertEqual(t['eligible'],0);self.assertEqual(t['input_watermarks'],[]);self.assertIsNone(t['admitted']);self.assertTrue(all(x['output_count'] is None for x in t['stages']))
    def test_approval_and_cancel_never_become_generated_artwork_or_backup(self):
        rid=self.app.prepare_card_run({'set_id':self.cardset['id'],'set_revision':1,'model':'fixture'},'telemetry-art')['run_id']
        item=self.app.queue()['items'][0]
        for i,action in enumerate(['approve','cancel']):
            queue_control.operate(self.app,{'action':action,'items':[{'id':item['id'],'version':item['version']+i}],'actor':'Fixture','reason':'Distinct control and output states'},'telemetry-queue-'+action)
        t=self.app.run(rid)['progress'];self.assertEqual((t['requested'],t['admitted'],t['committed'],t['held']),(1,0,0,1));self.assertEqual(t['state_counts'],{'cancelled':1})
        self.assertIsNone(t['protection']['protected_units']);self.assertIsNone(t['cost']['charged_money']);self.assertIsNone(t['eta_seconds'])


class ReviewProgressTests(unittest.TestCase):
    setUp=test_review.ReviewTests.setUp
    tearDown=test_review.ReviewTests.tearDown
    def test_rate_includes_waits_and_estimate_stops_on_pause_and_unavailable_source(self):
        for i in range(2):self.app.advance_review({'run_id':self.rid},'telemetry-review-'+str(i))
        start=seconds(self.app.run(self.rid)['created_at'])
        with patch('dreamer.run_telemetry.time.time',return_value=start+100):
            t=self.app.run(self.rid)['progress'];self.assertEqual(t['eligible'],1);self.assertAlmostEqual(t['rate_per_second'],.02);self.assertAlmostEqual(t['eta_seconds'],50)
        self.app.control_review({'run_id':self.rid,'action':'pause'},'telemetry-pause-review')
        t=self.app.run(self.rid)['progress'];self.assertIsNone(t['eta_seconds']);self.assertEqual(t['eligible'],0);self.assertEqual(t['committed'],2);self.assertEqual(t['held'],1)
        self.app.control_review({'run_id':self.rid,'action':'resume'},'telemetry-resume-review')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1')
        t=self.app.run(self.rid)['progress'];self.assertEqual(t['eligible'],0);self.assertIsNone(t['eta_seconds'])


class NativeProgressTests(unittest.TestCase):
    setUp=test_media_ingest.IngestTests.setUp
    native=test_media_ingest.IngestTests.native
    prepare=test_media_ingest.IngestTests.prepare
    advance=test_media_ingest.IngestTests.advance
    def test_native_attempts_and_index_counts_keep_their_own_denominator(self):
        rid=self.prepare();self.advance(rid,'prepare');self.advance(rid,'dispatch');self.advance(rid,'inspect')
        t=self.app.run(rid)['progress'];self.assertEqual(t['requested'],1);self.assertEqual(t['committed'],1);self.assertEqual(t['attempts'],1)
        counts={x['label']:x['value'] for x in t['native_counters']};self.assertEqual(counts['Requested maximum identities'],4);self.assertEqual(counts['Native indexed'],4)
        self.assertIsNone(t['eta_seconds']);self.assertIsNone(t['last_durable_advance']);self.assertIsNone(t['protection']['protected_units'])
