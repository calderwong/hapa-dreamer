import hashlib,json,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from dreamer.service import Dreamer
from dreamer import metrics
from dreamer.metrics_chronology import chapters,volumes

ED='reading:'+'a'*32
NEW='reading:'+'b'*32

def ptr(n,kind='T'):return f'HTLN1/{ED}/{kind}{n:07d}'

class ChronologyTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.ledger=self.root/'ledger.sqlite';self.queue=self.root/'queue.sqlite'
        with sqlite3.connect(self.ledger) as db:
            db.executescript('''CREATE TABLE semantic_editions(seq,edition,recorded_at,document_json);
              CREATE TABLE reading_units(edition,ordinal,kind_ordinal,kind,source);
              CREATE TABLE reading_members(edition,unit_ordinal,message_id,position);
              CREATE TABLE corpus_messages(message_id,role,source_time,attribution,body);''')
            for n,stamp in enumerate(['2026-05-04T20:00:00Z','2026-05-05T20:00:00Z','2026-05-12T20:00:00Z',None],1):
                db.execute('INSERT INTO reading_units VALUES(?,?,?,?,?)',(ED,n,n,'T','OpenAI'))
                db.execute('INSERT INTO reading_members VALUES(?,?,?,?)',(ED,n,str(n),1))
                db.execute('INSERT INTO corpus_messages VALUES(?,?,?,?,?)',(str(n),'user',stamp,'operator_attested_human_side','Human input'))
            db.execute('INSERT INTO reading_units VALUES(?,?,?,?,?)',(NEW,1,1,'T','OpenAI'))
            db.execute('INSERT INTO reading_members VALUES(?,?,?,?)',(NEW,1,'new',1))
            db.execute('INSERT INTO corpus_messages VALUES(?,?,?,?,?)',('new','user','2026-11-06T20:00:00Z','operator_attested_human_side','Different Turn'))
            db.execute('INSERT INTO semantic_editions VALUES(?,?,?,?)',(1,'semantic:one','2026-09-28T00:00:00Z',json.dumps({'reading_edition':ED,'chapters':[{'summary':'two words','first_turn':1,'last_turn':2},{'summary':'two words','first_turn':2,'last_turn':4}]})))
        source={'chapters':[{'chapter_ref':'a','pointers':[ptr(1),ptr(2)]},{'chapter_ref':'b','pointers':[ptr(2),ptr(3),ptr(4),ptr(1,'E')]}]}
        packet=self.root/'packet.json';packet.write_text(json.dumps(source));sha=hashlib.sha256(packet.read_bytes()).hexdigest()
        entry={'packet_path':str(packet),'sha256':sha,'chapter_count':2,'packet_budget':100000}
        publication={'packet_sha256':sha,'volumes':[{'edition_ref':'v1','chapter_refs':['a','b'],'summary':'two words'},{'edition_ref':'v2','chapter_refs':['b'],'summary':'two words'}]}
        with sqlite3.connect(self.queue) as db:
            db.execute('CREATE TABLE batches(batch_id,ordinal,saved_at,entry,claim_entry,result,status)')
            db.execute('INSERT INTO batches VALUES(?,?,?,?,?,?,?)',('batch',0,'2026-10-04T20:00:00Z',json.dumps(entry),None,json.dumps(publication),'saved'))
        self.app=Dreamer(self.root/'control');self.app.store.initialize();metrics.enable(self.app)
        self.app.sources.config={'turns-ledger':{'path':str(self.ledger)},'turns-library':{'kind':'volume_campaign','path':str(self.queue),'packet_roots':[str(self.root)]}}
    def tearDown(self):self.tmp.cleanup()
    def test_chapters_use_pinned_turn_dates_and_deduplicate_period_memberships(self):
        v=chapters(self.app)
        self.assertEqual([r['day'] for r in v['content_history']['day']],['2026-05-04','2026-05-05','2026-05-12'])
        week=v['content_history']['week'][0]
        self.assertEqual((week['count'],week['turns'],week['words']),(2,2,4))
        self.assertEqual(v['items'][1]['undated_turns'],1)
        self.assertEqual(v['items'][1]['turn_end'],'2026-05-12')
        self.assertEqual(v['source_history'][0]['day'],'2026-09-27')
        self.assertNotIn('2026-11-06',[r['day'] for r in v['content_history']['day']])
    def test_volumes_resolve_packet_links_preserve_saved_date_and_cache(self):
        v=volumes(self.app);first=v['items'][0]
        self.assertEqual((first['turn_start'],first['turn_end'],first['turns'],first['undated_turns'],first['execution_units']),('2026-05-04','2026-05-12',4,1,1))
        self.assertEqual(v['activity'][0]['day'],'2026-10-04')
        self.assertEqual(v['content_history']['month'][0]['count'],2)
        self.assertEqual(v['content_history']['month'][0]['turns'],3)
        self.assertEqual(v['content_history']['week'][0]['count'],2)
        metrics.save(self.app,'volumes',v)
        with patch('dreamer.metrics_chronology.packet',side_effect=AssertionError('Immutable packets reread')):
            self.assertEqual(volumes(self.app),v)
    def test_missing_links_remain_unresolved_without_save_date_fallback(self):
        with sqlite3.connect(self.ledger) as db:
            db.execute('DELETE FROM reading_units WHERE edition=?',(ED,))
        v=chapters(self.app)
        self.assertEqual(v['content_history']['day'],[])
        self.assertEqual(v['chronology_coverage']['missing_turn_links'],5)
        self.assertTrue(all(i['turn_start'] is None for i in v['items']))
        self.assertEqual(v['source_history'][0]['day'],'2026-09-27')

if __name__=='__main__':unittest.main()
