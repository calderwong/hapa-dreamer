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
        self.assertEqual(a['items'][0]['family'],'antigravity');self.assertEqual(b['items'][0]['family'],'codex')
        b=d.search(f.app,'second-brain-chats','Hapa',b['next_cursor'],b['watermark'],1)
        self.assertEqual(b['items'][0]['family'],'notebooklm');self.assertIsNone(b['next_cursor'])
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

    def seed_window(self):
        with sqlite3.connect(self.path) as db:
            db.execute('DELETE FROM corpus_messages');db.execute('DELETE FROM corpus_fts')
            for n in range(1,102):
                db.execute('INSERT INTO corpus_messages VALUES(?,?,?,?,?,?,?,?,?,?,?)',(n,'m'+str(n),'rare' if n==101 else 'codex',str(n),'user','Agent' if n%2==0 else None,'declared','Model' if n%2==0 else None,str(1700000000+n),'Hapa '+str(n),'Hapa fact'))
                db.execute('INSERT INTO corpus_fts(rowid,body) VALUES(?,?)',(n,'Hapa fact'))

    def test_window_order_pages_cover_each_candidate_once_and_declare_scope(self):
        self.seed_window();before=self.app.store.verify_history();all_ids=[];after='';stamp=None
        for page_number in range(20):
            r=d.search(self.app,'turns-ledger','Hapa',after,stamp,7,filters={'sort':'newest'})
            all_ids.extend(x['id'] for x in r['items']);self.assertLessEqual(r['candidate_window']['admitted_hits'],80)
            self.assertIn('no global',r['sort'])
            if stamp:self.assertEqual(r['watermark'],stamp)
            stamp=r['watermark'];after=r['next_cursor']
            if after is None:break
        self.assertEqual(all_ids,['m'+str(n) for n in list(range(80,0,-1))+list(range(101,80,-1))])
        self.assertEqual(self.app.store.verify_history(),before)

    def test_empty_filtered_window_can_continue_to_later_native_match(self):
        self.seed_window();a=d.search(self.app,'turns-ledger','Hapa',filters={'family':'rare'})
        self.assertEqual(a['items'],[]);self.assertEqual(a['candidate_window']['admitted_hits'],80)
        self.assertIsNotNone(a['next_cursor'])
        b=d.search(self.app,'turns-ledger','Hapa',a['next_cursor'],a['watermark'],filters={'family':'rare'})
        self.assertEqual([r['id'] for r in b['items']],['m101']);self.assertIsNone(b['next_cursor'])
        self.assertEqual(b['facets']['actor'],['Agent','__unknown__'])

    def test_declared_facets_dates_unknowns_and_ties(self):
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE corpus_messages SET actor='Author',model='Model',source_time='2026-11-05T12:00:00Z' WHERE row_id IN (1,2)")
            db.execute("UPDATE corpus_messages SET source_time='2026-11-04T12:00:00' WHERE row_id=3")
        r=d.search(self.app,'turns-ledger','Hapa',filters={'actor':'Author','model':'Model','sort':'oldest','from':'2026-11-05','to':'2026-11-05'})
        self.assertEqual([x['id'] for x in r['items']],['m1','m2'])
        r=d.search(self.app,'turns-ledger','Hapa',filters={'actor':'__unknown__','sort':'newest'})
        self.assertEqual([x['id'] for x in r['items']],['m3','m4']);self.assertTrue(all(x['sort_time'] is None for x in r['items']))
        r=d.search(self.app,'turns-ledger','Hapa',filters={'date_kind':'recorded_time','from':'2020-01-01'})
        self.assertEqual(r['items'],[]);self.assertEqual(r['candidate_window']['unknown_dates_before_date_filter'],4)

    def test_window_cursor_binds_filters_generation_and_page_size(self):
        r=d.search(self.app,'turns-ledger','Hapa',limit=1,filters={'sort':'title'})
        for kwargs in [{'filters':{'sort':'oldest'},'limit':1},{'filters':{'sort':'title'},'limit':2}]:
            with self.assertRaises(Refusal):d.search(self.app,'turns-ledger','Hapa',r['next_cursor'],r['watermark'],**kwargs)
        for cursor in ['window:not-base64','window:W10=','2','window:e30=']:
            with self.assertRaises(Refusal):d.search(self.app,'turns-ledger','Hapa',cursor,r['watermark'],1,filters={'sort':'title'})
        with sqlite3.connect(self.path) as db:db.execute("UPDATE corpus_messages SET actor='Changed' WHERE row_id=1")
        with self.assertRaises(Refusal):d.search(self.app,'turns-ledger','Hapa',r['next_cursor'],r['watermark'],1,filters={'sort':'title'})
        for f in [[],{'date_kind':'invented_time'},{'from':'2026-12-01','to':'2026-01-01'},{'actor':[]},{'priority':'P0'}]:
            with self.assertRaises(Refusal):d.search(self.app,'turns-ledger',filters=f)

    def test_window_notice_collection_and_nonadvancing_native_cursor(self):
        raw=d.search(self.app,'turns-ledger','Hapa')
        hidden={'id':'held','reason':'Native rule','rule_owner':'Owner','actor':None}
        def page(*args):
            start=int(args[3] or 0)
            return {**raw,'items':[],'next_cursor':str(start+1),'visibility':{'excluded':[{**hidden,'id':'held'+str(start)}],'inspected_scope':200}}
        with patch.object(d,'_page',side_effect=page):
            r=d.search(self.app,'turns-ledger','Hapa',filters={'sort':'title'})
        self.assertEqual(len(r['visibility']['excluded']),4);self.assertEqual(r['facets']['actor'],[])
        with patch.object(d,'_page',return_value={**raw,'next_cursor':''}):
            with self.assertRaises(Refusal) as e:d.search(self.app,'turns-ledger','Hapa',filters={'sort':'title'})
        self.assertEqual(e.exception.code,'source_stalled')

    def test_changed_bounded_window_refuses_even_without_native_file_change(self):
        original=d._page
        a=d.search(self.app,'turns-ledger','Hapa',limit=1,filters={'sort':'title'})
        def shortened(*args):
            result=original(*args);result['items']=result['items'][:-1];return result
        with patch.object(d,'_page',side_effect=shortened):
            with self.assertRaises(Refusal) as e:d.search(self.app,'turns-ledger','Hapa',a['next_cursor'],a['watermark'],1,filters={'sort':'title'})
        self.assertEqual(e.exception.code,'search_changed')
