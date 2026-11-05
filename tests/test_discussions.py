import copy,json,unittest
from unittest.mock import patch
import test_discovery
from dreamer import discussions as d
from dreamer.store import Refusal
from dreamer.service import Dreamer

class DiscussionTests(unittest.TestCase):
    def setUp(self):
        self.f=test_discovery.DiscoveryTests();self.f.setUp();self.addCleanup(self.f.doCleanups);self.app=self.f.app
        self.left=self.f.ref
        self.f.source.write_text('Another captured passage with a different claim.');self.app.refresh(['fixture'],'second-discussion-source')
        self.right=self.app.evidence()['items'][0]['id']
        with self.app.store.connect(write=True) as db:
            db.execute("UPDATE evidence SET kind='turn_message' WHERE id IN (?,?)",(self.left,self.right))
        self.work=self.app.save_record({'kind':'narrative_entry','title':'A qualified comparison','source_refs':[self.left,self.right],'body':{'text':'Both passages were considered, without claiming they agree.','layer':'interpretive'}},'co-cited-work')

    def suggestion(self):return d.suggestions(self.app,self.left)['items'][0]
    def payload(self):
        s=self.suggestion()
        return {'id':s['id'],'kind':'discussion_link','title':'Possible related passages','source_refs':[self.left,self.right],
            'body':{'endpoints':[{'kind':'evidence','id':i} for i in [self.left,self.right]],'supporting_records':[{'kind':'record',**self.work}],
                'basis':'co_citation','author':'Fixture proposer','authored_at':None,'reason':s['reason'],'uncertainty':s['uncertainty'],'review_state':'proposed'}}
    def proposal(self):
        p=self.payload();p['body']['supporting_records']=[{'kind':'record','id':self.work['id'],'revision':self.work['revision'],'digest':self.work['digest']}]
        return p
    def decision(self,r,state):
        p={'id':r['id'],'kind':'discussion_link','title':r['title'],'source_refs':r['source_refs'],'expected_revision':r['revision'],'body':copy.deepcopy(r['body'])}
        p['body'].update(review_state=state,review={'author':'Fixture reviewer','at':None,'reason':'Preserve a useful navigation link, without claiming agreement.'},change_reason='Changed local navigation assessment.')
        return p

    def test_suggestions_are_read_only_and_exactly_cited(self):
        before=self.app.store.verify_history();r=d.suggestions(self.app,self.left)
        self.assertEqual(r['total'],1);s=r['items'][0];self.assertEqual(s['related']['id'],self.right)
        self.assertEqual(s['supporting_record']['revision'],1);self.assertIsNone(s['related']['actor']);self.assertIn('not prove',s['uncertainty'])
        self.assertEqual(self.app.store.verify_history(),before)
        # Choosing the other endpoint yields the same symmetric proposal identity.
        self.assertEqual(d.suggestions(self.app,self.right)['items'][0]['id'],s['id'])

    def test_proposal_review_and_rejection_preserve_prior_editions_and_replay(self):
        p=self.proposal();s=self.app.save_record(p,'discussion-proposal')
        self.assertEqual(self.app.save_record(p,'discussion-proposal'),s)
        first=self.app.record(s['id']);a=self.decision(first,'accepted');self.app.save_record(a,'discussion-accept')
        accepted=self.app.record(s['id']);b=self.decision(accepted,'rejected');self.app.save_record(b,'discussion-reject')
        app=Dreamer(self.f.data);current=app.record(s['id']);self.assertEqual(current['body']['review_state'],'rejected')
        self.assertEqual(app.record(s['id'],1)['body']['review_state'],'proposed');self.assertEqual(app.record(s['id'],2)['body']['review_state'],'accepted')
        self.assertEqual(len(current['history']),3);self.assertEqual(current['body']['reason'],first['body']['reason'])
        self.assertEqual(d.suggestions(app,self.left)['items'][0]['existing_review']['review_state'],'rejected')
        self.assertEqual(app.save_record(b,'discussion-reject')['revision'],3)
        with self.assertRaises(Refusal):app.save_record(a,'stale-review')

    def test_proposal_evidence_identity_and_authorship_cannot_be_rewritten_by_review(self):
        p=self.proposal();s=self.app.save_record(p,'frozen-link');r=self.app.record(s['id'])
        for i,(field,value) in enumerate([('author','Someone else'),('reason','Different original reason'),('uncertainty','Certain'),('endpoints',r['body']['endpoints'][::-1]),('supporting_records',[])]):
            changed=self.decision(r,'accepted');changed['body'][field]=value
            with self.assertRaises(Refusal):self.app.save_record(changed,'alter-proposal-'+str(i))
        self.assertEqual(self.app.record(s['id'])['revision'],1)

    def test_uncited_or_unsupported_or_preaccepted_links_refuse(self):
        for i,mutate in enumerate([lambda p:p['body'].update(review_state='accepted'),lambda p:p['body'].update(supporting_records=[]),lambda p:p.update(source_refs=[self.left]),lambda p:p['body'].update(endpoints=[{'kind':'evidence','id':self.left}]*2),lambda p:p['body'].update(basis='same_human_proven')]):
            p=self.proposal();mutate(p)
            with self.assertRaises(Refusal):self.app.save_record(p,'invalid-link-'+str(i))
        p=self.proposal();p['body']['supporting_records']=[{'kind':'record','id':self.f.entry['id'],'revision':1}]
        with self.assertRaises(Refusal):self.app.save_record(p,'false-co-citation')
        p=self.proposal();p['body']['endpoints'][0]['revision']='forged'
        with self.assertRaises(Refusal):self.app.save_record(p,'forged-endpoint-revision')

    def test_withdrawal_omits_suggestions_and_restricts_existing_reviews(self):
        s=self.app.save_record(self.proposal(),'withdraw-link')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.right,))
        r=d.suggestions(self.app,self.left);self.assertEqual(r['items'],[]);self.assertTrue(r['visibility']['excluded'])
        self.assertNotIn('A qualified comparison',json.dumps(r));self.assertNotIn('Another captured passage',json.dumps(r))
        with self.assertRaises(Refusal):self.app.record(s['id'])
        listed=self.app.records('discussion_link')['items'][0];self.assertTrue(listed['restricted_sources']);self.assertNotIn('reason',listed['body'])

    def test_review_changes_invalidate_suggestion_continuation(self):
        for n in range(2):
            source_text='Another source '+str(n)
            self.f.source.write_text(source_text);self.app.refresh(['fixture'],'more-discussion-'+str(n))
            ref=self.app.evidence(query=source_text)['items'][0]['id']
            with self.app.store.connect(write=True) as db:db.execute("UPDATE evidence SET kind='turn_message' WHERE id=?",(ref,))
            self.app.save_record({'kind':'narrative_entry','title':'Another comparison'+str(n),'source_refs':[self.left,ref],'body':{'text':'Related citations.','layer':'interpretive'}},'extra-co-citation-'+str(n))
        a=d.suggestions(self.app,self.left,limit=1);self.assertEqual(a['total'],3)
        b=d.suggestions(self.app,self.left,after=1,limit=1,watermark=a['watermark']);self.assertNotEqual(a['items'][0]['id'],b['items'][0]['id'])
        self.app.save_record(self.proposal(),'changed-suggestion-state')
        with self.assertRaises(Refusal):d.suggestions(self.app,self.left,after=1,limit=1,watermark=a['watermark'])

    def test_existing_links_cannot_generate_their_own_corroboration(self):
        self.app.save_record(self.proposal(),'not-independent')
        self.assertEqual(d.suggestions(self.app,self.left)['total'],1)
        p=self.proposal();p['body'].update(basis='authored_inference',supporting_records=[]);p['id']='discussion:authored'
        self.app.save_record(p,'authored-link');self.assertEqual(d.suggestions(self.app,self.left)['total'],1)

    def test_repeated_citations_group_by_pair_and_do_not_reset_rejected_decision(self):
        saved=self.app.save_record(self.proposal(),'group-proposal');r=self.app.record(saved['id'])
        self.app.save_record(self.decision(r,'rejected'),'group-reject')
        self.app.save_record({'kind':'narrative_entry','title':'Another citation is not another vote','source_refs':[self.left,self.right],'body':{'text':'Same pair cited again.','layer':'interpretive'}},'repeat-citation')
        result=d.suggestions(self.app,self.left);self.assertEqual(result['total'],1)
        self.assertEqual(result['items'][0]['existing_review']['review_state'],'rejected')
        self.assertEqual(len(result['items'][0]['additional_supporting_records']),1)
