import json, sqlite3, tempfile, unittest
from pathlib import Path
from dreamer import apple_notes
from dreamer.service import Dreamer
from dreamer.store import Store, Refusal


class AppleNotesReaderTests(unittest.TestCase):
    def test_saved_text_reaches_authoring_without_html_recopy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();native=root/'notes.db';data=root/'app'
            with sqlite3.connect(native) as db:
                db.executescript('CREATE TABLE sources(id,current_revision);CREATE TABLE revisions(id,source_id,title,text,metadata_json);')
                meta=json.dumps({'source':{'locked':False,'modified_at':'2026-11-30'},'bodies':{'body.txt':'text-hash'}})
                db.execute('INSERT INTO sources VALUES(?,?)',('note-a','revision-a'))
                db.execute('INSERT INTO revisions VALUES(?,?,?,?,?)',('revision-a','note-a','A useful Note','First page. Second page.',meta))
                db.execute('INSERT INTO sources VALUES(?,?)',('note-b','revision-b'))
                db.execute('INSERT INTO revisions VALUES(?,?,?,?,?)',('revision-b','note-b','Locked Note','secret',json.dumps({'source':{'locked':True}})))
            Store(data).initialize()
            cfg={'apple-notes':{'kind':'apple_notes','path':str(native),'identity':[native.stat().st_dev,native.stat().st_ino]}}
            (data/'sources.json').write_text(json.dumps(cfg));app=Dreamer(data)
            self.assertEqual([r['id'] for r in apple_notes.search(app.sources)['items']],['note-a'])
            with self.assertRaises(Refusal):apple_notes.read(app.sources,'note-b')
            r=apple_notes.read(app.sources,'note-a',limit=12)
            self.assertEqual(r['next_offset'],12)
            app.refresh(['apple-notes'],'notes-source')
            p=dict(source_id='apple-notes',native_id='note-a',limit=12,native_digest=r['native_digest'])
            saved=app.pin_message(p,'notes-pin')
            self.assertEqual(app.expand_evidence(saved['id'],0,12)['text'],r['text'])
            result=app.save_record({'kind':'narrative_entry','title':'A reading','body':{'text':'The Note separates two pages.','layer':'factual'},'source_refs':[saved['id']]},'notes-reading')
            self.assertIn(saved['id'],app.record(result['id'])['source_refs'])
            self.assertTrue(any(e['id']==saved['id'] for e in app.evidence(source='apple-notes')['items']))
            with sqlite3.connect(native) as db:
                db.execute('UPDATE revisions SET id=? WHERE source_id=?',('rich-revision','note-a'))
                db.execute('UPDATE sources SET current_revision=? WHERE id=?',('rich-revision','note-a'))
            self.assertEqual(app.expand_evidence(saved['id'],0,12)['text'],r['text'])
            with sqlite3.connect(native) as db:db.execute('UPDATE revisions SET text=? WHERE source_id=?',('Changed source text','note-a'))
            with self.assertRaises(Refusal):app.pin_message(p,'stale-pin')
            with self.assertRaises(Refusal):app.expand_evidence(saved['id'])
            self.assertEqual(app.evidence_detail(saved['id'])['excerpt'],r['text'])


if __name__=='__main__':unittest.main()
