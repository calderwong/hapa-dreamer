"""Saved capture links retain permission checks without requiring live execution."""
import json
import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from dreamer.cycle_owners import linked_run
from dreamer.store import Refusal


class HistoricalCaptureTests(unittest.TestCase):
    def setUp(self):
        self.db=sqlite3.connect(':memory:'); self.db.row_factory=sqlite3.Row
        self.addCleanup(self.db.close)
        self.db.execute('CREATE TABLE runs(id TEXT,manifest TEXT,status TEXT)')
        m={'kind':'capture_execution','source':'ledger','owner':{'database':'/saved/ledger.sqlite','database_identity':[1,2]},'native_run':'bulk:old'}
        self.db.execute('INSERT INTO runs VALUES(?,?,?)',('capture:old',json.dumps(m),'observed'))
        self.app=SimpleNamespace(sources=SimpleNamespace(config={'ledger':{'kind':'ledger','path':'/saved/ledger.sqlite'}}))

    def test_saved_link_remains_readable_without_live_identity_probe(self):
        with patch('dreamer.capture_execution.native_read',side_effect=AssertionError('historical read must not dispatch or probe')):
            result=linked_run(self.app,self.db,{'id':'capture:old'})
        self.assertEqual(result['manifest']['owner']['database_identity'],[1,2])

    def test_removed_or_retargeted_source_still_refuses(self):
        self.app.sources.config['ledger']['path']='/different/ledger.sqlite'
        with self.assertRaises(Refusal): linked_run(self.app,self.db,{'id':'capture:old'})
        self.app.sources.config.clear()
        with self.assertRaises(Refusal): linked_run(self.app,self.db,{'id':'capture:old'})
