import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from dreamer import protocol_inventory as p
from dreamer.store import Refusal


def row(id, indices, role='Operating protocol', review='Reviewed synthesis'):
    return dict(catalog_id=id,title='Alpha '+id,role=role,category='Foundations',priority='P0',summary='Preserve work',applications='When starting work',protocol_id='',review=review,application_basis='Reviewed source synthesis',source_count=len(indices),sources=['Wiki'],flags=['Media derivatives included'],record_indices=indices,aliases=['Old name '+id],record_details=[dict(source='Wiki',ref='/fixture/'+str(i),title='Alpha',declared_type='protocol',status='not declared',summary='Keep results') for i in indices])

class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.patch=patch.object(p,'ROOT',self.root);self.patch.start();p._cache=None
        self.doc=dict(as_of='2026-11-07',scope='fixture',grouping='titles',coverage={},stats=dict(catalog_families=2,source_observations=3),rows=[row('a',[0,1]),row('b',[2],role='Teaching Protocol Card',review='Source-derived catalog interpretation')]);self.save()
    def tearDown(self):self.patch.stop();p._cache=None;self.tmp.cleanup()
    def save(self):(self.root/'master.json').write_text(json.dumps(self.doc))
    def test_units_and_pagination(self):
        r=p.overview();self.assertEqual(r['stats']['source_observations'],3);self.assertEqual(r['stats']['catalog_families'],2);self.assertEqual(r['stats']['reviewed_syntheses'],1)
        a=p.catalog(limit=1);b=p.catalog(after=a['next'],limit=1);self.assertEqual([a['items'][0]['catalog_id'],b['items'][0]['catalog_id']],['a','b']);self.assertIsNone(b['next'])
        detail=p.catalog(id='a',limit=1);self.assertEqual(detail['source_count'],2);self.assertEqual(p.catalog(id='a',after=detail['next'])['records'][0]['ref'],'/fixture/1')
    def test_filters_search_all_aliases_and_scope(self):
        self.assertEqual(p.catalog(q='Old name b')['total'],1);self.assertEqual(p.catalog(reviewed='yes')['total'],1);self.assertEqual(p.catalog(role='Teaching Protocol Card')['matched_records'],1);self.assertEqual(p.catalog(source='Wiki')['total'],2);self.assertEqual(p.catalog(flag='multiple-records')['total'],1);self.assertEqual(p.catalog(flag='Media derivatives')['total'],2)
    def test_changed_edition_and_conditional_read(self):
        before=p.overview()['watermark'];self.assertTrue(p.overview(before)['unchanged']);self.doc['rows'][0]['summary']='Changed purpose';self.save();self.assertNotEqual(before,p.overview()['watermark'])
        with self.assertRaises(Refusal):p.catalog(watermark=before)
    def test_invalid_or_missing_source_never_becomes_zero(self):
        p.overview();self.doc['rows'][1]['record_indices']=[0];self.save()
        with self.assertRaises(Refusal):p.overview()
        (self.root/'master.json').unlink()
        with self.assertRaises(Refusal):p.overview()
    def test_detail_cannot_select_an_arbitrary_file(self):
        with self.assertRaises(Refusal):p.catalog(id='/etc/passwd')

if __name__=='__main__':unittest.main()
