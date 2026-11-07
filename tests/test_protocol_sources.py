import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from dreamer import protocol_inventory as inventory, protocol_sources as sources
from dreamer.store import Refusal
from test_protocol_inventory import row

class SourceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.patches=[patch.object(inventory,'ROOT',self.root),patch.object(sources,'ROOTS',[self.root]),patch.object(sources,'SB',self.root)]
        for p in self.patches:p.start()
        inventory._cache=None
        self.text=self.root/'protocol.md';self.text.write_text('# Detailed source\n'+'A meaningful example. '*2000)
        self.doc={'as_of':'2026-11-07','scope':'fixture','grouping':'names','coverage':{},'stats':{'catalog_families':1,'source_observations':1},'rows':[row('one',[0])]}
        self.doc['rows'][0]['record_details'][0]['ref']=str(self.text)
        self.save()
    def save(self):(self.root/'master.json').write_text(json.dumps(self.doc))
    def tearDown(self):
        for p in reversed(self.patches):p.stop()
        inventory._cache=None;self.tmp.cleanup()
    def test_full_text_pages_and_revision_guard(self):
        first=sources.source('one');second=sources.source('one',offset=first['next'],digest=first['digest'],watermark=first['watermark'])
        self.assertEqual(first['text']+second['text'],self.text.read_text());self.assertIsNone(second['next'])
        self.text.write_text('Changed source')
        with self.assertRaises(Refusal):sources.source('one',offset=first['next'],digest=first['digest'])
    def test_only_exact_member_within_owner_and_edition(self):
        with self.assertRaises(Refusal):sources.source('/etc/passwd')
        with self.assertRaises(Refusal):sources.source('one',ordinal=1)
        before=sources.source('one')['watermark'];self.doc['rows'][0]['title']='new';self.save()
        with self.assertRaises(Refusal):sources.source('one',watermark=before)
        with self.assertRaises(Refusal):sources.read_ref('/etc/passwd')
        link=self.root/'escape.md';link.symlink_to('/etc/passwd')
        with self.assertRaises(Refusal):sources.read_ref(str(link))
    def test_missing_empty_and_oversize_remain_errors(self):
        self.text.write_text('')
        with self.assertRaises(Refusal):sources.source('one')
        self.text.write_text('12345678')
        with patch.object(sources,'TEXT_LIMIT',4):
            with self.assertRaises(Refusal):sources.source('one')
        self.text.unlink()
        with self.assertRaises(Refusal):sources.source('one')
    def test_sqlite_exact_record_and_card_projection(self):
        db=self.root/'hapa_second_brain.db'
        with sqlite3.connect(db) as c:
            c.execute('CREATE TABLE wiki_articles(slug TEXT,body_md TEXT)');c.execute('INSERT INTO wiki_articles VALUES (?,?)',('guide','Full steps and examples'))
            c.execute('CREATE TABLE hapa_turn_cards(card_id TEXT,title TEXT,image_prompt TEXT,metadata_json TEXT)');c.execute('INSERT INTO hapa_turn_cards VALUES (?,?,?,?)',('card','A Card','Prompt',json.dumps({'description':'Whole description','secret':'must not be projected'})))
        before=db.read_bytes();self.assertEqual(sources.read_ref(str(db)+'#wiki_articles/guide'),'Full steps and examples');card=sources.read_ref(str(db)+'#hapa_turn_cards/card');self.assertIn('Whole description',card);self.assertNotIn('must not',card);self.assertEqual(before,db.read_bytes())
        with self.assertRaises(Refusal):sources.read_ref(str(db)+'#wiki_articles/absent')
        with self.assertRaises(Refusal):sources.read_ref(str(db)+'#private_table/key')
    def test_streamed_builder_record(self):
        data=self.root/'data';data.mkdir();path=data/'item-manager-store.json';path.write_text(json.dumps({'cards':[{'id':'a','description':'first'},{'id':'b','description':'Complete body','skills':['read','apply'],'metadata':{'secret':'do not expose'}}]}))
        result=sources.read_ref(str(path)+'#b');self.assertIn('Complete body',result);self.assertIn('apply',result);self.assertNotIn('first',result);self.assertNotIn('do not expose',result)
    def test_guides_are_searchable_refreshed_and_source_comparable(self):
        digest=hashlib.sha256(self.text.read_bytes()).hexdigest()
        guide={'catalog_id':'one','title':'Example','body_md':'A zebra comparison teaches a specific lesson.','source':{'ref':str(self.text),'sha256':digest}}
        book={'schema':'hapa.protocol-guides/v1','master_sha256':hashlib.sha256((self.root/'master.json').read_bytes()).hexdigest(),'guides':[guide],'authored_at':'2026-11-07'}
        (self.root/'guides.json').write_text(json.dumps(book))
        self.assertEqual(inventory.overview()['stats']['expanded_guides'],1);self.assertEqual(inventory.catalog(q='zebra')['total'],1)
        self.assertIn('zebra',inventory.catalog(id='one')['guide']['body_md']);self.assertFalse(sources.source('one')['guide_source_changed'])
        before=inventory.overview()['watermark'];guide['body_md']='A different practical guide';(self.root/'guides.json').write_text(json.dumps(book))
        self.assertNotEqual(before,inventory.overview()['watermark']);self.assertEqual(inventory.catalog(q='zebra')['total'],0)
        self.text.write_text('changed');self.assertTrue(sources.source('one')['guide_source_changed'])

if __name__=='__main__':unittest.main()
