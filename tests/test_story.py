import copy
import unittest
import test_domain as fixtures
from dreamer.store import Refusal
from dreamer.service import Dreamer

class StoryTests(unittest.TestCase):
    setUp=fixtures.DomainTests.setUp
    tearDown=fixtures.DomainTests.tearDown
    record=fixtures.DomainTests.record
    def base(self):return {'author':'Fixture reviewer','authored_at':'2026-11-04T00:00:00Z','time_note':'Authored now; source times remain separate.'}
    def frame(self):
        r=self.app.save_record(fixtures.DomainTests.record(self),'story-seed-record')
        body={**self.base(),**{k:'Scoped '+k for k in ['purpose','participants','tensions','causal_hypotheses','milestones','constraints','next_chapters']},'alternatives':['Alternative causal explanation.'],'layer':'interpretive','review_state':'draft','nodes':[{'key':'a','target':{'kind':'evidence','id':self.ref}},{'key':'b','target':{'kind':'record','id':r['id'],'revision':1}}],'edges':[{'source':'b','target':'a','relation':'derived_from','layer':'interpretive','basis':'inference','source_refs':[self.ref],'author':'Fixture reviewer','at':None,'time_note':'Unknown event time.','confidence_basis':'One exact source.'}]}
        return {'kind':'story_frame','title':'Evidence survives','source_refs':[self.ref],'body':body}
    def gap(self):return {'kind':'gap','title':'What remains unknown?','source_refs':[self.ref],'body':{**self.base(),'question':'Does the capability work?','decision':'Whether to reuse it.','known':'There is a declaration.','closure_evidence':'A current observed outcome.','owner':'Fixture owner','priority':'P1','priority_reason':'Blocks selection.','route':'local_inspection','gap_type':'untested_capability','alternatives':['It works.','It is only declared.'],'conflict_refs':[],'targets':[{'kind':'evidence','id':self.ref}],'status':'open'}}
    def brief(self,gap):return {'kind':'research_brief','title':'Verify the capability','source_refs':[self.ref],'body':{**self.base(),**{k:'Bounded '+k for k in ['question','hypothesis','alternatives','decision','scope','exclusions','privacy','model','quality_bar','stop_conditions']},'gap':{'kind':'record','id':gap['id'],'revision':1},'source_policy':{'local_sources':['source'],'external_research':False,'primary_source_rule':'Use original source.'},'allowance':{'seconds':300,'max_cost_usd':0,'deadline':'2026-11-05T00:00:00Z'},'passes':[{'purpose':'Inspect','uncertainty':'Implementation versus declaration','useful_stop':'Exact outcome found or source unavailable.'}]}}
    def test_frame_has_exact_identity_graphify_shape_and_replay(self):
        p=self.frame();r=self.app.save_record(p,'story-first-save');self.assertEqual(r,self.app.save_record(p,'story-first-save'))
        b=Dreamer(self.data).record(r['id'])['body'];g=b['graph'];self.assertEqual(g['schema'],'hapa.graph.fragment.v1');self.assertEqual(len(g['nodes']),2);self.assertEqual(g['edges'][0]['target'],g['nodes'][0]['id']);self.assertEqual(b['canon'],'not_promoted')
        self.assertEqual(self.source.read_text(),'A recorded intention: keep useful evidence and preserve corrections.\n')
    def test_cycles_missing_targets_and_uncited_edges_refuse(self):
        p=self.frame();v=copy.deepcopy(p);v['body']['edges'].append({**v['body']['edges'][0],'source':'a','target':'b'})
        with self.assertRaises(Refusal) as e:self.app.save_record(v,'cycle-rejected')
        self.assertEqual(e.exception.code,'derivation_cycle')
        for i,mutation in enumerate([lambda b:b['nodes'][0].update(target={'kind':'evidence','id':'label only'}),lambda b:b['edges'][0].update(source_refs=[])]):
            v=copy.deepcopy(p);mutation(v['body'])
            with self.assertRaises(Refusal):self.app.save_record(v,'bad-story-'+str(i))
        p['body']['edges'][0]['relation']='overlaps';p['body']['edges'].append({**p['body']['edges'][0],'source':'a','target':'b'});self.app.save_record(p,'cyclic-related-allowed')
    def test_creative_acceptance_cannot_change_facts_or_canon(self):
        p=self.frame();p['body'].update(layer='lore',review_state='accepted_creative');p['body']['edges'][0].update(layer='lore',basis='creative');r=self.app.save_record(p,'creative-frame')
        self.assertEqual(self.app.record(r['id'])['body']['canon'],'not_promoted')
        p['body']['layer']='factual'
        with self.assertRaises(Refusal):self.app.save_record(p,'creative-fact-rejected')
    def test_same_titles_do_not_merge_and_run_restrictions_reach_visibility(self):
        first=self.app.save_record(fixtures.DomainTests.record(self),'same-label-first')
        second=self.app.save_record(fixtures.DomainTests.record(self),'same-label-second')
        p=self.frame();p['body']['nodes']=[{'key':key,'target':{'kind':'record','id':r['id'],'revision':1}} for key,r in [('a',first),('b',second)]]
        saved=self.app.save_record(p,'same-label-frame');nodes=self.app.record(saved['id'])['body']['graph']['nodes']
        self.assertEqual(nodes[0]['label'],nodes[1]['label']);self.assertNotEqual(nodes[0]['id'],nodes[1]['id'])
        design=self.app.save_record(fixtures.DomainTests.card(self),'run-design')
        cardset=self.app.save_record(fixtures.DomainTests.record(self,'card_set',{'members':[{'id':design['id'],'revision':1}]}),'run-set-first')
        run=self.app.prepare_card_run({'set_id':cardset['id'],'set_revision':1,'model':'fixture','purpose':'Prepared only'},'run-prepare')
        self.source.write_text('Separate evidence about the investigation.');self.app.refresh(['source'],'run-separate-source');other=self.app.evidence()['items'][0]['id']
        p=self.frame();p['source_refs']=[other];p['body']['nodes']=[{'key':'a','target':{'kind':'run','id':run['run_id']}}];p['body']['edges']=[]
        frame=self.app.save_record(p,'run-dependent-frame')
        self.app.store.mutation('withdraw-run-design-source',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        with self.assertRaises(Refusal):self.app.record(frame['id'])
        from dreamer.visibility import snapshot
        audit=snapshot(self.app);self.assertTrue(any(x['id']==frame['id'] for x in audit['affected']))
    def test_gap_requires_action_closure_and_conflict_sides(self):
        p=self.gap();p['body']['gap_type']='contradiction'
        with self.assertRaises(Refusal):self.app.save_record(p,'one-sided-conflict')
        self.source.write_text('A conflicting source declaration.');self.app.refresh(['source'],'second-conflict-source');other=self.app.evidence()['items'][0]['id'];p['source_refs'].append(other);p['body']['conflict_refs']=[self.ref,other]
        r=self.app.save_record(p,'two-sided-conflict');p.update(id=r['id'],expected_revision=1);p['body'].update(change_reason='Reassessed.',conflict_refs=[other])
        with self.assertRaises(Refusal):self.app.save_record(p,'erase-conflict-refused')
        p=self.gap();p['body']['status']='resolved'
        with self.assertRaises(Refusal):self.app.save_record(p,'unsupported-closure')
    def test_brief_is_frozen_bounded_and_inherits_gap_restriction(self):
        gap=self.app.save_record(self.gap(),'research-gap');p=self.brief(gap);r=self.app.save_record(p,'research-brief');body=self.app.record(r['id'])['body'];self.assertEqual(body['execution'],'prepared_not_dispatched')
        edit=copy.deepcopy(p);edit.update(id=r['id'],expected_revision=1);edit['body']['change_reason']='Change scope.'
        with self.assertRaises(Refusal):self.app.save_record(edit,'brief-rewrite-refused')
        for i,mutation in enumerate([lambda b:b.update(passes=b['passes']*4),lambda b:b['allowance'].update(seconds=0),lambda b:b['source_policy'].update(local_sources=['unknown'])]):
            v=copy.deepcopy(p);mutation(v['body'])
            with self.assertRaises(Refusal):self.app.save_record(v,'brief-limit-'+str(i))
        self.app.store.mutation('withdraw-story-source',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        with self.assertRaises(Refusal):Dreamer(self.data).record(r['id'])
        from dreamer.visibility import snapshot
        self.assertGreaterEqual(snapshot(self.app)['counts']['restricted_outputs'],2)
        self.assertTrue(self.app.store.verify_history()['ok'])

if __name__=='__main__':unittest.main()
