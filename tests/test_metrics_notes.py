import json,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from dreamer.metrics_notes import append_apple_notes
from dreamer.store import Refusal


class NotesMetricsTests(unittest.TestCase):
    def test_current_native_search_not_export_count_and_no_content_projection(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp).resolve()/'notes.db'
            with sqlite3.connect(p) as db:
                db.executescript('''CREATE TABLE sources(id,current_revision,last_seen);
                    CREATE TABLE revisions(source_id,id,metadata_json,title,text);
                    CREATE TABLE source_fts(source_id,title,text);
                    CREATE TABLE runs(id,started_at,ended_at,status,report_json);''')
                for i in ('one','two'):
                    db.execute('INSERT INTO sources VALUES(?,?,?)',(i,'r'+i,'date'))
                    db.execute('INSERT INTO revisions VALUES(?,?,?,?,?)',(i,'r'+i,json.dumps({'bodies':{'body.html':'hash'} if i=='one' else {},'assets':[{'status':'saved'},{'status':'unavailable'}]}),'Private title','Private text'))
                db.executemany('INSERT INTO source_fts VALUES(?,?,?)',[('one','Private title','Private text'),('two','Private title','OLD text')])
                db.execute('INSERT INTO runs VALUES(?,?,?,?,?)',('capture','start',None,'rich_text_capture_running',json.dumps({'selected':2,'remaining':1,'counts':{'html_saved_externally':1},'secret':'Private run text'})))
            r=dict(known=5,indexed=5,analyzed=2,analysis_basis='Explicit agent notes.')
            with patch('dreamer.metrics_notes.config',return_value={'apple_notes':{'path':str(p),'identity':[p.stat().st_dev,p.stat().st_ino]}}):append_apple_notes(None,r)
            self.assertEqual((r['known'],r['indexed'],r['analyzed']),(7,6,2))
            apple=r['note_collections'][1]
            self.assertEqual(apple['current_html_saved'],1);self.assertIsNone(apple['analyzed']);self.assertIsNone(apple['dreamed'])
            self.assertEqual(r['analysis_unmeasured'],2);self.assertEqual(r['note_capture_runs'][0]['html_saved_externally'],1)
            self.assertNotIn('Private',json.dumps(r))
            with patch('dreamer.metrics_notes.config',return_value={'apple_notes':{'path':str(p),'identity':[0,0]}}):
                with self.assertRaises(Refusal):append_apple_notes(None,r)

    def test_missing_registration_stays_explicit(self):
        r=dict(known=5,indexed=5,analyzed=2,analysis_basis='Explicit agent notes.')
        with patch('dreamer.metrics_notes.config',return_value={}):append_apple_notes(None,r)
        self.assertEqual(r['known'],5);self.assertIn('not registered',r['notes_inventory_gap'])


if __name__=='__main__':unittest.main()
