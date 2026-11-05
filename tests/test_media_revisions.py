"""Revision acquisition receipts retain native occurrence history and exact search."""
import json
import sqlite3
from pathlib import Path
from unittest.mock import patch
import unittest
import test_media_ingest as fixtures
from dreamer import media_ingest as ingest, media_revisions, media, cycle_owners
from dreamer.store import Refusal


class RevisionTests(unittest.TestCase):
    # Reuse the existing integration fixture without repeating its inherited cases.
    def setUp(self):
        fixtures.IngestTests.setUp(self)
        self.resource={'type':1,'name':'new-name.jpg','bytes':10,'sha256':'same-content','asset':'a2','kind':'image','path':'/external/2.jpg'}
        self.result={'edition':'edition-new','uuid':'u2','resources':[self.resource]}
        with sqlite3.connect(self.path) as db:
            db.executescript('''CREATE TABLE photos_resource_editions(id PRIMARY KEY,library,uuid,metadata_pin,metadata,resources,source_receipt,created);
            CREATE TABLE photos_edition_resources(edition,ordinal,asset,revision);''')
            db.execute('INSERT INTO photos_resource_editions VALUES(?,?,?,?,?,?,?,?)',('edition-new','library','u2','metadata-pin',json.dumps({'favorite':True,'original_filename':'new-name.jpg','modification_date':'2026-11-05'}),json.dumps([self.resource]),'{}',9999))
            db.execute('INSERT INTO photos_edition_resources VALUES(?,?,?,?)',('edition-new',0,'a2','same-content'))
        with sqlite3.connect(self.journal) as db:
            db.execute('CREATE TABLE dreamer_revision_items(cycle,uuid,metadata,state,result,error)')
            db.execute('INSERT INTO dreamer_revision_items VALUES(?,?,?,?,?,?)',('c1','u2','{}','indexed',json.dumps(self.result),None))

    def prepare_revision(self):
        return ingest.prepare(self.app,{'purpose':'Check a known Photos item','lane':'stills','mode':'revisions','uuids':['u2']},'revision-prepare-key')['run_id']

    native=fixtures.IngestTests.native
    advance=fixtures.IngestTests.advance

    def test_revision_packet_exact_edition_and_cycle_outcome(self):
        rid=self.prepare_revision();run=self.app.run(rid)
        packet=json.loads(Path(run['manifest']['packet']).read_text());self.assertEqual(packet['uuids'],['u2']);self.assertNotIn('new_additions_only',packet)
        self.current={'ok':True,'request_id':run['manifest']['native_request'],'execution':{'state':'complete'},'cycle':{'id':'c1','state':'complete'},'counts':{'indexed':1}}
        with patch.object(ingest,'invoke',return_value=self.current):self.advance(rid,'inspect')
        r=self.app.run(rid)['media_ingest']['resources'][0];self.assertTrue(r['satisfied']);self.assertEqual(r['edition'],'edition-new');self.assertTrue(r['metadata']['favorite'])
        with self.app.store.connect() as db:result=cycle_owners.outcome(self.app,db,{'id':rid})
        self.assertTrue(result['satisfied']);self.assertEqual(result['criterion'],'selected_Photos_revisions_indexed_with_catalog_evidence')

    def test_edition_resource_or_membership_mismatch_refuses(self):
        m=self.app.run(self.prepare_revision())['manifest'];receipt={'cycle':{'id':'c1','state':'complete'}}
        with sqlite3.connect(self.path) as db:db.execute("UPDATE photos_resource_editions SET uuid='different'")
        with self.assertRaises(Refusal):media_revisions.resources(self.app,m,receipt)
        with sqlite3.connect(self.journal) as db:db.execute("UPDATE dreamer_revision_items SET uuid='unselected'")
        with self.assertRaises(Refusal):media_revisions.resources(self.app,m,receipt)

    def test_pending_observation_and_missing_source_remain_visible(self):
        m=self.app.run(self.prepare_revision())['manifest'];receipt={'cycle':{'id':'c1','state':'working'}}
        with sqlite3.connect(self.journal) as db:db.execute('DELETE FROM dreamer_revision_items')
        self.assertEqual(media_revisions.resources(self.app,m,receipt),[])
        with sqlite3.connect(self.journal) as db:db.execute('INSERT INTO dreamer_revision_items VALUES(?,?,?,?,?,?)',('c1','u2','{}','unavailable',None,'not visible'))
        r=media_revisions.resources(self.app,m,receipt)[0];self.assertFalse(r['satisfied']);self.assertEqual(r['error'],'not visible')

    def test_new_edition_does_not_relabel_old_saved_evidence(self):
        before=media.read(self.app.sources,'o1');saved=self.app.pin_media({'observation_id':'o1','digest':before['digest']},'unaffected-media-pin')
        r=media.read(self.app.sources,'o2')['body'];self.assertEqual(r['photos_editions'][0]['id'],'edition-new')
        self.assertTrue(r['photos_editions'][0]['metadata']['favorite'])
        self.assertEqual(self.app.expand_evidence(saved['id'])['text'],before['text'])

    def test_invalid_known_selection_refuses_before_native_action(self):
        for selected in [[],['u2','u2'],['../escape'],list(map(str,range(9)))]:
            with self.assertRaises(Refusal):ingest.prepare(self.app,{'purpose':'Invalid selection','mode':'revisions','uuids':selected},'invalid-known-selection')
        self.assertEqual(self.calls,[])


if __name__=='__main__':unittest.main()
