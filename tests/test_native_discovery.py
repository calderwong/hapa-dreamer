"""Federation preserves native identity, page consistency and source gaps."""
import json,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from dreamer import native_discovery as d
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal
import test_media,test_secondbrain_chats

class NativeDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='dreamer-native-discovery-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.path=self.root/'ledger.sqlite';self.data=self.root/'data'
        with sqlite3.connect(self.path) as db:
            db.executescript('CREATE TABLE corpus_messages(row_id INTEGER PRIMARY KEY,message_id TEXT,source TEXT,native_id TEXT,role TEXT,actor TEXT,attribution TEXT,model TEXT,source_time TEXT,title TEXT,body TEXT); CREATE VIRTUAL TABLE corpus_fts USING fts5(body);')
            for n in range(1,5):
                db.execute('INSERT INTO corpus_messages VALUES(?,?,?,?,?,?,?,?,?,?,?)',(n,'m'+str(n),'codex',str(n),'user',None,'unknown',None,None,'Dreamer source','literal Hapa fact '+str(n)))
                db.execute('INSERT INTO corpus_fts(rowid,body) VALUES(?,?)',(n,'literal Hapa fact '+str(n)))
        Store(self.data).initialize();(self.data/'sources.json').write_text(json.dumps({'turns-ledger':{'kind':'ledger','path':str(self.path)}}));self.app=Dreamer(self.data)
    def test_native_pages_identity_unknowns_and_read_only(self):
        before=self.path.read_bytes();history=self.app.store.verify_history()
        a=d.search(self.app,'turns-ledger','Hapa',limit=2);b=d.search(self.app,'turns-ledger','Hapa',a['next_cursor'],a['watermark'],2)
        self.assertEqual([x['id'] for x in a['items']+b['items']],['m1','m2','m3','m4']);self.assertIsNone(b['next_cursor'])
        self.assertIsNone(a['items'][0]['source_time']);self.assertIsNone(a['items'][0]['actor'])
        self.assertEqual(before,self.path.read_bytes());self.assertEqual(history,self.app.store.verify_history())
    def test_changed_index_or_query_refuses_continuation(self):
        a=d.search(self.app,'turns-ledger','Hapa',limit=2)
        with self.assertRaises(Refusal):d.search(self.app,'turns-ledger','other',a['next_cursor'],a['watermark'],2)
        with sqlite3.connect(self.path) as db:db.execute("UPDATE corpus_messages SET title='Later' WHERE row_id=1")
        with self.assertRaises(Refusal) as e:d.search(self.app,'turns-ledger','Hapa',a['next_cursor'],a['watermark'],2)
        self.assertEqual(e.exception.code,'source_changed');self.assertEqual(d.search(self.app,'turns-ledger','Hapa')['items'][0]['title'],'Later')
    def test_concurrent_change_discards_page(self):
        original=self.app.sources.ledger_search
        def changed(*args):
            r=original(*args)
            with sqlite3.connect(self.path) as db:db.execute("UPDATE corpus_messages SET title='During read' WHERE row_id=1")
            return r
        with patch.object(self.app.sources,'ledger_search',side_effect=changed):
            with self.assertRaises(Refusal) as e:d.search(self.app,'turns-ledger','Hapa')
        self.assertEqual(e.exception.code,'source_changed')
    def test_invalid_scope_missing_source_and_empty_matches_differ(self):
        for args in [('unknown',),('turns-ledger','Hapa','2'),('turns-ledger','Hapa','-1'),('turns-ledger','x'*201)]:
            with self.assertRaises(Refusal):d.search(self.app,*args)
        with self.assertRaises(Refusal) as e:d.search(self.app,'photos-catalog','Hapa')
        self.assertEqual(e.exception.code,'source_unavailable');self.assertEqual(d.search(self.app,'turns-ledger','nonexistent')['items'],[])
    def test_media_filter_and_no_capture_time_invention(self):
        f=test_media.MediaTests();f.setUp();self.addCleanup(f.doCleanups)
        r=d.search(f.app,'photos-catalog','useful',media_kind='video')
        self.assertEqual([i['id'] for i in r['items']],['o3']);self.assertEqual(r['items'][0]['revision'],'same-content')
        self.assertIsNone(r['items'][0]['source_time']);self.assertIn('current search projection',r['sort'])
        with self.assertRaises(Refusal):d.search(f.app,'photos-catalog','ab')
    def test_captured_title_families_and_stable_pages(self):
        f=test_secondbrain_chats.ChatReaderTests();f.setUp();self.addCleanup(f.doCleanups)
        a=d.search(f.app,'second-brain-chats','Hapa',limit=1);b=d.search(f.app,'second-brain-chats','Hapa',a['next_cursor'],a['watermark'],1)
        self.assertEqual(a['items'][0]['family'],'antigravity');self.assertEqual(b['items'][0]['family'],'notebooklm');self.assertIsNone(b['next_cursor'])
        self.assertIn('not message content',a['mode']);self.assertIsNone(b['items'][0]['source_time'])
    def test_library_exclusion_and_changed_policy(self):
        p=self.root/'withholds.json';p.write_text(json.dumps({'interpretation_refs':{'chapter:1':'owner reason'}}))
        self.app.sources.config['turns-library']={'kind':'volume_campaign','path':str(self.path),'withholds_path':str(p)}
        page={'items':[{'edition_ref':'held','restricted':True}],'next_cursor':2,'watermark':4,'scanned_entries':2,'visibility':{'excluded':[{'edition_ref':'held','rule':'volume_dependency_guard','reason':'cited interpretation flagged'}]},'search_scope':'bounded catalog','sort':'native catalog','trust':'provisional'}
        with patch.object(d.library,'catalog',return_value=page):
            r=d.search(self.app,'turns-library');self.assertEqual(r['items'],[]);self.assertEqual(r['next_cursor'],'2')
            e=r['visibility']['excluded'][0];self.assertEqual(e['rule_owner'],'Dreamer reader policy');self.assertEqual(e['edition_ref'],'held');self.assertIsNone(e['actor'])
            p.write_text(json.dumps({'interpretation_refs':{}}))
            with self.assertRaises(Refusal):d.search(self.app,'turns-library','',r['next_cursor'],r['watermark'])
