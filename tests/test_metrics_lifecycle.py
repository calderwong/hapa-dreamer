import json
import sqlite3
import unittest
from dreamer.metrics_lifecycle import usage_counts, completion_events, turn_members


class LifecycleTests(unittest.TestCase):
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
