import tempfile
import unittest
from pathlib import Path
from dreamer.service import Dreamer
from dreamer.store import Store, Refusal
from dreamer import metrics
from dreamer.truth_overview import project, view, guide

class TruthOverviewTests(unittest.TestCase):
    def test_every_location_survives_grouping_and_shared_boards_count_once(self):
        nodes=[dict(id='/one',name='Same name',group='AI, generation, music, and media',board_ids=['shared'],declarations=[{'source':'Current Node Map'}]),
               dict(id='/two',name='Same name',group='Build / generated path',board_ids=['shared'],declarations=[]),
               dict(id='/unknown',name='Other',board_ids=[],declarations=[])]
        boards=[dict(id='shared',open=7,done=3,counts={'blocked':2,'in_progress':5,'done':3})]
        p=project(nodes,boards)
        self.assertEqual([r['id'] for r in p['projects']],['/one','/two','/unknown'])
        self.assertEqual(sum(a['locations'] for a in p['areas']),3)
        self.assertEqual(p['counts']['map_listed'],1)
        self.assertEqual(p['counts']['open'],7)
        self.assertEqual(p['counts']['unlinked_locations'],1)
        self.assertEqual([n['area'] for n in p['projects']],['media','support','unplaced'])
    def test_reviewed_purpose_reaches_unmapped_project_rows(self):
        origin={'category':'Hapa Brewed','method':'Source and lineage review','basis':'Authored Card workflow patch.','role':'Staged feature patch'}
        result=project([{'id':'/patch','name':'patch','board_ids':[], 'assessment':{'origin':origin}}],[])
        row=result['projects'][0]
        self.assertEqual(row['purpose'],origin['basis'])
        self.assertIn(origin['role'],row['description'])
        self.assertEqual(result['origins']['brewed_reviewed'],1)

    def test_missing_inventory_and_work_do_not_become_zero(self):
        p=project(None,None)
        for key in ['locations','map_listed','boards','open','done','blocked']:self.assertIsNone(p['counts'][key])
        self.assertIsNone(p['origins']['brewed'])
        self.assertIsNone(p['areas'][0]['locations'])
    def test_updates_and_failed_reads_keep_real_source_dates_without_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);Store(root).initialize();app=Dreamer(root);metrics.enable(app)
            d=metrics.result([],scope='test inventory');d['directory']=[dict(id='/a',name='App',board_ids=[],declarations=[],purpose='Original purpose')]
            metrics.save(app,'nodes',d);initial=view(app);before=app.store.verify_history()
            self.assertTrue(view(app,initial['watermark'])['unchanged'])
            d['directory'][0]['purpose']='Changed native purpose';metrics.save(app,'nodes',d)
            changed=view(app);self.assertEqual(changed['projects'][0]['purpose'],'Changed native purpose')
            self.assertEqual(initial['projects'][0]['purpose'],'Original purpose')
            metrics.save(app,'nodes',error='Native source unavailable');held=view(app)
            self.assertEqual(held['projects'][0]['purpose'],'Changed native purpose')
            self.assertEqual(held['sources']['nodes']['observed_at'],changed['sources']['nodes']['observed_at'])
            self.assertEqual(held['sources']['nodes']['error'],'Native source unavailable')
            self.assertEqual(app.store.verify_history(),before)
    def test_source_reader_rejects_arbitrary_paths(self):
        with self.assertRaises(Refusal):guide('/etc/passwd')
