import json
import sqlite3
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from dreamer import metrics, metrics_lifecycle
from dreamer.service import Dreamer
from dreamer.metrics_lifecycle import usage_counts, completion_events, turn_members


class LifecycleTests(unittest.TestCase):
    def test_turn_gap_reconciles_branch_copies_and_distinct_reasons(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'ledger.db'
            with sqlite3.connect(p) as db:
                db.executescript('''CREATE TABLE reading_editions(edition,created_at);
                CREATE TABLE reading_units(edition,ordinal,kind,kind_ordinal,source,source_time,title);
                CREATE TABLE reading_members(edition,unit_ordinal,position,message_id);
                CREATE TABLE corpus_enrichment_work(run_id,ordinal,pointer,state);
                CREATE TABLE corpus_enrichment_results(run_id,ordinal,error_code,output_json,recorded_at,elapsed_seconds);
                CREATE TABLE corpus_enrichment_events(seq,kind,recorded_at);
                INSERT INTO reading_editions VALUES('new','2026-11-15');
                INSERT INTO corpus_enrichment_events VALUES(1,'worker_interrupted','2026-09-29');''')
                for ed,ordinal,messages in [('new',1,['a']),('new',2,['a']),('new',3,['b','new']),('new',4,['c']),('new',5,['d']),('new',6,['e']),('old',1,['a']),('old',2,['b','old'])]:
                    db.execute('INSERT INTO reading_units VALUES(?,?,?,?,?,?,?)',(ed,ordinal,'T',ordinal,'Test','2026-01-01','Example'))
                    db.executemany('INSERT INTO reading_members VALUES(?,?,?,?)',[(ed,ordinal,i,m) for i,m in enumerate(messages)])
                for ordinal,pointer,state in [(1,'HTLN1/old/T1','proposed'),(2,'HTLN1/old/T2','proposed'),(3,'HTLN1/new/T4','pending'),(4,'HTLN1/new/T5','quarantined')]:
                    db.execute('INSERT INTO corpus_enrichment_work VALUES(?,?,?,?)',('r',ordinal,pointer,state))
                db.executemany('INSERT INTO corpus_enrichment_results VALUES(?,?,?,?,?,?)',[('r',i,None,'{"summary":"analyzed"}','2026-09-28',1.0) for i in (1,2)])
            rows={}
            with patch.object(metrics_lifecycle,'path',return_value=p):metrics_lifecycle.turns(None,rows)
            r=rows['turns'];self.assertEqual((r['known'],r['analyzed'],r['analysis_records']),(6,2,1))
            self.assertEqual(r['analysis_gap_reasons'],{'changed_membership':1,'pending':1,'quarantined':1,'no_matching_work':1})
            self.assertEqual(r['repeated_branch_projections'],1)

    def test_refresh_timings_record_failure_without_losing_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            app=Dreamer(Path(tmp));app.store.initialize();metrics.enable(app)
            with patch.object(metrics,'lifecycle',return_value=metrics.result([],[],next_phase='inventory')):
                metrics.collect(app,'lifecycle')
            first=metrics.get(app,'lifecycle')['groups'][0]['refresh_process']
            with patch.object(metrics,'lifecycle',side_effect=RuntimeError('source unavailable')):
                with self.assertRaises(RuntimeError):metrics.collect(app,'lifecycle')
            last=metrics.get(app,'lifecycle')['groups'][0]['refresh_process']
            self.assertEqual(last['state'],'failed');self.assertEqual(last['error'],'source unavailable')
            self.assertEqual(last['phases']['inventory']['last_success_at'],first['finished_at'])
            self.assertGreaterEqual(last['duration_seconds'],0);self.assertEqual(len(last['history']),2)

    def test_repeat_uses_are_separate_from_items_and_citations(self):
        events=[dict(run='one',ids=['a','a','b']),dict(run='one',ids=['a']),dict(run='two',ids=['a','b'])]
        r=usage_counts(events)
        self.assertEqual((r['dreamed'],r['dream_uses'],r['reused_items'],r['repeated_uses'],r['dream_runs']),(2,5,2,3,2))

    def database(self):
        db=sqlite3.connect(':memory:');db.row_factory=sqlite3.Row
        db.executescript('''CREATE TABLE runs(id,manifest);CREATE TABLE units(run_id,stage,status,updated_at,result);
        CREATE TABLE records(id,revision,title,source_refs,digest);''')
        db.execute('INSERT INTO runs VALUES(?,?)',('dream',json.dumps({'kind':'dream_cycle'})))
        db.execute('INSERT INTO records VALUES(?,?,?,?,?)',('output',1,'A result','["ev:a","ev:a"]','valid'))
        self.addCleanup(db.close);return db

    def output(self):return dict(type='record',id='output',revision=1,digest='valid')

    def test_outputs_and_duplicate_receipts_do_not_multiply_one_use(self):
        db=self.database();c=dict(input_batch='b',input_complete=True,outputs=[self.output(),self.output()])
        body=dict(input_batches=[dict(id='b',source_refs=['ev:a','ev:b'])],completed_batches=[c,c])
        db.execute('INSERT INTO units VALUES(?,?,?,?,?)',('dream','9','awaiting_agent','date',json.dumps(body)))
        events,_=completion_events(db)
        self.assertEqual(len(events),1);self.assertEqual(events[0]['refs'],{'ev:a','ev:b'})

    def test_drafts_and_missing_output_are_not_finished_dreams(self):
        db=self.database();bad={**self.output(),'digest':'changed'}
        body=dict(completed_batches=[dict(input_batch='a',input_complete=False,outputs=[self.output()]),dict(input_batch='b',outputs=[bad])])
        db.execute('INSERT INTO units VALUES(?,?,?,?,?)',('dream','9','awaiting_agent','date',json.dumps(body)))
        events,issues=completion_events(db);self.assertEqual(events,[]);self.assertEqual(issues['missing_output'],1)

    def test_legacy_accepted_stage_retains_prior_dream_uses(self):
        db=self.database();db.execute('INSERT INTO units VALUES(?,?,?,?,?)',('dream','9','accepted','date',json.dumps({'outputs':[self.output()]})))
        events,_=completion_events(db);self.assertEqual(len(events),1);self.assertEqual(events[0]['refs'],{'ev:a'})

    def test_turn_identity_uses_actual_T_kind_and_ordered_membership(self):
        db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        db.executescript('''CREATE TABLE reading_units(edition,ordinal,kind,kind_ordinal);
            CREATE TABLE reading_members(edition,unit_ordinal,position,message_id);
            INSERT INTO reading_units VALUES('new',7,'T',1),('new',8,'E',1);
            INSERT INTO reading_members VALUES('new',7,2,'response'),('new',7,1,'human'),('new',8,1,'tool');''')
        self.assertEqual(turn_members(db,'new'),{1:('human','response')})
