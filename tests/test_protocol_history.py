import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from dreamer import protocol_history as h
from dreamer.store import Refusal


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.path = self.root/'ledger.sqlite'
        with sqlite3.connect(self.path) as db:
            db.executescript('''CREATE TABLE corpus_messages(row_id INTEGER PRIMARY KEY,message_id TEXT,role TEXT,source_time TEXT,body TEXT);
              CREATE VIRTUAL TABLE corpus_fts USING fts5(title,body);
              CREATE TABLE reading_units(edition TEXT,ordinal INTEGER,kind TEXT,kind_ordinal INTEGER);
              CREATE TABLE reading_members(edition TEXT,unit_ordinal INTEGER,message_id TEXT);
              CREATE TABLE semantic_editions(edition TEXT,document_json TEXT);''')
            db.executemany('INSERT INTO corpus_messages VALUES(?,?,?,?,?)',[(1,'m','user','2026-05-31','Please introduce the protocol'),(2,'song','user','2026-06-01','For The Throat song lyrics'),(3,'reply','assistant','2026-05-31','Created the protocol')])
            db.execute("INSERT INTO corpus_fts(rowid,title,body) VALUES(2,'Song','For The Throat song lyrics')")
            db.executemany('INSERT INTO reading_units VALUES(?,?,?,?)',[('old',1,'T',7),('new',2,'T',8),('unrelated',3,'T',7)])
            db.executemany('INSERT INTO reading_members VALUES(?,?,?)',[('old',1,'m'),('new',2,'m'),('unrelated',3,'song')])
            db.execute('INSERT INTO semantic_editions VALUES(?,?)',('sem',json.dumps({'chapters':[{'first_turn':7,'last_turn':7},{'first_turn':8,'last_turn':8}]})))
        self.sources = SimpleNamespace(config={'turns-ledger':{'kind':'ledger','path':str(self.path)}})
    def tearDown(self):
        self.tmp.cleanup()
        h._membership = None

    def test_exact_message_join_across_editions_excludes_same_number_elsewhere(self):
        index={'checked_at':'now','batches':2,'items':[
            {'batch_id':'a','chapter_ref':'input-a','pointers':['HTLN1/old/T0000007','HTLN1/new/T0000008'],'volumes':[{'ref':'volume-a','restricted':False}],'restricted':False},
            {'batch_id':'b','chapter_ref':'wrong','pointers':['HTLN1/unrelated/T0000007'],'volumes':[],'restricted':False}]}
        with patch.object(h.semantic,'config',return_value=({'path':str(self.path)},{},'policy',[])), \
             patch.object(h.semantic,'spec',return_value={'edition':'sem','recorded_at':'saved'}), \
             patch.object(h.semantic,'metadata',return_value={'reading_edition':'new'}), \
             patch.object(h.semantic,'controls',return_value={}), patch.object(h.semantic,'holds',return_value={}), \
             patch.object(h.semantic,'header',side_effect=lambda db,ed,level,n,*a:{'pointer':str(n)}), \
             patch.object(h,'volume_index',return_value=index), \
             patch.object(h.library,'chapter',return_value={'chapter':{'interpretations':[{'name':'Actual input','summary':'Substance','status':'unreviewed'}]}}), \
             patch.object(h.library,'read',return_value={'edition':{'title':'Actual Volume','summary':{'text':'Substance'}}}):
            r=h.containers(self.sources,['m'])
        self.assertEqual(r['chapters'],[{'pointer':'2'}])
        self.assertEqual([i['chapter_ref'] for i in r['volume_inputs']],['input-a'])
        self.assertEqual(len(r['volume_inputs'][0]['matched_pointers']),2)
        self.assertEqual(r['turns'],[{'edition':'new','ordinal':2,'kind_ordinal':8}])

    def test_changed_and_missing_evidence_never_verify(self):
        proof={'owner':'ledger','message_id':'m','sha256':hashlib.sha256(b'Please introduce the protocol').hexdigest()}
        self.assertEqual(h.evidence(self.sources,proof)['state'],'verified')
        with sqlite3.connect(self.path) as db:db.execute("UPDATE corpus_messages SET body='Revised' WHERE message_id='m'")
        self.assertEqual(h.evidence(self.sources,proof)['state'],'changed')
        proof['message_id']='absent'
        self.assertEqual(h.evidence(self.sources,proof)['state'],'missing')

    def test_mentions_are_not_promoted_to_reviewed_history(self):
        with patch.object(h,'family',return_value=({'title':'For The Throat'},{})):
            r=h.mentions(self.sources,'family',limit=1)
        self.assertEqual(r['items'][0]['message_id'],'song')
        self.assertIn('NOT attached',r['scope'])
        self.assertNotIn('relation',r['items'][0])

    def test_source_failure_is_unknown_not_zero(self):
        e={'id':'e','turn_id':'t','protocol_ids':['p'],'evidence':[{'owner':'ledger','message_id':'m','sha256':hashlib.sha256(b'Please introduce the protocol').hexdigest()}]}
        with patch.object(h,'family',return_value=({'title':'P'},{'watermark':'w'})), \
             patch.object(h,'registry',return_value={'events':[e],'scope':'reviewed'}), \
             patch.object(h,'containers',side_effect=Refusal('unavailable','Native source unavailable',503)), \
             patch.object(h,'native_links',side_effect=Refusal('unavailable','Native source unavailable',503)):
            r=h.history(self.sources,'p')
        self.assertIsNone(r['counts']['volumes'])
        self.assertIsNone(r['native_associations'])
        self.assertEqual(r['counts']['verified_turns'],1)
        self.assertTrue(r['errors'])

    def test_unknown_protocol_and_changed_inventory_refuse(self):
        with patch.object(h.protocol_inventory,'_load',return_value={'watermark':'now','rows':[{'catalog_id':'p'}]}):
            with self.assertRaises(Refusal):h.family('/etc/passwd')
            with self.assertRaises(Refusal):h.family('p','old')

    def test_native_result_matches_identity_not_similar_title(self):
        path=self.root/'sb.sqlite'
        with sqlite3.connect(path) as db:
            db.executescript('CREATE TABLE turn_result_links(link_id,turn_id,relation_type,score,result_title,result_path,evidence_text,result_id); CREATE TABLE ai_chat_turns(turn_id,user_message_id,turn_started_at);')
            db.executemany('INSERT INTO turn_result_links VALUES(?,?,?,?,?,?,?,?)',[('yes','t','associated',1,'Other title','','proof','exact'),('no','t','associated',1,'Protocol P','','name only','wrong')])
            db.execute("INSERT INTO ai_chat_turns VALUES('t','m','date')")
        with patch.object(h.secondbrain_chats,'configuration',return_value=({},path)):
            rows=h.native_links(self.sources,{'record_details':[{'ref':'/owner.db#cards/exact'}]})
        self.assertEqual([r['link_id'] for r in rows],['yes'])


if __name__=='__main__':unittest.main()
