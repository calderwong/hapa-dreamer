"""Catalog-only reading -> exact citations -> existing author stage; no workers."""
import json
import sqlite3
import unittest
from unittest.mock import patch
import test_media as fixtures
from dreamer import media_edition, media, cycle, agent_work
from dreamer.store import Refusal


class EditionTests(unittest.TestCase):
    setUp = fixtures.MediaTests.setUp

    def editions(self):
        with sqlite3.connect(self.path) as db:
            db.executescript('CREATE TABLE photos_resource_editions(id PRIMARY KEY,uuid,metadata_pin,metadata,created); CREATE TABLE photos_edition_resources(edition,asset,revision);')
            for n in (1, 2):
                db.execute('INSERT INTO photos_resource_editions VALUES(?,?,?,?,?)', (f'e{n}',f'u{n}','pin',json.dumps({'original_filename':f'photo{n}.jpg','creation_date':'2020-01-01'}),12345))
                db.execute('INSERT INTO photos_edition_resources VALUES(?,?,?)',(f'e{n}',f'a{n}','same-content'))
            db.execute("INSERT INTO photos_edition_resources VALUES('e1','a1','same-content')")
            for n in range(4, 56):
                db.execute("INSERT INTO observations SELECT ?,analysis,asset,revision,kind,stream,start_us,end_us,bbox,?,artifact,producer,uncertainty,created FROM observations WHERE id='o1'", (f'o{n}',json.dumps({'text':f'Line {n}'})))

    def test_complete_paged_reading_preserves_dates_reviews_and_watermark(self):
        self.editions();before=self.path.read_bytes()
        a=media_edition.read(self.app.sources,'e1')
        self.assertEqual(a['body']['total_observations'],53)
        self.assertEqual(len(a['body']['observations']),48)
        b=media_edition.read(self.app.sources,'e1',a['body']['next_cursor'],watermark=a['body']['watermark'])
        self.assertEqual(len(b['body']['observations']),5);self.assertIsNone(b['body']['next_cursor'])
        self.assertIn('Captured: 2020-01-01',a['text']);self.assertIn('🌙 useful source',a['text'])
        self.assertEqual(self.path.read_bytes(),before)
        selector={'edition':'e1','digest':a['digest'],'watermark':a['body']['watermark']}
        pinned=media_edition.pin(self.app,selector,'edition-pin')
        self.assertIn('Line 4',self.app.expand_evidence(pinned['id'])['text'])
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT INTO observations SELECT 'new',analysis,asset,revision,kind,stream,start_us,end_us,bbox,payload,artifact,producer,uncertainty,created FROM observations WHERE id='o1'")
        self.assertEqual(media_edition.pin(self.app,selector,'edition-pin'),pinned)
        self.assertEqual(media_edition.read(self.app.sources,'e1',watermark=a['body']['watermark'])['digest'],a['digest'])
        with sqlite3.connect(self.path) as db:db.execute("INSERT INTO reviews VALUES('r','o1',NULL,'rejected','Correction','Human','human','bad OCR','2026-01-02')")
        with self.assertRaises(Refusal):self.app.expand_evidence(pinned['id'])
        self.assertIn('🌙',self.app.evidence_detail(pinned['id'])['excerpt'])

    def test_batch_attach_atomic_replay_and_real_author_packet(self):
        self.editions();self.app.refresh([media.SOURCE],'edition-refresh')
        rid=cycle.prepare(self.app,{'purpose':'Read acquired media','sources':[media.SOURCE], 'stages':[{'step':9,'action':'author'}]},'edition-cycle')['run_id']
        batch={'run_id':rid,'batch':{'start':0,'end':2,'child_id':'child','receipt_digest':'exact'},'items':[{'uuid':'u1','edition':'e1'},{'uuid':'u2','edition':'e2'}]}
        payload={'run_id':rid,'step':9,'start':0}
        with patch('dreamer.cycle_media_backlog.reading_batch',return_value=batch):
            with patch('dreamer.agent_work.inputs',side_effect=RuntimeError('interrupted before attachment')):
                with self.assertRaises(RuntimeError):agent_work.media_inputs(self.app,payload,'edition-input')
            self.assertFalse([e for e in self.app.evidence()['items'] if e['kind']=='media_edition'])
            saved=agent_work.media_inputs(self.app,payload,'edition-input')
            self.assertEqual(len(saved['batch']['source_refs']),3)
            self.assertEqual(sum(p['observations'] for p in saved['batch']['media_pages']),54)
            repeat=agent_work.media_inputs(self.app,payload,'different-key-same-batch')
            self.assertTrue(repeat['reused']);self.assertEqual(saved['batch'],repeat['batch'])
        packet=agent_work.claim(self.app,{'run_id':rid,'step':9,'worker':'fixture-reader'},'edition-claim')
        self.assertEqual(len([e for e in packet['evidence'] if e['kind']=='media_edition']),3)
        self.assertEqual(len(packet['input_batches']),1)
        self.assertEqual(packet['stage_state'],'pending')
        self.assertEqual(self.app.records()['items'],[])
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_oversize_entire_batch_refuses_without_partial_citations(self):
        self.editions();self.app.refresh([media.SOURCE],'oversize-refresh')
        rid=cycle.prepare(self.app,{'purpose':'Preserve full scope','sources':[media.SOURCE], 'stages':[{'step':9,'action':'author'}]},'oversize-cycle')['run_id']
        batch={'batch':{'start':0,'end':8,'child_id':'child','receipt_digest':'exact'},'items':[{'uuid':'u1','edition':'e1'}]*8}
        original=media_edition.read
        def huge(*args,**kwargs):
            result=original(*args,**kwargs);result['text']='🌙'*12000;return result
        with patch('dreamer.cycle_media_backlog.reading_batch',return_value=batch),patch('dreamer.media_edition.read',side_effect=huge):
            with self.assertRaises(Refusal) as e:agent_work.media_inputs(self.app,{'run_id':rid,'step':9,'start':0},'oversize-attach')
        self.assertEqual(e.exception.code,'media_input_bound')
        self.assertFalse([e for e in self.app.evidence()['items'] if e['kind']=='media_edition'])
        self.assertEqual(agent_work.read(self.app,rid,9)['input_batches'],[])

    def test_later_dream_can_cultivate_saved_acquisition_without_reopening_it(self):
        self.editions();self.app.refresh([media.SOURCE],'later-refresh')
        rid=cycle.prepare(self.app,{'purpose':'Finish earlier uncultivated media','sources':[media.SOURCE],
            'stages':[{'step':7,'action':'author'}]},'later-cycle')['run_id']
        batch={'batch':{'start':8,'end':9,'child_id':'old-child','receipt_digest':'exact'},
               'items':[{'uuid':'u1','edition':'e1'}]}
        with patch('dreamer.cycle_media_backlog.reading_batch',return_value=batch) as reader:
            saved=agent_work.media_inputs(self.app,{'run_id':rid,'step':7,'start':8,'acquisition_run_id':'cycle:completed'},'later-attach')
        reader.assert_called_once_with(self.app,'cycle:completed',8)
        self.assertEqual(saved['batch']['acquisition_run_id'],'cycle:completed')
        self.assertEqual(saved['batch']['acquisition_start'],8)
        self.assertTrue(agent_work.read(self.app,rid,7)['ready'])


if __name__=='__main__':unittest.main()
