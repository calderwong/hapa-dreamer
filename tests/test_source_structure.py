"""Exact source relationships and execution types; no native writes or children."""
import hashlib
import json
import sqlite3
import unittest
import test_reading as fixture
from dreamer import reading,source_structure as structure
from dreamer.store import Refusal


class StructureTests(unittest.TestCase):
    setUp=fixture.ReadingTests.setUp
    tearDown=fixture.ReadingTests.tearDown

    def inspect(self,mid='m1',**kwargs):
        return structure.structure(self.sources,'turns-ledger',mid,'conv','capture-1',**kwargs)

    def test_native_branches_revisions_and_empty_messages_stay_separate(self):
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE corpus_placements SET parent_native_id='n1' WHERE message_id IN ('m2','m3')")
            db.execute("UPDATE corpus_messages SET body='' WHERE message_id='m3'")
            db.execute("INSERT INTO corpus_messages SELECT 4,'m1-edited',source,source_key,native_id,role,actor,attribution,model,source_time,title,'Edited source',evidence_json,'2026-02-01' FROM corpus_messages WHERE message_id='m1'")
            db.execute("INSERT INTO corpus_placements VALUES('m1-edited','conv','capture-2',1,NULL,1)")
        before=self.path.read_bytes();r=self.inspect()
        self.assertEqual([m['message_id'] for m in r['relations']['children']['items']],['m2','m3'])
        self.assertEqual([m['message_id'] for m in r['revisions']['items']],['m1','m1-edited'])
        child=self.inspect('m3');self.assertTrue(child['empty_text']);self.assertIsNone(child['native_status'])
        self.assertEqual(child['relations']['parent']['items'][0]['message_id'],'m1')
        self.assertEqual(child['relations']['siblings']['items'][0]['message_id'],'m2')
        self.assertEqual(child['placement']['current_path'],0)
        self.assertEqual(reading.message(self.sources,'turns-ledger','m1')['text'],self.text[:12000])
        self.assertEqual(self.path.read_bytes(),before)

    def test_classification_preserves_declared_human_injected_delegated_and_tool(self):
        cases=[('user','operator_attested_human_side','Hello',False,'declared_human_input'),
               ('user','operator_attested_human_side','<codex_internal_context>resume',False,'injected_context'),
               ('user','user_role_origin_unresolved','<skill>instructions',False,'injected_context'),
               ('user','operator_attested_human_side','Work',True,'delegated_input'),
               ('tool','native_role','Result',False,'tool_result'),
               ('toolResult','','Result',False,'tool_result'),
               ('developer','','Instructions',False,'harness_instruction'),
               ('user','user_role_origin_unresolved','Hi',False,'user_origin_unresolved')]
        for role,basis,text,delegated,want in cases:
            with self.subTest(want=want):self.assertEqual(structure.event_kind(role,basis,text,delegated),want)
        self.assertEqual(structure.event_kind('user',proxy=True),'task_artifact_proxy')

    def codex(self):
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE codex_occurrences(occurrence_id TEXT PRIMARY KEY,source_id TEXT,native_session_id TEXT,line_sha TEXT,first_line_number INTEGER,record_type TEXT,payload_type TEXT,role TEXT,source_timestamp TEXT,native_item_id TEXT,raw_line BLOB)')
            rows=[('header',1,'session_meta',{'source':{'subagent':{'parent_thread_id':'parent'}}}),
                  ('message',2,'response_item',{'type':'message','role':'user','content':[{'type':'input_text','text':'Do work'}]}),
                  ('call',3,'response_item',{'type':'function_call','name':'fixture_tool','arguments':'🌙'*13000}),
                  ('output',3,'response_item',{'type':'function_call_output','output':'synthetic result'}),
                  ('abort',4,'event_msg',{'type':'turn_aborted'}),
                  ('complete',5,'event_msg',{'type':'task_complete'})]
            for ident,line,typ,payload in rows:
                raw=json.dumps({'type':typ,'payload':payload},ensure_ascii=False).encode();sha=hashlib.sha256(raw).hexdigest()
                db.execute('INSERT INTO codex_occurrences VALUES(?,?,?,?,?,?,?,?,?,?,?)',(ident,'source-key','session',sha,line,typ,payload.get('type'),payload.get('role'),None,None,raw))
                if ident=='message':db.execute("UPDATE corpus_messages SET evidence_json=? WHERE message_id='m1'",(json.dumps({'kind':'codex_occurrence','occurrence_id':ident,'record_sha':sha}),))

    def test_execution_pages_pin_watermark_and_never_pair_mirrors_or_tools(self):
        self.codex();first=self.inspect(limit=3);e=first['execution']
        self.assertEqual(first['event_type'],'delegated_input');self.assertTrue(first['delegated_session'])
        self.assertEqual(e['items'][-1]['event_type'],'tool_call')
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT INTO codex_occurrences SELECT 'later',source_id,native_session_id,line_sha,6,record_type,payload_type,role,source_timestamp,native_item_id,raw_line FROM codex_occurrences WHERE occurrence_id='message'")
        second=self.inspect(after=e['next_cursor'],watermark=e['watermark'])['execution']
        self.assertEqual([r['occurrence_id'] for r in second['items']],['output','abort','complete'])
        self.assertEqual([r['event_type'] for r in second['items']],['tool_result','interruption_event','completion_event'])
        self.assertEqual(len(self.inspect()['execution']['items']),7)
        self.assertIsNone(first['native_status'])

    def test_exact_event_unicode_pages_and_cross_session_refusal(self):
        self.codex();before=self.path.read_bytes()
        a=structure.execution_event(self.sources,'turns-ledger','m1','call',0,12000)
        b=structure.execution_event(self.sources,'turns-ledger','m1','call',12000,12000)
        with sqlite3.connect(self.path) as db:raw=db.execute("SELECT raw_line FROM codex_occurrences WHERE occurrence_id='call'").fetchone()[0].decode()
        self.assertEqual(a['text']+b['text'],raw);self.assertEqual(a['next_offset'],12000)
        self.assertEqual(self.path.read_bytes(),before)
        with sqlite3.connect(self.path) as db:db.execute("UPDATE codex_occurrences SET native_session_id='other' WHERE occurrence_id='call'")
        with self.assertRaises(Refusal):structure.execution_event(self.sources,'turns-ledger','m1','call')

    def test_openai_incomplete_and_opaque_source_is_not_completed_response(self):
        with sqlite3.connect(self.path) as db:
            db.execute('CREATE TABLE node_revisions(conversation_id TEXT,conversation_revision TEXT,native_node_id TEXT,raw_json TEXT)')
            db.execute('INSERT INTO node_revisions VALUES(?,?,?,?)',('c','rev','n1',json.dumps({'message':{'status':'in_progress','end_turn':False}})))
            db.execute("UPDATE corpus_messages SET evidence_json=?,body='' WHERE message_id='m1'",(json.dumps({'kind':'openai_node','conversation_id':'c','conversation_revision':'rev','native_node_id':'n1','non_text_parts':2}),))
        r=self.inspect();self.assertEqual(r['native_status'],'in_progress');self.assertEqual(r['end_turn'],0)
        self.assertTrue(r['empty_text']);self.assertEqual(r['non_text_parts'],2);self.assertIsNone(r['finish_reason'])

    def test_bad_bounds_and_mismatched_capture_refuse(self):
        self.codex()
        for kwargs in ({'after':'oops'},{'watermark':10**10},{'limit':1000}):
            with self.assertRaises(Refusal):self.inspect(**kwargs)
        with sqlite3.connect(self.path) as db:db.execute("UPDATE codex_occurrences SET line_sha='changed' WHERE occurrence_id='message'")
        with self.assertRaises(Refusal) as error:self.inspect()
        self.assertEqual(error.exception.code,'source_revision_changed')

if __name__=='__main__':unittest.main()
