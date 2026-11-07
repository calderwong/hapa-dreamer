"""Maintained Narrative uses the existing record, curation and cycle stores."""
import copy
import unittest
from unittest.mock import patch
import test_cycle
from dreamer import cycle,narrative
from dreamer.service import Dreamer
from dreamer.store import Refusal

class NarrativeCycleTests(unittest.TestCase):
    setUp=test_cycle.CycleTests.setUp
    prepare=test_cycle.CycleTests.prepare
    def proposal(self,kind,title,**body):
        b={k:'Selected-source '+k for k in narrative.COMMON}
        b.update(schema=narrative.SCHEMA,attribution={'author':'Fixture author','agent_instance':None,'model':None,'recipe':'Selected cited evidence','prompt_ref':None,'narrator':None},period={'start':None,'end':None,'uncertainty':'Unknown source chronology.'},links=[])
        if kind=='narrative_entry':b.update({k:'Not established in source' for k in narrative.ENTRY},text='A recorded intention, not proof of completion.',layer='factual')
        elif kind=='synopsis':b.update(text='A sourced draft keeps uncertainty visible.',members=[])
        else:b.update(members=[])
        b.update(body)
        return self.app.save_record({'kind':kind,'title':title,'source_refs':[self.ev],'body':b},'proposal-'+title)
    def setup_cycle(self):
        factual=self.proposal('narrative_entry','Factual source')
        lore=self.proposal('narrative_entry','Attributed Lore',layer='lore',text='A bridge remembers its first footing.',links=[{'kind':'record','id':factual['id'],'revision':1,'relation':'grounded_sibling'}])
        rid=self.prepare([{'step':9,'action':'lore_cards','maintain_narrative':True},{'step':10,'action':'card_queue','set_from_stage':9,'model':'fixture-only'},{'step':6,'action':'context'}])
        bundle={'actor':'Fixture author','narrative_record':lore,'cards':[],'no_candidate_reason':'No new distinct Card in this selected passage.'}
        return rid,lore,bundle
    def phase(self,rid):return next(u for u in self.app.run(rid)['units'] if u['stage']=='9')
    def updates(self,lore):
        decisions={};child=lore
        for kind in ['chapter','book','volume','synopsis']:
            child=self.proposal(kind,'Proposed '+kind,members=[{'id':child['id'],'revision':child['revision']}])
            decisions[kind]={'disposition':'proposed','record':child,'reason':'Preserve this meaningful change with exact source membership.'}
        return {'actor':'Fixture reviewer','decisions':decisions}
    def accept(self,ref):
        r=narrative.detail(self.app,ref['id'],ref['revision'])
        return narrative.review(self.app,{'record':{k:r[k] for k in ['id','revision','digest']},'decision':'accept','author':'Fixture reviewer','reason':'Local selected narrative only.','expected_review_seq':r['curation']['review_seq'],'expected_synopsis':r['current_synopsis_selection']},'accept-'+ref['id'])
    def test_typed_lore_hierarchy_synopsis_and_context_in_one_cycle(self):
        old=self.proposal('synopsis','Earlier accepted synopsis');self.accept(old)
        rid,lore,bundle=self.setup_cycle();a=cycle.advance(self.app,{'run_id':rid,'step':9,'bundle':bundle},'save-lore-consideration')
        self.assertIsNone(a['accepted_step']);self.assertEqual(self.phase(rid)['status'],'pending')
        self.assertEqual(self.app.record(lore['id'])['revision'],1)
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':10},'premature-queue')
        updates=self.updates(lore)
        a=cycle.advance(self.app,{'run_id':rid,'step':9,'narrative_proposals':updates},'link-narrative-proposals')
        self.assertEqual(a['accepted_step'],9);self.assertEqual(len(a['outputs']),5)
        self.assertEqual(narrative.current(self.app)['selection']['id'],old['id'])
        self.assertTrue(all(e['curation']=='unreviewed' for e in self.app.run(rid)['narrative_review_state']['editions']))
        self.accept(lore);self.accept(updates['decisions']['synopsis']['record'])
        cycle.advance(self.app,{'run_id':rid,'step':10},'record-no-card')
        result=cycle.advance(self.app,{'run_id':rid,'step':6},'maintained-context')
        context=self.app.record(result['outputs'][0]['id'])['body']
        self.assertEqual(result['state'],'completed_for_scope')
        self.assertEqual(context['narrative_review_snapshot']['accepted_synopsis']['id'],updates['decisions']['synopsis']['record']['id'])
        self.assertEqual(next(s for s in context['stages'] if s['step']==9)['narrative_proposals']['actor'],'Fixture reviewer')
        self.assertEqual({self.app.record(o['id'],o['revision'])['kind'] for o in context['outputs']},{'narrative_entry','chapter','book','volume','synopsis'})
        self.assertEqual(self.phase(rid)['result']['narrative_proposals']['decisions'],{k:{**v,'record':next(o for o in a['outputs'] if o['kind']==k)} for k,v in updates['decisions'].items()})
        # The cycle projects new reviews, but its saved handoff remains dated.
        frozen=copy.deepcopy(context['narrative_review_snapshot'])
        chapter=updates['decisions']['chapter']['record'];self.accept(chapter)
        self.assertEqual(self.app.record(result['outputs'][0]['id'])['body']['narrative_review_snapshot'],frozen)
        current=next(e for e in self.app.run(rid)['narrative_review_state']['editions'] if e['record']['id']==chapter['id'])
        self.assertEqual(current['curation'],'accept')
    def test_two_interrupted_proposal_links_preserve_lore_and_replay(self):
        rid,lore,bundle=self.setup_cycle();cycle.advance(self.app,{'run_id':rid,'bundle':bundle},'first-phase')
        updates=self.updates(lore);before=self.app.store.verify_history();outputs=copy.deepcopy(self.phase(rid)['result']['outputs']);original=self.app.store.event
        def stop(db,typ,payload,key):
            if typ=='cycle.unit_accepted':raise RuntimeError('interrupted before narrative proposal commit')
            return original(db,typ,payload,key)
        for _ in range(2):
            with patch.object(self.app.store,'event',side_effect=stop):
                with self.assertRaises(RuntimeError):cycle.advance(self.app,{'run_id':rid,'narrative_proposals':updates},'finish-proposals')
            self.app=Dreamer(self.data);original=self.app.store.event
            self.assertEqual(self.phase(rid)['result']['outputs'],outputs);self.assertEqual(self.app.store.verify_history(),before)
        p={'run_id':rid,'narrative_proposals':updates};a=cycle.advance(self.app,p,'finish-proposals')
        self.assertEqual(cycle.advance(self.app,p,'finish-proposals'),a)
        self.assertEqual(self.phase(rid)['result']['attempts'],2)
    def test_explicit_no_change_decisions_do_not_create_empty_hierarchy(self):
        rid,lore,bundle=self.setup_cycle();cycle.advance(self.app,{'run_id':rid,'bundle':bundle},'no-change-lore')
        decisions={kind:{'disposition':'unchanged','reason':'No boundary or synopsis change justified by this selected evidence.'} for kind in ['chapter','book','volume','synopsis']}
        a=cycle.advance(self.app,{'run_id':rid,'narrative_proposals':{'actor':'Fixture reviewer','decisions':decisions}},'no-change-proposals')
        self.assertEqual(len(a['outputs']),1);self.assertEqual(self.app.records(kind='chapter')['items'],[])
    def test_legacy_lore_and_incomplete_proposals_refuse_without_losing_work(self):
        rid,lore,bundle=self.setup_cycle();bad={**bundle,'narrative_record':None,'narrative':self.narrative}
        before=self.app.store.verify_history()
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'bundle':bad},'reject-legacy')
        self.assertEqual(self.app.store.verify_history(),before)
        cycle.advance(self.app,{'run_id':rid,'bundle':bundle},'typed-lore')
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'narrative_proposals':{'actor':'Fixture','decisions':{}}},'reject-incomplete')
        self.assertEqual(self.phase(rid)['result']['narrative_phase'],'awaiting_proposals')
        self.assertEqual(len(self.phase(rid)['result']['outputs']),1)
