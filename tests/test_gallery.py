import copy,contextlib,io,json,unittest
from unittest.mock import patch
from dreamer import gallery,native_cards
from dreamer.store import Refusal
import test_native_cards as fixtures
RID=fixtures.RID

class GalleryTests(unittest.TestCase):
    setUp=fixtures.NativeCardTests.setUp
    save_run=fixtures.NativeCardTests.save_run
    def populate(self,n=70):
        self.run['cards']=[{**copy.deepcopy(self.card),'id':'card-'+str(i),'image':None,'design':{**self.design,'title':'Design '+str(i),'image_prompt':'Distinct visual '+str(i)}} for i in range(n)]
        self.run['totalCards']=n;self.save_run()
    def test_sparse_filter_continuation_reverse_and_no_read_writes(self):
        self.populate();before=self.app.store.verify_history();original=(self.folder/'run.json').read_bytes()
        a=gallery.search(self.app.sources,RID,query='Distinct visual 69')
        self.assertEqual(a['items'],[]);self.assertEqual(a['coverage']['inspected'],64);self.assertEqual(a['next_offset'],64)
        b=gallery.search(self.app.sources,RID,query='Distinct visual 69',after=a['next_offset'],watermark=a['watermark'])
        self.assertEqual([x['ordinal'] for x in b['items']],[69]);self.assertIsNone(b['next_offset'])
        reverse=gallery.search(self.app.sources,RID,order='reverse');self.assertEqual([x['ordinal'] for x in reverse['items']],[69,68,67,66,65,64])
        nxt=gallery.search(self.app.sources,RID,order='reverse',after=reverse['next_offset'],watermark=reverse['watermark'])
        self.assertEqual([x['ordinal'] for x in nxt['items']],[63,62,61,60,59,58])
        self.assertEqual(before,self.app.store.verify_history());self.assertEqual(original,(self.folder/'run.json').read_bytes())
    def test_artwork_custody_native_state_and_casefold_are_distinct(self):
        self.populate(3);c=self.run['cards'][1];c.update(image={'sha256':'a'*64},registration={'custody':{'custodyState':'native-recorded'}},state='registered');c['design']['title']='LANTERN';self.save_run()
        page=gallery.search(self.app.sources,RID,query='lantern',artwork='saved',custody='recorded',state='registered')
        self.assertEqual([x['ordinal'] for x in page['items']],[1]);self.assertEqual(page['items'][0]['revision'],native_cards.selected(self.app.sources,RID,1)['revision'])
        pending=gallery.search(self.app.sources,RID,artwork='pending',custody='not_recorded');self.assertEqual([x['ordinal'] for x in pending['items']],[0,2])
    def test_changed_native_snapshot_or_criteria_refuses_continuation(self):
        self.populate();page=gallery.search(self.app.sources,RID)
        with self.assertRaises(Refusal):gallery.search(self.app.sources,RID,query='changed',watermark=page['watermark'])
        self.run['updatedAt']='changed';self.save_run()
        with self.assertRaises(Refusal) as e:gallery.search(self.app.sources,RID,after=6,watermark=page['watermark'])
        self.assertEqual(e.exception.code,'gallery_changed')
        for kwargs in [{'order':'newest'},{'artwork':'generated'},{'after':-1},{'limit':7},{'query':'x'*201}]:
            with self.assertRaises(Refusal):gallery.search(self.app.sources,RID,**kwargs)
    def test_unreadable_metadata_is_visible_and_response_bounded(self):
        self.populate(2);self.run['cards'][0]['design']=None;self.save_run()
        page=gallery.search(self.app.sources,RID)
        self.assertEqual(page['unavailable'][0]['ordinal'],0);self.assertEqual([x['ordinal'] for x in page['items']],[1])
        self.run['cards'][1]['registration']={'custody':{'oversized':'x'*250000}};self.save_run()
        with self.assertRaises(Refusal) as e:gallery.search(self.app.sources,RID)
        self.assertEqual(e.exception.code,'gallery_response_limit')
    def test_empty_run_and_cli_match_domain(self):
        from dreamer.__main__ import main
        self.populate(0);self.assertTrue(gallery.search(self.app.sources,RID)['coverage']['complete'])
        self.populate(3);expected=gallery.search(self.app.sources,RID,query='visual',order='reverse');output=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'native-card-gallery',RID,'--query','visual','--order','reverse']),contextlib.redirect_stdout(output):self.assertEqual(main(),0)
        self.assertEqual(json.loads(output.getvalue()),expected)
