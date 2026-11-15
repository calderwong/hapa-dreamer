from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from dreamer.store import Store, Refusal


QUERY = 'WITH RECURSIVE n(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM n WHERE x<10000) SELECT sum(x) FROM n'


class StoreQueryBudgetTests(unittest.TestCase):
    def setUp(self):
        temp=TemporaryDirectory();self.addCleanup(temp.cleanup)
        self.store=Store(Path(temp.name)/'data');self.store.initialize()

    def test_time_between_statements_does_not_interrupt_a_fast_query(self):
        clock=[0]
        with patch('dreamer.store.time.monotonic',side_effect=lambda:clock[0]):
            with self.store.connect() as db:
                db.execute('SELECT 1').fetchone()
                clock[0]=100  # Reading/checking sources outside SQLite.
                self.assertEqual(db.execute(QUERY).fetchone()[0],50005000)

    def test_slow_statement_still_interrupts_and_rolls_back_its_transaction(self):
        clock=[0]
        def operation(db):
            db.execute("INSERT INTO meta VALUES('must-rollback','yes')")
            def expensive(value):
                clock[0]+=1
                return value
            db.create_function('expensive',1,expensive)
            db.execute(QUERY.replace('sum(x)','sum(expensive(x))')).fetchone()
            return {'ok':True}
        with patch('dreamer.store.time.monotonic',side_effect=lambda:clock[0]):
            with self.assertRaises(Refusal) as caught:
                self.store.mutation('query-budget-interruption',{},operation)
        self.assertEqual(caught.exception.code,'query_budget_exceeded')
        with self.store.connect() as db:
            self.assertIsNone(db.execute("SELECT value FROM meta WHERE key='must-rollback'").fetchone())
            self.assertIsNone(db.execute("SELECT response FROM requests WHERE id='query-budget-interruption'").fetchone())
