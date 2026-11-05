import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from dreamer import native_cards as native
from dreamer.service import Dreamer
from dreamer.store import Store, Refusal

RID='hw-11111111-1111-1111-1111-111111111111'
class NativeCardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-native-cards-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.data=self.root/'data';Store(self.data).initialize()
        self.owner=self.root/'owner';self.folder=self.owner/RID;self.folder.mkdir(parents=True)
        self.design={'title':'Source Lantern','summary':'A guide to original evidence.','facts':['Native assertion'],'desires':['Remember'],'uncertainties':['What changed?'],'lore':'A lantern followed its roots.','skills':[{'name':'Trace','description':'Follow a citation','type':'Active'}],'evidence_quotes':['Exact quotation'],'unverifiedEvidenceQuotes':['Unverified text'],'validationWarnings':['Quote not located'],'visual_thesis':'Light rooted in a book','image_prompt':'A lantern resting on an open book.','future_field':{'keep':[1,2]}}
        self.card={'id':'card-1','chunkId':'chunk-1','design':self.design,'state':'designed','image':{'path':'owner-image.png'}}
        self.run={'id':RID,'schema':'hapa.builder-hell-week.v1','name':'Native fixture','cards':[self.card],'sourceHash':'source-sha','planHash':'plan-sha','config':{'thorModel':'fixture'},'totalCards':1}
        self.save_run();(self.folder/'source.json').write_text(json.dumps({'chunks':[{'id':'chunk-1','spans':[{'start':3,'end':22}]}]}))
        self.config={'builder-cards':{'kind':'builder_cards','path':str(self.owner),'storage_config':str(self.root/'storage.json')}}
        (self.data/'sources.json').write_text(json.dumps(self.config));self.app=Dreamer(self.data)
    def save_run(self): (self.folder/'run.json').write_text(json.dumps(self.run))
    def pin(self,key='pin-native-fixture'):
        d=native.selected(self.app.sources,RID,0)
        return native.pin(self.app,{'run_id':RID,'ordinal':0,'revision':d['revision'],'author':'Fixture reviewer'},key)
    def reviewed(self):
        d=copy.deepcopy(native.selected(self.app.sources,RID,0)['draft']);d['flavor_text']='Follow the light back to its source.';d['no_parameters_reason']='Creative concept, no executable parameters.'
        d['abilities'][0].update(purpose='Preserve context',trigger='A cited claim',limits='Requires an available source',implementation_status='Proposed creative mechanic; not executable')
        return d
    def review(self,pin,**extra):return native.review(self.app,{'candidate_id':pin['id'],'candidate_revision':1,'author':'Fixture','reason':'Completed creative fields; retained native classifications.','design':self.reviewed(),**extra},'review-native-fixture'+str(extra))
    def test_original_and_complete_review_connect_to_existing_queue(self):
        p=self.pin();r=self.app.record(p['id']);self.assertEqual(r['native_output']['design'],self.design)
        self.assertEqual(r['native_output']['source']['spans'],[{'start':3,'end':22}]);self.assertNotIn('image',r['native_output'])
        self.assertEqual(self.app.records(kind='card_design')['items'],[])
        out=self.review(p);self.assertEqual(native.inspect(self.app,RID,0)['existing_design']['id'],out['id']);d=self.app.record(out['id']);self.assertEqual(d['body']['native_projection']['candidate']['id'],p['id'])
        self.assertEqual(d['body']['image_prompt'],self.design['image_prompt'])
        cardset=self.app.save_record({'kind':'card_set','title':'Native reviewed set','body':{'members':[{'id':out['id'],'revision':1}]}},'native-complete-set')
        run=self.app.prepare_card_run({'set_id':cardset['id'],'set_revision':1,'model':'fixture'},'native-complete-queue')
        self.assertEqual(self.app.queue()['items'][0]['body']['id'],out['id']);self.assertTrue(self.app.store.verify_history()['ok'])
        self.assertIn('future_field',self.app.expand_evidence(r['source_refs'][0])['text'])
    def test_incomplete_and_invalid_types_are_atomic(self):
        p=self.pin();before=self.app.store.verify_history()
        for field in ['flavor_text','no_parameters_reason']:
            d=self.reviewed();d[field]=''
            with self.assertRaises(Refusal):self.review(p,design=d)
            self.assertEqual(before,self.app.store.verify_history())
        d=self.reviewed();d['parameters']=[{'name':'amount','type':'integer','value':True,'domain':'items','constraints':'positive','purpose':'Count'}]
        with self.assertRaises(Refusal):self.review(p,design=d)
        d=self.reviewed();d['abilities']=[]
        with self.assertRaises(Refusal):self.review(p,design=d)
    def test_repeat_pin_reuses_and_native_changes_keep_old_edition(self):
        p=self.pin();other=self.pin('repin-same-output');self.assertEqual(p['id'],other['id'])
        revision=native.selected(self.app.sources,RID,0)['revision'];self.run['updatedAt']='later';self.card['state']='saved';self.save_run()
        self.assertEqual(revision,native.selected(self.app.sources,RID,0)['revision'])
        out=self.review(p);self.design['summary']='Changed native meaning';self.save_run()
        with self.assertRaises(Refusal):self.review(p,expected_revision=1)
        later=self.pin('pin-new-native-output');self.assertNotEqual(later['id'],p['id'])
        out2=self.review(later,expected_revision=1);self.assertEqual(out2['id'],out['id']);self.assertEqual(out2['revision'],2)
        self.assertEqual(self.app.record(out['id'],1)['body']['description'],'A guide to original evidence.')
        self.assertEqual(self.app.record(p['id'])['native_output']['design']['summary'],'A guide to original evidence.')
    def test_generic_route_cannot_forge_or_strip_provenance(self):
        p=self.pin();out=self.review(p);r=self.app.record(out['id'])
        for body in [r['body'],{k:v for k,v in r['body'].items() if k not in {'schema','native_projection'}}]:
            with self.assertRaises(Refusal):self.app.save_record({'id':r['id'],'expected_revision':1,'kind':'card_design','title':r['title'],'body':body,'source_refs':r['source_refs']},'generic-native-edit')
    def test_zero_multiple_pages_share_one_native_source_read(self):
        self.run['cards']=[];self.save_run();self.assertEqual(native.designs(self.app.sources,RID)['items'],[])
        self.run['cards']=[{**self.card,'id':'card-'+str(i)} for i in range(13)];self.save_run()
        with patch.object(native,'read_file',wraps=native.read_file) as read:
            page=native.designs(self.app.sources,RID);self.assertEqual(read.call_count,2)
        self.assertEqual(len(page['items']),12);self.assertEqual(page['next_offset'],12);self.assertEqual(len(native.designs(self.app.sources,RID,12)['items']),1)
    def test_external_v2_offline_and_oversized_have_explicit_outcomes(self):
        external=self.root/'external';store=external/'Hapa-Avatar-Builder/HellWeek';cards=store/'runs-v2'/RID/'cards';cards.mkdir(parents=True)
        (self.root/'storage.json').write_text(json.dumps({'mount':str(external),'volumeUUID':'fixture-volume'}));(store/'store.json').write_text(json.dumps({'volumeUUID':'fixture-volume','storeId':'hapa-avatar-builder-hell-week-v1'}))
        self.run['schema']='hapa.builder-hell-week.v2';self.save_run();(cards/'000000000000.json').write_text(json.dumps({**self.card,'sourceSpans':[{'start':4,'end':20}]}))
        d=native.selected(self.app.sources,RID,0);self.assertEqual(d['raw']['source']['spans'],[{'start':4,'end':20}])
        (store/'store.json').unlink()
        self.assertIn('error',native.designs(self.app.sources,RID)['items'][0])
        self.run['schema']='hapa.builder-hell-week.v1';self.design['future_field']='x'*140000;self.save_run()
        with self.assertRaises(Refusal) as e:native.selected(self.app.sources,RID,0)
        self.assertEqual(e.exception.code,'native_design_limit')
    def test_dreamer_imports_reuse_original_instead_of_new_candidates(self):
        ref={'id':'record:existing','revision':1,'digest':'exact-original'}
        self.card['reviewedDesign']={'sourceOwner':'hapa-dreamer','source':ref};self.save_run()
        self.assertEqual(native.selected(self.app.sources,RID,0)['existing_design'],ref)
        with self.assertRaises(Refusal) as e:self.pin()
        self.assertEqual(e.exception.code,'already_reviewed_design')
        self.assertEqual(self.app.records(kind='card_candidate')['items'],[])

    def test_cli_catalog_and_pin(self):
        from dreamer.__main__ import main
        output=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'native-card-runs']),contextlib.redirect_stdout(output):self.assertEqual(main(),0)
        self.assertEqual(json.loads(output.getvalue())['items'][0]['id'],RID)
        self.app.refresh(['builder-cards'],'native-catalog-refresh');self.assertEqual(len(self.app.evidence()['items']),1)

if __name__=='__main__':unittest.main()
