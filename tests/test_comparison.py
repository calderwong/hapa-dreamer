import contextlib,copy,io,json,unittest
from unittest.mock import patch
import test_domain
from dreamer import comparison
from dreamer.store import Refusal,encoded,now

class ComparisonTests(unittest.TestCase):
    card=test_domain.DomainTests.card
    record=test_domain.DomainTests.record
    def setUp(self):
        test_domain.DomainTests.setUp(self);self.addCleanup(self.tmp.cleanup)
        self.members=[]
        for n in range(2):
            p=self.card();p['title']='Card '+str(n);p['body']['name']=p['title'];r=self.app.save_record(p,'comparison-design-'+str(n));self.members.append({'id':r['id'],'revision':1})
        self.cardset=self.app.save_record({'kind':'card_set','title':'Two Cards','body':{'members':self.members}},'comparison-two-set')
        self.a=self.prepare('model-a','comparison-first')
    def prepare(self,model,key,**extra):return self.app.prepare_card_run({'set_id':self.cardset['id'],'set_revision':1,'model':model,'settings':{'width':1024,'height':1536},**extra},key)['run_id']
    def outputs(self,rid,model):
        with self.app.store.connect(write=True) as db:
            for n,m in enumerate(self.members):
                q=db.execute('SELECT body FROM queue WHERE id=?',(rid+':'+m['id'],)).fetchone();b=json.loads(q[0]);b['owner_receipt']={'owner':'fixture-owner','run_id':'fixture-'+model,'observed_at':now(),'id':'native-'+str(n),'state':'saved','image':{'sha256':model+str(n)},'registration':{'custodyState':'fixture-origin'}}
                db.execute('UPDATE queue SET body=?,state=? WHERE id=?',(encoded(b),'owner_registered_candidate',rid+':'+m['id']))
    def test_two_cards_two_models_preserve_outputs_and_diff(self):
        b=self.prepare('model-b','comparison-second',parent_run=self.a,settings={'width':1024,'height':1536,'seed':7});self.outputs(self.a,'model-a');self.outputs(b,'model-b')
        d=comparison.compare(self.app,self.a,b);self.assertEqual(len(d['rows']),2);self.assertTrue(d['changes']['model']['changed']);self.assertEqual(d['changes']['settings'][0]['name'],'seed')
        for row in d['rows']:
            self.assertEqual(row['left']['prompt_digest'],row['right']['prompt_digest']);self.assertNotEqual(row['left']['owner_receipt']['image'],row['right']['owner_receipt']['image']);self.assertEqual(row['left']['cost']['state'],'unknown')
        self.assertEqual(self.app.run(b)['manifest']['parent_run'],self.a)
    def test_subset_then_rerun_keeps_subset_and_omission_visible(self):
        b=self.prepare('model-b','subset-comparison',parent_run=self.a,member_ids=[self.members[0]['id']]);d=comparison.compare(self.app,self.a,b)
        self.assertEqual(d['changes']['omitted'],[self.members[1]['id']]);self.assertIsNone(d['rows'][1]['right'])
        c=self.prepare('model-c','subset-child-again',parent_run=b);self.assertEqual(len(self.app.run(c)['manifest']['members']),1)
        with self.assertRaises(Refusal):self.prepare('model-c','invalid-readd-omitted',parent_run=b,member_ids=[m['id'] for m in self.members])
        for ids in [[],['missing'],[self.members[0]['id']]*2]:
            with self.assertRaises(Refusal):self.prepare('model-b','bad-subset-'+str(len(ids)),parent_run=self.a,member_ids=ids)
    def test_prompt_edit_requires_explicit_branch_and_retains_old_prompt(self):
        original=self.app.record(self.members[0]['id']);body=copy.deepcopy(original['body']);body['image_prompt']='A revised image direction.'
        edited=self.app.save_record({'id':original['id'],'expected_revision':1,'title':original['title'],'kind':'card_design','body':body,'source_refs':original['source_refs']},'explicit-prompt-edition')
        changed=self.app.save_record({'kind':'card_set','title':'Edited branch','body':{'members':[{'id':edited['id'],'revision':2},self.members[1]]}},'branch-set-edition')
        with self.assertRaises(Refusal):self.prepare('model-b','unexplained-branch',parent_run=self.a,set_id=changed['id'])
        b=self.prepare('model-b','explained-branch',parent_run=self.a,set_id=changed['id'],branch_reason='Compare a deliberate alternate image direction.')
        d=comparison.compare(self.app,self.a,b);self.assertTrue(d['changes']['designs'][0]['prompt_changed']);self.assertNotEqual(d['rows'][0]['left']['prompt'],d['rows'][0]['right']['prompt']);self.assertEqual(d['right']['branch']['mode'],'design_branch')
    def test_reviews_preserve_receipt_edition_and_reject_stale_or_generic_write(self):
        b=self.prepare('model-b','review-comparison',parent_run=self.a);d=comparison.compare(self.app,self.a,b);p={'left_run':self.a,'right_run':b,'comparison_digest':d['comparison_digest'],'author':'Fixture','reason':'No artwork yet; retain both planned variants.','preferred_run':None}
        r=comparison.review(self.app,p,'save-comparison-review');self.assertEqual(r,comparison.review(self.app,p,'save-comparison-review'));self.outputs(b,'model-b')
        self.assertEqual(r,comparison.review(self.app,p,'save-comparison-review'))
        fresh=comparison.compare(self.app,self.a,b);self.assertFalse(fresh['reviews'][0]['matches_current_outputs'])
        with self.assertRaises(Refusal):comparison.review(self.app,p,'stale-comparison-review')
        saved=self.app.record(r['id']);self.assertEqual(saved['body']['comparison_digest'],d['comparison_digest']);self.assertIsNone(saved['body']['output_commitments'][b][0]['owner_receipt'])
        with self.assertRaises(Refusal):self.app.save_record({'kind':'card_comparison_review','title':'Forged','body':saved['body']},'forged-comparison-review')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,))
        with self.assertRaises(Refusal):self.app.record(r['id'])
        with self.assertRaises(Refusal):comparison.compare(self.app,self.a,b)
    def test_cli_parity_and_atomic_failure(self):
        from dreamer.__main__ import main
        b=self.prepare('model-b','cli-comparison',parent_run=self.a);output=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'compare-card-runs',self.a,b]),contextlib.redirect_stdout(output):self.assertEqual(main(),0)
        self.assertEqual(len(json.loads(output.getvalue())['rows']),2)
        before=self.app.store.verify_history();base=self.app.store.event
        def fail(db,kind,p,key):
            if kind=='card_run.prepared':raise RuntimeError('interrupt before commit')
            return base(db,kind,p,key)
        for _ in range(2):
            with patch.object(self.app.store,'event',side_effect=fail):
                with self.assertRaises(RuntimeError):self.prepare('model-c','interrupted-comparison',parent_run=self.a)
            self.assertEqual(before,self.app.store.verify_history())
        c=self.prepare('model-c','interrupted-comparison',parent_run=self.a);self.assertEqual(c,self.prepare('model-c','interrupted-comparison',parent_run=self.a))
