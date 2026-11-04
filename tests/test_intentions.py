import copy
import unittest
import test_domain as fixtures
from dreamer.service import Dreamer
from dreamer.store import Refusal
from dreamer.intentions import SECTIONS


class IntentionTests(unittest.TestCase):
    setUp=fixtures.DomainTests.setUp
    tearDown=fixtures.DomainTests.tearDown

    def goal(self,**changes):
        body={'text':'Preserve source-linked memory.','subject':'Fixture source','objective_type':'intention','basis':'source_declared','status':'active','known_at':'2026-01-01T00:00:00Z','time_note':'Fixture declaration date.','author':'Fixture reviewer','priority':None,'deadline':None}
        body.update(changes)
        return {'kind':'goal','title':'Remember with evidence','body':body,'source_refs':[self.ref]}

    def review(self,goal):
        sections={k:{'disposition':'no_evidence_in_selection','reason':'This selection does not establish it; no absence claim.','claims':[]} for k in SECTIONS}
        sections['intended']={'disposition':'documented','claims':[{'text':'Keep source evidence.','basis':'source_report','observed_at':'2026-01-01T00:00:00Z','time_note':'Fixture source date.','source_refs':[self.ref]}]}
        return {'kind':'history_review','title':'Scoped history comparison','source_refs':[self.ref], 'body':{'selection':'One source declaration; no deployment scope.','author':'Fixture reviewer','as_of':'2026-02-01T00:00:00Z','time_note':'Retrospective source inspection.','retrospective':True,'objectives':[{'id':goal['id'],'revision':1}],'sections':sections}}

    def test_human_intention_requires_original_human_evidence(self):
        with self.assertRaises(Refusal) as e:self.app.save_record(self.goal(basis='human_stated'),'human-from-summary')
        self.assertEqual(e.exception.code,'human_source_required')
        for basis in ['source_declared','inferred']:
            result=self.app.save_record(self.goal(basis=basis),'goal-basis-'+basis)
            self.assertEqual(self.app.record(result['id'])['body']['basis'],basis)

    def test_editions_pin_prior_intention_and_report_newer_status(self):
        goal=self.app.save_record(self.goal(),'goal-edition-one');payload=self.review(goal)
        review=self.app.save_record(payload,'review-first');self.assertEqual(review,self.app.save_record(payload,'review-first'))
        update=self.goal(status='superseded',change_reason='The source direction changed.',change_evidence=[self.ref]);update.update(id=goal['id'],expected_revision=1)
        self.app.save_record(update,'goal-edition-two')
        app=Dreamer(self.data);detail=app.record(review['id']);self.assertEqual(detail['body']['objectives'][0]['digest'],goal['digest'])
        self.assertEqual(detail['objective_states'][0]['applicability'],'newer_intention_requires_review')
        self.assertEqual(detail['objective_states'][0]['current_status'],'superseded')
        self.assertEqual(app.record(goal['id'],1)['body']['status'],'active')
        self.assertTrue(app.store.verify_history()['ok'])

    def test_changes_need_explanation_citation_and_current_revision(self):
        goal=self.app.save_record(self.goal(),'goal-before-change');payload=self.goal(status='abandoned');payload.update(id=goal['id'],expected_revision=1)
        with self.assertRaises(Refusal):self.app.save_record(payload,'uncited-abandon')
        payload['body'].update(change_reason='Changed direction.',change_evidence=[self.ref]);self.app.save_record(payload,'cited-abandon')
        with self.assertRaises(Refusal):self.app.save_record(payload,'stale-abandon')
        self.assertEqual(self.app.record(goal['id'])['body']['status'],'abandoned')

    def test_incomplete_uncited_and_report_promoted_to_observation_refuse(self):
        goal=self.app.save_record(self.goal(),'goal-for-validation');base=self.review(goal)
        variants=[]
        p=copy.deepcopy(base);del p['body']['sections']['patterns'];variants.append(p)
        p=copy.deepcopy(base);p['body']['sections']['intended']['claims'][0]['source_refs']=[];variants.append(p)
        p=copy.deepcopy(base);p['body']['sections']['observed_results']=p['body']['sections']['intended'];variants.append(p)
        p=copy.deepcopy(base);p['body']['objectives'][0]['digest']='wrong';variants.append(p)
        for i,p in enumerate(variants):
            with self.assertRaises(Refusal):self.app.save_record(p,'invalid-review-'+str(i))
        base['body']['sections']['observed_results']={'disposition':'documented','claims':[{'text':'The exact selected file retains the declaration.','basis':'direct_observation','source_refs':[self.ref],'observed_at':'2026-02-01T00:00:00Z','time_note':'Read time, not deployment.','verification':{'verifier':'Fixture reviewer','method':'Read exact source.','scope':'One file.','limitations':'No runtime or user acceptance.'}}]}
        saved=self.app.save_record(base,'valid-observation');self.assertIn('not_execution_permission',self.app.record(saved['id'])['body']['authority'])

    def test_retrospective_label_is_required_for_later_or_unknown_evidence(self):
        goal=self.app.save_record(self.goal(),'goal-time');p=self.review(goal);p['body']['retrospective']=False;p['body']['as_of']='2025-12-31T00:00:00Z'
        with self.assertRaises(Refusal):self.app.save_record(p,'later-goal')
        p['body']['as_of']='2026-02-01T00:00:00Z';p['body']['sections']['intended']['claims'][0]['observed_at']=None
        with self.assertRaises(Refusal):self.app.save_record(p,'unknown-claim-time')
        p['body']['retrospective']=True;self.app.save_record(p,'retrospective-unknown')
        bad=self.goal(priority={'value':'P0','known_at':None,'time_note':'Unknown','source_refs':[]})
        with self.assertRaises(Refusal):self.app.save_record(bad,'unsourced-priority')

    def test_restriction_propagates_through_pinned_goal_not_only_review_sources(self):
        goal=self.app.save_record(self.goal(),'goal-private');p=self.review(goal)
        # A separate review source means its own direct sources remain available.
        self.source.write_text('A second observation.');self.app.refresh(['source'],'new-review-source');second=self.app.evidence()['items'][0]['id']
        p['source_refs']=[second];p['body']['sections']['intended']['claims'][0]['source_refs']=[second]
        review=self.app.save_record(p,'review-private-goal')
        self.app.store.mutation('restrict-goal-source',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        with self.assertRaises(Refusal):self.app.record(review['id'])
        self.assertEqual(self.app.records('history_review')['items'][0]['title'],'Restricted authored record')
        self.assertNotIn('history_review',self.app.context()['latest_by_kind'])


if __name__=='__main__':unittest.main()
