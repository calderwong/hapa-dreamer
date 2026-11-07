import json
from pathlib import Path
import tempfile
import sqlite3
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
    def test_protocols_and_documentation_have_independent_sources(self):
        from dreamer.metrics_files import collect,write_state
        source=self.root/'brain.sqlite'
        with sqlite3.connect(source) as db:
            db.execute('CREATE TABLE wiki_articles(slug,title,updated_at,article_type,summary,body_md,related_json)')
            db.executemany('INSERT INTO wiki_articles VALUES(?,?,?,?,?,?,?)',[('guide','Guide','today','protocol','','A guide about useful work.','{}'),('other','Other','today','note','','','{}')])
        write_state(self.app,'nodes',{'items':[{'id':'/one','name':'One','documents':3,'document_words':20,'state':'measured'},{'id':'/two','name':'Two','state':'queued'}]})
        with patch('dreamer.protocol_guide.path',return_value=source):protocols=collect(self.app,'protocols')
        with patch('dreamer.metrics_files.dbread',side_effect=AssertionError('Documentation must not read Second Brain')):docs=collect(self.app,'documentation')
        self.assertEqual([(m['key'],m['value']) for m in protocols['metrics']],[('count',1)])
        self.assertEqual([(m['key'],m['value']) for m in docs['metrics']],[('files',3),('words',20)])
        self.assertEqual(docs['items'][1]['documents'],None)
        self.assertEqual(docs['coverage']['measured_roots'],1)
        self.assertTrue(docs['coverage']['scan_in_progress'])

    def test_split_preserves_old_dated_totals_without_rewriting_history(self):
        old=metrics.result([metrics.metric('count','Protocols',2),metrics.metric('files','Documentation files',7),metrics.metric('words','Documentation words',80)],[],legacy_history=[{'day':'2020-01-01','documentation_files':4}])
        with patch.object(metrics,'now',return_value='2026-11-06T18:00:00+00:00'):metrics.save(self.app,'protocols',old)
        with patch.object(metrics,'now',return_value='2026-11-07T18:00:00+00:00'):
            metrics.save(self.app,'protocols',metrics.result([metrics.metric('count','Indexed protocol articles',3)]))
            metrics.save(self.app,'documentation',metrics.result([metrics.metric('files','Documentation files',9),metrics.metric('words','Documentation words',100)],definition_version='documentation-footprint-v1'))
        p=metrics.get(self.app,'protocols')['groups'][0];d=metrics.get(self.app,'documentation')['groups'][0]
        self.assertEqual(p['label'],'Protocols');self.assertEqual(d['label'],'Documentation')
        self.assertEqual(p['source_history'],[{'day':'2026-11-06','count':2},{'day':'2026-11-07','count':3}])
        self.assertEqual(d['source_history'],[{'day':'2026-11-06','files':7,'words':80},{'day':'2026-11-07','files':9,'words':100}])
        with self.app.store.connect() as db:
            saved=json.loads(db.execute("select data from metric_days where name='protocols' and day='2026-11-06'").fetchone()[0])
        self.assertEqual(len(saved['metrics']),3)

    def test_new_group_registration_preserves_pause(self):
        with self.app.store.connect(write=True) as db:db.execute("DELETE FROM metric_current WHERE name='documentation'")
        metrics.enable(self.app,False)
        with self.app.store.connect(write=True) as db:db.execute("DELETE FROM metric_current WHERE name='documentation'")
        observer=metrics.Observer(self.app);observer.poll()
        with self.app.store.connect() as db:self.assertIsNone(db.execute("SELECT name FROM metric_current WHERE name='documentation'").fetchone())
        with self.app.store.connect(write=True) as db:db.execute("UPDATE meta SET value='1' WHERE key='metrics_enabled'")
        observer.next_poll=0
        with patch.object(metrics,'collect'):observer.poll()
        with self.app.store.connect() as db:self.assertIsNotNone(db.execute("SELECT name FROM metric_current WHERE name='documentation'").fetchone())

    def test_pacific_day(self):self.assertEqual(metrics.day('2026-11-06T01:00:00Z'),'2026-11-05')

    def test_turn_activity_uses_human_message_not_conversation_or_reading_date(self):
        source=self.root/'ledger.sqlite'
        with sqlite3.connect(source) as db:
            db.executescript('''
              CREATE TABLE reading_editions(edition,created_at);
              CREATE TABLE reading_units(edition,ordinal,kind_ordinal,title,source,source_time,kind);
              CREATE TABLE reading_members(edition,unit_ordinal,message_id,position);
              CREATE TABLE corpus_messages(message_id,role,source_time,body,attribution);
              CREATE TABLE corpus_text_weights(message_id,words);
              INSERT INTO reading_editions VALUES('r','2026-11-06T20:00:00Z');
              INSERT INTO reading_units VALUES('r',1,1,'a','test','2026-09-01T12:00:00Z','T');
              INSERT INTO reading_units VALUES('r',2,2,'b','test','2026-09-01T12:00:00Z','T');
              INSERT INTO reading_units VALUES('r',3,3,'c','test','2026-09-01T12:00:00Z','T'),('r',4,4,'d','test','2026-09-01T12:00:00Z','T');
              INSERT INTO reading_members VALUES('r',1,'u',1),('r',1,'a',2),('r',2,'u2',1),('r',3,'bot',1),('r',4,'context',1);
              INSERT INTO corpus_messages VALUES('bot','user','2026-11-05T23:00:00Z','<heartbeat> automatic status request','user_role_origin_unresolved'),('context','user','2026-11-05T23:00:00Z','<environment_context> machine context','user_role_origin_unresolved');
              INSERT INTO corpus_messages VALUES('u','user','2026-11-05T23:00:00Z','two words','operator_attested_human_side'),('a','assistant','2026-11-06T20:00:00Z','three reply words','native_role'),('u2','user',NULL,'undated words','user_role_origin_unresolved');
            ''')
        with patch('dreamer.metrics_turns.path',return_value=source):value=metrics.turns(self.app)
        self.assertEqual(len(value['activity']),1)
        row=value['activity'][0]
        self.assertEqual((row['day'],row['human_turns'],row['conversation_input_words'],row['conversation_ai_words']),('2026-11-05',1,2,3))
        self.assertEqual((row['all_turns'],row['human_turns'],row['automation_turns'],row['context_turns']),(3,1,1,1))
        self.assertEqual(len(value['items']),4)
        self.assertEqual(value['coverage']['undated'],1)
        self.assertEqual(value['metrics'][0]['value'],2)

    def test_input_origin_keeps_uncertainty_and_machine_inputs_separate(self):
        from dreamer.metrics_turns import attribution
        cases=[('Hermes','user_role_origin_unresolved','work kanban task t_1fdec1ea','automation'),
               ('Hermes','user_role_origin_unresolved','work kanban task t_different','unresolved'),
               ('Codex','user_role_origin_unresolved','<heartbeat>status</heartbeat>','automation'),
               ('Codex','user_role_origin_unresolved','Automation: Daily work\nAutomation ID: daily','automation'),
               ('Codex','user_role_origin_unresolved','<goal_context>Continue','automation'),
               ('Codex','user_role_origin_unresolved','  <in-app-browser-context source="ambient-ui-state">','context'),
               ('Codex','user_role_origin_unresolved','Can you fix this?','unresolved'),
               ('OpenAI','operator_attested_human_side','Can you fix this?','human')]
        for source,native,body,expected in cases:
            with self.subTest(body=body):self.assertEqual(attribution(source,native,body)[0],expected)

    def test_chapter_source_history_is_native_editions_not_today_inspection(self):
        source=self.root/'ledger.sqlite'
        with sqlite3.connect(source) as db:
            db.execute('CREATE TABLE semantic_editions(seq INTEGER,edition,recorded_at,document_json)')
            for seq,stamp,n in [(1,'2026-09-27T10:00:00Z',1),(2,'2026-09-28T00:00:00Z',2),(3,'2026-09-28T10:00:00Z',3)]:
                chapters=[{'name':'Chapter','summary':'two words','first_turn':1,'last_turn':2}]*n
                db.execute('INSERT INTO semantic_editions VALUES(?,?,?,?)',(seq,str(seq),stamp,json.dumps({'chapters':chapters})))
        with patch('dreamer.metrics_chronology.path',return_value=source),patch('dreamer.metrics_history.path',return_value=source):value=metrics.chapters(self.app)
        with patch.object(metrics,'now',return_value='2026-11-06T20:00:00Z'):metrics.save(self.app,'chapters',value)
        group=metrics.get(self.app,'chapters')['groups'][0]
        self.assertEqual([(r['day'],r['count'],r['words']) for r in group['source_history']],[('2026-09-27',2,4),('2026-09-28',3,6)])
        self.assertEqual(group['history'][0]['day'],'2026-11-06')
        self.assertEqual(group['activity'],[])
        # Immutable edition aggregates are reused on the next source check.
        with patch('dreamer.metrics_chronology.path',return_value=source),patch('dreamer.metrics_history.path',return_value=source):again=metrics.chapters(self.app)
        self.assertEqual(again['source_history'],value['source_history'])

if __name__=='__main__':unittest.main()
