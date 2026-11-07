import unittest
from dreamer.repository_origins import breakdown

class OriginBreakdownTests(unittest.TestCase):
    def test_partition_reconciles_and_keeps_declarations_and_unknowns(self):
        origins=['Hapa Brewed','Hapa Brewed · declared','Hapa Forked','Hapa Integrated','Origin unresolved','Upstream','Conflicting provenance',None,'Future category']
        nodes=[{'assessment':{'origin':{'category':o}}} if o else {} for o in origins]
        nodes.append({'measure_source':False,'assessment':{'origin':{'category':'Hapa Brewed'}}})
        b=breakdown(nodes);rows={r['key']:r['count'] for r in b['rows']}
        self.assertEqual(b['total'],sum(rows.values()))
        self.assertEqual((b['brewed'],b['brewed_explicit'],b['brewed_declared']),(2,1,1))
        self.assertEqual((b['forked_wrappers'],rows['forked'],rows['integrated']),(2,1,1))
        self.assertEqual((rows['unresolved'],rows['unassessed'],rows['reference']),(2,1,1))
    def test_missing_inventory_differs_from_empty_and_reclassification_updates(self):
        self.assertIsNone(breakdown(None)['brewed'])
        self.assertEqual(breakdown([])['brewed'],0)
        n={'assessment':{'origin':{'category':'Origin unresolved'}}}
        self.assertEqual(breakdown([n])['forked_wrappers'],0)
        n['assessment']['origin']['category']='Hapa Integrated'
        self.assertEqual(breakdown([n])['forked_wrappers'],1)
