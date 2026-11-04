"""Bounded, synthetic exact-source fixtures; no child process or native write."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from dreamer import reading
from dreamer.sources import Sources
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal


class ReadingTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-reading-');self.root=Path(self.tmp.name)
        self.path=self.root/'ledger.sqlite';db=sqlite3.connect(self.path)
        db.executescript('''
        CREATE TABLE corpus_messages(row_id INTEGER PRIMARY KEY,message_id TEXT,source TEXT,source_key TEXT,native_id TEXT,role TEXT,actor TEXT,attribution TEXT,model TEXT,source_time TEXT,title TEXT,body TEXT,evidence_json TEXT,recorded_at TEXT);
        CREATE TABLE corpus_placements(message_id TEXT,conversation_key TEXT,edition TEXT,ordinal INTEGER,parent_native_id TEXT,current_path INTEGER);
        CREATE TABLE reading_editions(edition TEXT,created_at TEXT,policy TEXT,source_watermark TEXT,manifest_sha TEXT,conversations INTEGER,messages INTEGER,turns INTEGER,segments INTEGER,actor_ref TEXT);
        CREATE TABLE reading_units(edition TEXT,ordinal INTEGER,kind TEXT,kind_ordinal INTEGER,source TEXT,conversation TEXT,source_edition TEXT,title TEXT,source_time TEXT,time_basis TEXT,pilot_ref TEXT,attribution TEXT,pairing TEXT,message_count INTEGER,characters INTEGER);
        CREATE TABLE reading_members(edition TEXT,unit_ordinal INTEGER,position INTEGER,message_id TEXT,source_ordinal INTEGER);
        ''')
        self.text='🌙'*12000+'Selected second page: preserve branch uncertainty.'
        for n,(role,body) in enumerate([('user',self.text),('tool','An execution result.'),('unknown','Origin unresolved.')],1):
            db.execute('INSERT INTO corpus_messages VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(n,f'm{n}','Codex','source-key',f'n{n}',role,None,'unknown',None,None,'A 100% literal_title',body,'{}','2026-01-01'))
            db.execute('INSERT INTO corpus_placements VALUES(?,?,?,?,?,?)',(f'm{n}','conv','capture-1',n,'parent',0 if n==3 else 1))
        db.execute('INSERT INTO corpus_placements VALUES(?,?,?,?,?,?)',('m1','alternate','capture-2',1,None,0))
        db.execute('INSERT INTO reading_editions VALUES(?,?,?,?,?,?,?,?,?,?)',('reading:fixture','2026-01-01','p','w','h',1,3,1,1,'fixture'))
        for n,kind in [(1,'T'),(2,'E')]:
            db.execute('INSERT INTO reading_units VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',('reading:fixture',n,kind,1,'Codex','conv','capture-1','A 100% literal_title',None,'unknown',None,'unresolved','provisional',3,len(self.text)))
            for pos in range(1,4):db.execute('INSERT INTO reading_members VALUES(?,?,?,?,?)',('reading:fixture',n,pos,f'm{pos}',pos))
        db.commit();db.close();self.config={'turns-ledger':{'kind':'ledger','path':str(self.path)}};self.sources=Sources(self.config)
    def tearDown(self):self.tmp.cleanup()
    def test_unicode_page_and_selected_branch_context_are_read_only(self):
        before=hashlib.sha256(self.path.read_bytes()).hexdigest()
        r=reading.message(self.sources,'turns-ledger','m1',12000,12000,'conv','capture-1')
        self.assertEqual(r['text'],self.text[12000:]);self.assertEqual(r['previous_offset'],0);self.assertIsNone(r['next_offset'])
        self.assertEqual([m['role'] for m in r['context']],['user','tool','unknown'])
        self.assertEqual(r['context'][-1]['current_path'],0);self.assertEqual(len(r['placements']),2)
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(),before)
        with self.assertRaises(Refusal):reading.message(self.sources,'turns-ledger','m1',0,12000,'conv','wrong')
    def test_selected_passage_pins_and_expands_exact_offset(self):
        data=self.root/'data';Store(data).initialize();(data/'sources.json').write_text(json.dumps(self.config));app=Dreamer(data)
        payload={'source_id':'turns-ledger','native_id':'m1','offset':12000,'conversation':'conv','edition':'capture-1'}
        result=app.pin_message(payload,'pin-second-page');ev=app.evidence_detail(result['id'])
        self.assertEqual(ev['excerpt'],self.text[12000:]);self.assertEqual(ev['locator']['selector']['start'],12000)
        self.assertEqual(app.expand_evidence(ev['id'],12000)['text'],ev['excerpt'])
        self.assertEqual(app.pin_message(payload,'pin-second-page'),result)
        db=sqlite3.connect(self.path);db.execute('UPDATE corpus_messages SET body=? WHERE message_id=?',('changed','m1'));db.commit();db.close()
        with self.assertRaises(Refusal):app.expand_evidence(ev['id'])
    def test_native_edition_paging_freezes_membership_and_literal_filters(self):
        r=reading.units(self.sources,'turns-ledger',query='100% literal_',limit=1)
        self.assertEqual(len(r['items']),1);self.assertEqual(r['next_cursor'],1)
        self.assertEqual(r['items'][0]['pointer'],'HTLN1/reading:fixture/T0000001')
        db=sqlite3.connect(self.path);db.execute('INSERT INTO reading_editions VALUES(?,?,?,?,?,?,?,?,?,?)',('reading:new','2026-02-01','p','w2','h2',0,0,0,0,'fixture'));db.commit();db.close()
        next_page=reading.units(self.sources,'turns-ledger',edition=r['edition']['edition'],after=r['next_cursor'])
        self.assertEqual(next_page['items'][0]['kind'],'E')
        members=reading.unit(self.sources,'turns-ledger','reading:fixture',1,limit=2)
        self.assertEqual([m['position'] for m in members['members']],[1,2]);self.assertEqual(members['next_cursor'],2)
        self.assertEqual(reading.unit(self.sources,'turns-ledger','reading:fixture',1,after=2)['members'][0]['role'],'unknown')
        self.assertEqual(reading.editions(self.sources,'turns-ledger',limit=1)['next_cursor'],1)
    def test_document_pages_refuse_changed_digest_or_registered_route(self):
        p=self.root/'source.md';body='🌙'*12000+'Final source paragraph';p.write_text(body)
        src=Sources({'doc':{'kind':'document','path':str(p)}});ev=src.inspect('doc')['records'][0]
        self.assertEqual(reading.expand(src,ev,12000)['text'],'Final source paragraph')
        p.write_text(body+' edited')
        with self.assertRaises(Refusal) as error:reading.expand(src,ev)
        self.assertEqual(error.exception.code,'source_revision_changed')
        other=self.root/'other.md';other.write_text(body);src.config['doc']['path']=str(other)
        with self.assertRaises(Refusal) as error:reading.expand(src,ev)
        self.assertEqual(error.exception.code,'source_route_changed')
    def test_old_board_prefix_remains_exact_after_append_and_refuses_rewrite(self):
        p=self.root/'events.ndjson';event={'type':'task_created','task_id':'one','payload':{'title':'Original task','column':'backlog'}}
        p.write_text(json.dumps(event)+'\n');src=Sources({'board':{'kind':'board','path':str(p)}});ev=src.inspect('board')['records'][0]
        with p.open('a') as f:f.write(json.dumps({'type':'task_moved','task_id':'one','payload':{'to':'done'}})+'\n')
        self.assertEqual(json.loads(reading.expand(src,ev)['text'])['column'],'backlog')
        p.write_text(p.read_text().replace('Original','Modified'))
        with self.assertRaises(Refusal) as error:reading.expand(src,ev)
        self.assertEqual(error.exception.code,'source_revision_changed')
    def test_media_expansion_does_not_expose_unselected_configuration(self):
        p=self.root/'status.json';p.write_text(json.dumps({'state':'needs_review','counts':{'pending':5},'secret':'fixture-credential','cycle':{'id':'one','state':'paused','token':'fixture-private'}}))
        src=Sources({'media':{'kind':'media_status','path':str(p)}});ev=src.inspect('media')['records'][0]
        result=reading.expand(src,ev)
        self.assertNotIn('fixture-',result['text']);self.assertIn('paused',result['text'])
    def test_schema_drift_and_invalid_bounds_fail_explicitly(self):
        with self.assertRaises(Refusal):reading.page('text',-1)
        with self.assertRaises(Refusal):reading.page('text',0,12001)
        db=sqlite3.connect(self.path);db.execute('DROP TABLE reading_members');db.commit();db.close()
        with self.assertRaises(Refusal) as error:reading.unit(self.sources,'turns-ledger','reading:fixture',1)
        self.assertEqual(error.exception.code,'source_schema_changed')


if __name__=='__main__':unittest.main()
