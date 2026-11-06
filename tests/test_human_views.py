import json, sqlite3, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import test_cycle as fixtures
from dreamer import cycle, ecosystem, secondbrain_chats
from dreamer.service import Dreamer
from dreamer.store import Store

class DurableWorkTests(fixtures.CycleTests):
    # Only the new contract is exercised here; the inherited suite is run separately.
    def test_no_task_expiry_and_explicit_legacy_continuation(self):
        payload={'purpose':'Keep useful work open','sources':['intent'],'stages':[{'step':11,'action':'dashboard'}]}
        rid=cycle.prepare(self.app,payload,'durable-open-prepare')['run_id']
        self.assertIsNone(self.app.run(rid)['manifest']['deadline'])
        with patch('dreamer.cycle.time.time',return_value=2200000000):
            result=cycle.advance(self.app,{'run_id':rid},'durable-open-advance')
        self.assertEqual(result['state'],'completed_for_scope')
        old=self.prepare([{'step':11,'action':'dashboard'}],'legacy-cycle-prepare')
        previous=self.app.run(old)['manifest']['deadline']
        with sqlite3.connect(self.app.store.path) as db:db.execute("UPDATE runs SET status='deadline_expired' WHERE id=?",(old,));db.commit()
        cycle.control(self.app,{'run_id':old,'action':'keep_open'},'legacy-keep-open')
        r=self.app.run(old);self.assertEqual(r['manifest']['original_deadline'],previous);self.assertIsNone(r['manifest']['deadline'])
        self.assertEqual(cycle.advance(self.app,{'run_id':old},'legacy-finish')['state'],'completed_for_scope')

class PortfolioTests(unittest.TestCase):
    def test_all_live_boards_missing_log_and_content_search(self):
        with tempfile.TemporaryDirectory(prefix='dreamer-human-') as tmp:
            root=Path(tmp);owner=root/'owner';(owner/'config/projects').mkdir(parents=True)
            for name in ['one','two','missing']:(owner/'config/projects'/f'{name}.json').write_text(json.dumps({'id':name,'name':name}))
            for name in ['one','two','unregistered']:
                log=owner/'data'/name/'events.ndjson';log.parent.mkdir(parents=True)
                log.write_text(json.dumps({'type':'task_created','task_id':'same-id','ts':'2026-11-06T00:00:00Z','payload':{'title':'Task '+name,'description':'meaningful body','column':'ready'}})+'\n')
            data=root/'data';Store(data).initialize();(data/'sources.json').write_text(json.dumps({'board:one':{'kind':'board','path':str(owner/'data/one/events.ndjson')}}))
            r=ecosystem.portfolio(Dreamer(data),query='meaningful')
            self.assertEqual(r['matching'],3);self.assertEqual(len(r['boards']),4);self.assertEqual(sum(b['state']=='no_live_log' for b in r['boards']),1)
            self.assertEqual(len({t['project_id'] for t in r['items']}),3)
            self.assertEqual(r['history'],[{'day':'2026-11-05','created':3}])

class SearchTests(unittest.TestCase):
    def test_full_message_body_and_knowledge_text(self):
        with tempfile.TemporaryDirectory(prefix='dreamer-human-search-') as tmp:
            root=Path(tmp);native=root/'native.sqlite';data=root/'data';Store(data).initialize()
            with sqlite3.connect(native) as db:
                db.executescript('CREATE TABLE ai_chat_messages(message_id TEXT,thread_id TEXT,platform TEXT,role TEXT,content_text TEXT); CREATE TABLE ai_chat_threads(thread_id TEXT,title TEXT); CREATE VIRTUAL TABLE article_fts USING fts5(article_id UNINDEXED,title,summary,body_md);')
                db.execute('INSERT INTO ai_chat_threads VALUES(?,?)',('t','Unrelated title'))
                db.executemany('INSERT INTO ai_chat_messages VALUES(?,?,?,?,?)',[(str(i),'t','hermes','assistant','Unique deep content' if i==2001 else 'Other words') for i in range(2002)])
                db.execute('INSERT INTO article_fts VALUES(?,?,?,?)',('a','Other title','Other summary','Unique deep content'))
                db.execute('CREATE TABLE wiki_articles(article_id TEXT,title TEXT,summary TEXT,body_md TEXT)')
                db.execute('INSERT INTO wiki_articles VALUES(?,?,?,?)',('a','Other title','Other summary','a'*60000+'End of complete article'))
            st=native.stat();(data/'sources.json').write_text(json.dumps({'second-brain-chats':{'kind':'secondbrain_chats','path':str(native),'identity':[st.st_dev,st.st_ino]}}));app=Dreamer(data)
            page=secondbrain_chats.content_search(app.sources,'Unique',group='messages');self.assertEqual(page['items'],[]);self.assertEqual(page['next_cursor'],2000)
            tail=secondbrain_chats.content_search(app.sources,'Unique',after=page['next_cursor'],group='messages');self.assertEqual(len(tail['items']),1);self.assertIsNone(tail['next_cursor']);self.assertIn('deep content',tail['items'][0]['excerpt'])
            self.assertEqual(secondbrain_chats.content_search(app.sources,'Unique',group='articles')['items'][0]['id'],'a')
            read=secondbrain_chats.content_read(app.sources,'articles','a');self.assertEqual(read['next_offset'],60000)
            tail=secondbrain_chats.content_read(app.sources,'articles','a',read['next_offset']);self.assertEqual(tail['text'],'End of complete article');self.assertIsNone(tail['next_offset'])


def load_tests(loader,tests,pattern):
    suite=unittest.TestSuite()
    suite.addTest(DurableWorkTests('test_no_task_expiry_and_explicit_legacy_continuation'))
    suite.addTests(loader.loadTestsFromTestCase(PortfolioTests));suite.addTests(loader.loadTestsFromTestCase(SearchTests))
    return suite
