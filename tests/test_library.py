"""Native campaign fixture: exact publication/packet, current holds and aliases."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from dreamer import library
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal,digest,encoded


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-library-');self.root=Path(self.tmp.name);self.data=self.root/'data';Store(self.data).initialize()
        self.campaign=self.root/'campaign';self.packets=self.campaign/'packets';self.packets.mkdir(parents=True)
        self.policy=self.campaign/'view-withholds.json';self.policy.write_text(json.dumps({'interpretation_refs':{}}))
        self.ledger=self.root/'ledger.sqlite';db=sqlite3.connect(self.ledger)
        db.executescript('CREATE TABLE reading_units(edition TEXT,ordinal INTEGER,source TEXT,title TEXT,kind TEXT,kind_ordinal INTEGER,message_count INTEGER);CREATE TABLE reading_members(edition TEXT,unit_ordinal INTEGER,position INTEGER,message_id TEXT);CREATE TABLE corpus_messages(message_id TEXT);')
        self.ed='reading:'+'a'*32;self.alias='reading:'+'b'*32
        for ed in [self.ed,self.alias]:
            db.execute('INSERT INTO reading_units VALUES(?,?,?,?,?,?,?)',(ed,1,'Fixture','Original intention','T',1,2))
            for i in range(1,3):db.execute('INSERT INTO reading_members VALUES(?,?,?,?)',(ed,1,i,'m'+str(i)))
        db.executemany('INSERT INTO corpus_messages VALUES(?)',[('m1',),('m2',)]);db.commit();db.close()
        db=sqlite3.connect(self.campaign/'queue.sqlite');db.executescript('CREATE TABLE meta(key TEXT,value TEXT);CREATE TABLE catalog(edition_ref TEXT PRIMARY KEY,card TEXT,ordinal INTEGER);CREATE TABLE batches(batch_id TEXT PRIMARY KEY,ordinal INTEGER,status TEXT,entry TEXT,claim_entry TEXT,result TEXT,saved_at TEXT);')
        db.executemany('INSERT INTO meta VALUES(?,?)',[('scope','{}'),('control','paused')]);db.commit();db.close()
        cfg={'turns-ledger':{'kind':'ledger','path':str(self.ledger)},'turns-library':{'kind':'volume_campaign','path':str(self.campaign/'queue.sqlite'),'packet_roots':[str(self.packets)],'withholds_path':str(self.policy),'ledger_source':'turns-ledger'}}
        (self.data/'sources.json').write_text(json.dumps(cfg));self.app=Dreamer(self.data);self.add_batch(1)
    def tearDown(self):self.tmp.cleanup()
    def add_batch(self,n):
        batch='batch-'+str(n);ref='volume-edition:'+str(n);chapter='chapter-'+str(n)
        interpretation={'chapter_ref':'interpretation-'+str(n),'name':'An interpretation','summary':'Preserve uncertain outcomes.','status':'partial','model':'fixture-model','source_packet_coverage':'not_inspected','omissions':['Unknown outcome']}
        packet={'chapters':[{'chapter_ref':chapter,'interpretations':[interpretation,dict(interpretation,chapter_ref='alternate-'+str(n))],'pointers':['HTLN1/'+self.ed+'/T0000001','HTLN1/'+self.alias+'/T0000001'],'scope':'one enriched source input','source_kind':'T'}]}
        p=self.packets/(batch+'.json');p.write_text(encoded(packet));sha=hashlib.sha256(p.read_bytes()).hexdigest()
        entry={'packet_path':str(p),'packet_budget':120000,'sha256':sha,'chapter_count':1}
        claim={'kind':'inference','text':'A useful memory question.','evidence_refs':[chapter]}
        volume={'edition_ref':ref,'title':'Memory question '+str(n),'volume_id':'volume-'+str(n),'scope':'fixture scope','summary':claim,'why_read':claim,'claims':[claim],'chapter_refs':[chapter],'categories':['Memory'],'tags':['evidence'],'questions':['What changed?'],'uncertainties':['Source outcome unverified'],'relationships':[],'predecessor':None,'delta':None}
        result={'volumes':[volume],'packet_sha256':sha,'provenance':{'model':'fixture-model','runtime_model_attestation':False},'omissions':['fixture omission'],'dispositions':[]};result['result_ref']='campaign-result:'+digest(result)
        db=sqlite3.connect(self.campaign/'queue.sqlite');db.execute('INSERT INTO batches VALUES(?,?,?,?,?,?,?)',(batch,n,'saved',encoded(entry),None,encoded(result),'2026-01-01'));db.execute('INSERT INTO catalog VALUES(?,?,?)',(ref,encoded(volume),n));db.commit();db.close()
    def test_exact_publication_chapter_and_unique_coverage_are_read_only(self):
        before=(self.campaign/'queue.sqlite').read_bytes();r=library.read(self.app.sources,'turns-library','volume-edition:1')
        self.assertEqual(r['edition']['uncertainties'],['Source outcome unverified'])
        c=library.chapter(self.app.sources,'turns-library',r['batch_id'],r['edition']['chapter_refs'][0])
        self.assertEqual(c['coverage']['unique_message_revisions'],2);self.assertEqual(c['coverage']['distinct_ordered_memberships'],1)
        self.assertTrue(c['coverage']['complete_for_selected_pointers']);self.assertEqual(len(c['chapter']['interpretations']),2)
        self.assertEqual((self.campaign/'queue.sqlite').read_bytes(),before)
    def test_current_owner_withhold_propagates_to_pinned_and_inherited_records(self):
        ev=self.app.pin_volume({'source_id':'turns-library','edition_ref':'volume-edition:1'},'library-pin-fixture')
        entry=self.app.save_record({'kind':'narrative_entry','title':'Derived interpretation','body':{'text':'A qualified interpretation.','layer':'interpretive'},'source_refs':[ev['id']]},'library-entry-fixture')
        parent=self.app.save_record({'kind':'chapter','title':'Collection','body':{'members':[{'id':entry['id'],'revision':1}]},'source_refs':[]},'library-parent-fixture')
        self.assertEqual(len(self.app.evidence(kind='library_volume')['items']),1)
        self.policy.write_text(json.dumps({'interpretation_refs':{'interpretation-1':'native-sensitive-flag'}}))
        for call in [lambda:self.app.evidence_detail(ev['id']),lambda:self.app.record(parent['id']),lambda:self.app.expand_evidence(ev['id'])]:
            with self.assertRaises(Refusal) as e:call()
            self.assertEqual(e.exception.code,'source_restricted')
        self.assertEqual(self.app.evidence(kind='library_volume')['items'],[])
        self.assertEqual(self.app.records('chapter')['items'][0]['title'],'Restricted authored record')
        self.assertTrue(library.catalog(self.app.sources)['items'][0]['restricted'])
        self.assertEqual(library.catalog(self.app.sources,query='Memory')['items'],[])
        chapter=library.chapter(self.app.sources,'turns-library','batch-1','chapter-1')
        self.assertEqual(chapter['chapter']['interpretations'][0]['status'],'source_restricted')
        self.assertEqual(chapter['chapter']['interpretations'][1]['summary'],'Preserve uncertain outcomes.')
    def test_frozen_catalog_watermark_excludes_later_publications(self):
        self.add_batch(2);first=library.catalog(self.app.sources,limit=1);self.add_batch(3)
        second=library.catalog(self.app.sources,after=first['next_cursor'],watermark=first['watermark'])
        self.assertEqual([v['edition_ref'] for v in second['items']],['volume-edition:2']);self.assertIsNone(second['next_cursor'])
        self.assertEqual(library.inventory(self.app.sources,'turns-library')['recorded_control'],'paused')
    def test_corrupt_packet_or_missing_policy_never_falls_back(self):
        p=self.packets/'batch-1.json';original=p.read_text();p.write_text(original+' ')
        with self.assertRaises(Refusal) as e:library.read(self.app.sources,'turns-library','volume-edition:1')
        self.assertEqual(e.exception.code,'source_revision_changed');p.write_text(original);self.policy.unlink()
        with self.assertRaises(OSError):library.catalog(self.app.sources)
    def test_catalog_result_integrity_and_packet_route_are_checked(self):
        db=sqlite3.connect(self.campaign/'queue.sqlite');row=json.loads(db.execute('SELECT result FROM batches').fetchone()[0]);row['volumes'][0]['title']='Changed';db.execute('UPDATE batches SET result=?',(encoded(row),));db.commit();db.close()
        with self.assertRaises(Refusal) as e:library.read(self.app.sources,'turns-library','volume-edition:1')
        self.assertEqual(e.exception.code,'source_integrity')
        p=self.root/'outside.json';p.write_text('{}')
        with self.assertRaises(Refusal) as e:library.packet(self.app.sources.config['turns-library'],{'packet_path':str(p),'sha256':'x','chapter_count':0})
        self.assertEqual(e.exception.code,'source_route_changed')


if __name__=='__main__':unittest.main()
