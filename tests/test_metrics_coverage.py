import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dreamer import metrics, metrics_coverage as coverage
from dreamer.service import Dreamer


class CoverageMetricsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.app=Dreamer(self.root/'app');self.app.store.initialize();metrics.enable(self.app)
    def tearDown(self):self.tmp.cleanup()
    def test_unknown_is_not_zero_and_different_populations_cannot_be_subtracted(self):
        self.assertIsNone(coverage.row('a','a','Media','assets',10)['gap'])
        self.assertEqual(coverage.row('a','a','Media','assets',10,7)['gap'],3)
        with self.assertRaises(ValueError):coverage.row('a','a','Media','assets',10,11)
    def test_media_recipes_do_not_inflate_and_old_revision_does_not_count(self):
        p=self.root/'media.db'
        with sqlite3.connect(p) as db:
            db.executescript('''CREATE TABLE assets(id,kind,revision);
            CREATE TABLE analyses(asset,revision);CREATE TABLE scans(state,finished);
            CREATE TABLE roots(path);INSERT INTO scans VALUES('complete','2026-10-07');
            INSERT INTO assets VALUES('a','image','new'),('b','image','new'),('c','image','new'),('v','video','new');
            INSERT INTO analyses VALUES('a','new'),('a','new'),('b','old');''')
        with patch.object(coverage,'path',return_value=p):rows=coverage.media(self.app)
        image=next(r for r in rows if r['id']=='media:image');video=next(r for r in rows if r['id']=='media:video')
        self.assertEqual((image['known'],image['indexed'],image['gap']),(3,1,2))
        self.assertEqual(image['details']['analysis_for_old_revision_only'],1)
        self.assertEqual((video['known'],video['indexed'],video['gap']),(1,0,1))
        self.assertEqual(image['source_at'],'2026-10-07')
    def test_photos_queue_is_not_mistaken_for_whole_census(self):
        p=self.root/'journal.db'
        with sqlite3.connect(p) as db:
            db.executescript('CREATE TABLE cycles(inventory,created);CREATE TABLE items(state,updated);')
            db.execute('INSERT INTO cycles VALUES(?,1)',(json.dumps({'visible_photos':100,'frozen_at':100}),))
            db.execute("INSERT INTO items VALUES('indexed',200)")
        with patch('dreamer.media_delivery.configuration',return_value=({},p)):
            r=coverage.photos(self.app,'stills')[0]
        self.assertEqual(r['known'],100);self.assertIsNone(r['indexed']);self.assertIsNone(r['gap'])
        self.assertEqual(r['details']['queue_total'],1)
    def test_note_index_intersection_ignores_duplicates_and_orphans(self):
        p=self.root/'brain.db'
        with sqlite3.connect(p) as db:
            for table,key,fts in [('wiki_articles','article_id','article_fts'),('content_items','item_id','item_fts'),('ai_chat_turns','turn_id','ai_turn_fts')]:
                db.execute('CREATE TABLE '+table+'('+key+',updated_at)');db.execute('CREATE TABLE '+fts+'('+key+')')
                db.executemany('INSERT INTO '+table+' VALUES(?,?)',[('a','2026-11-01'),('b','2026-11-02')])
                db.executemany('INSERT INTO '+fts+' VALUES(?)',[('a',),('a',),('orphan',)])
            db.executescript('CREATE TABLE agent_notes(created_at);')
        with patch.object(coverage,'path',return_value=p):rows=coverage.brain(self.app)
        for r in rows[:3]:self.assertEqual((r['known'],r['indexed'],r['gap']),(2,1,1))
        self.assertIsNone(rows[3]['indexed'])
    def test_owner_failure_keeps_last_good_and_other_owners_advance(self):
        def snapshot(n):return [coverage.row('media:image','Images','Media','files',10,n)]
        with patch.object(coverage,'media',return_value=snapshot(6)),patch.object(coverage,'photos',return_value=[]),patch.object(coverage,'ledger',return_value=[]),patch.object(coverage,'brain',return_value=[]),patch.object(coverage,'documents',return_value=[]):
            metrics.collect(self.app,'coverage')
            metrics.collect(self.app,'coverage')  # Finish dream phase before the next source check.
        with patch.object(coverage,'media',side_effect=OSError('offline')),patch.object(coverage,'photos',return_value=[]),patch.object(coverage,'ledger',return_value=[]),patch.object(coverage,'brain',return_value=[coverage.row('brain:a','Articles','Knowledge','records',2,2)]),patch.object(coverage,'documents',return_value=[]):
            metrics.collect(self.app,'coverage')
        g=metrics.get(self.app,'coverage')['groups'][0];rows=g['coverage_rows']
        self.assertEqual(rows[0]['indexed'],6);self.assertEqual(rows[0]['error'],'offline')
        self.assertEqual(rows[1]['gap'],0)
        self.assertTrue(rows[0]['last_good_at'])
    def test_refresh_and_daily_history_track_changed_gap(self):
        for at,n in [('2026-11-14T18:00:00Z',4),('2026-11-15T18:00:00Z',7)]:
            r=coverage.row('x','X','Media','files',10,n)
            with patch.object(metrics,'now',return_value=at):metrics.save(self.app,'coverage',metrics.result([], [r],coverage_rows=[r]))
        self.assertEqual([r['gap'] for r in metrics.entity_history(self.app,'coverage','x')['items']],[6,3])
        metrics.control(self.app,'refresh','coverage')
        with self.app.store.connect() as db:self.assertEqual(db.execute("SELECT next_at FROM metric_current WHERE name='coverage'").fetchone()[0],0)
    def test_metadata_discovery_finds_new_files_and_missing_root_is_unknown(self):
        folder=self.root/'source';folder.mkdir();(folder/'rollout-1.jsonl').write_text('one')
        self.assertEqual(len(coverage.local_files(folder,'**/rollout-*.jsonl')),1)
        (folder/'rollout-2.jsonl').write_text('two')
        self.assertEqual(len(coverage.local_files(folder,'**/rollout-*.jsonl')),2)
        with self.assertRaises(OSError):coverage.local_files(folder/'missing','**/*')

    def test_observer_separates_source_reads_and_dream_reconciliation(self):
        with patch.object(coverage,'media',return_value=[]),patch.object(coverage,'photos',return_value=[]),patch.object(coverage,'ledger',return_value=[]),patch.object(coverage,'brain',return_value=[]),patch.object(coverage,'documents',return_value=[]),patch.object(coverage,'dream_progress',return_value={'state':'unmeasured'}) as dream:
            metrics.collect(self.app,'coverage');self.assertEqual(dream.call_count,0)
            with patch.object(coverage,'media',side_effect=AssertionError('Do not re-read sources in dream phase')):
                metrics.collect(self.app,'coverage')
            self.assertEqual(dream.call_count,1)
            g=metrics.get(self.app,'coverage')['groups'][0];self.assertFalse(g['dream_pending'])

    def seed_dream(self):
        with self.app.store.connect(write=True) as db:
            db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',('cycle:test','completed_for_scope','Test dream',json.dumps({'kind':'dream_cycle'}),'2026-11-15','2026-11-15',None))
            for stage in ('7','9'):
                db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',('cycle:test','unit:'+stage,stage,'complete',json.dumps({'media_backlog':{'id':'population'}}) if stage=='7' else '{}','2026-11-15'))
    def dream_receipt(self):
        return {'counts':{'target_items':12,'indexed_items':10,'authored_items':6},'population':'population',
                'items':[],'scope':'Only this saved population','meaning':'Finished batch with outputs','next_action':'Continue remaining batches'}
    def test_dreaming_gap_is_separate_from_indexing_gap_and_reuses_unchanged_receipts(self):
        self.seed_dream()
        with patch('dreamer.cultivation_coverage.read',return_value=self.dream_receipt()) as read:
            first=coverage.dream_progress(self.app)
            second=coverage.dream_progress(self.app,first)
            self.assertEqual(read.call_count,1)
        self.assertEqual((first['known'],first['indexed'],first['dreamed'],first['index_gap'],first['dream_gap']),(12,10,6,2,4))
        self.assertEqual(second['scope'],'Only this saved population')
        with self.app.store.connect(write=True) as db:db.execute("UPDATE units SET updated_at='2026-11-16' WHERE stage='9'")
        updated=self.dream_receipt();updated['counts']['authored_items']=8
        with patch('dreamer.cultivation_coverage.read',return_value=updated) as read:
            third=coverage.dream_progress(self.app,first)
        self.assertEqual(read.call_count,1);self.assertEqual(third['dream_gap'],2)
    def test_dream_mismatch_does_not_become_complete_or_zero(self):
        self.seed_dream();native=self.dream_receipt();native['counts']['authored_items']=15
        with patch('dreamer.cultivation_coverage.read',return_value=native):r=coverage.dream_progress(self.app)
        self.assertEqual(r['state'],'unmeasured');self.assertNotIn('dream_gap',r)
    def test_no_dream_population_means_unknown_not_zero(self):
        r=coverage.dream_progress(self.app)
        self.assertEqual(r['state'],'unmeasured');self.assertNotIn('dreamed',r)

if __name__=='__main__':unittest.main()
