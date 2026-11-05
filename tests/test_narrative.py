import json
import unittest
import test_domain as fixtures
from dreamer import narrative as n
from dreamer.store import Refusal
from dreamer.service import Dreamer


class NarrativeTests(unittest.TestCase):
    setUp=fixtures.DomainTests.setUp
    tearDown=fixtures.DomainTests.tearDown

    def payload(self,kind='narrative_entry',**body):
        common={k:'Explicit fixture '+k for k in n.COMMON}
        common.update(schema=n.SCHEMA,period={'start':None,'end':None,'uncertainty':'Undated source; authoring time is different.'},
                      attribution={'author':'Fixture author','agent_instance':None,'model':None,'recipe':'selected-source reading','prompt_ref':None,'narrator':None},links=[])
        if kind=='narrative_entry':common.update({k:'Not established' for k in n.ENTRY},text='A recorded intention, not demonstrated delivery.',layer='factual')
        elif kind=='synopsis':common.update(text='Purpose and progress remain uncertain.',members=[])
        else:common.update(members=[])
        common.update(body)
        return {'kind':kind,'title':'Fixture '+kind,'body':common,'source_refs':[self.ref]}

    def save(self,kind='narrative_entry',key='narrative-entry-001',**body):
        return self.app.save_record(self.payload(kind,**body),key)

    def decide(self,ref,decision='accept',key=None,**extra):
        r=n.detail(self.app,ref['id'],ref['revision'])
        payload={'record':{k:r[k] for k in ['id','revision','digest']},'decision':decision,'author':'Fixture reviewer','reason':'Accepted only for the declared local narrative scope.',
                 'expected_review_seq':r['curation']['review_seq'],'expected_synopsis':r['current_synopsis_selection'],**extra}
        return payload,n.review(self.app,payload,key or ('review-'+ref['id']+'-'+str(ref['revision'])+'-'+decision))

    def test_typed_attribution_unknown_chronology_and_lore_grounding(self):
        factual=self.save()
        with self.assertRaises(Refusal):self.save(key='ungrounded-lore',layer='lore')
        lore=self.save(key='grounded-lore',layer='lore',links=[{'kind':'record','id':factual['id'],'revision':1,'relation':'grounded_sibling'}])
        self.decide(lore)
        body=self.app.record(lore['id'])['body']
        self.assertEqual(body['canon'],'not_promoted');self.assertEqual(body['period']['start'],None)
        self.assertIsNone(body['attribution']['model'])
        self.assertEqual(n.detail(self.app,factual['id'])['backlinks']['items'][0]['id'],lore['id'])
        invalid=self.payload();invalid['body']['attribution'].pop('model')
        with self.assertRaises(Refusal):self.app.save_record(invalid,'missing-attribution')

    def test_interval_normalization_and_invalid_reversal(self):
        r=self.save(period={'start':'2026-01-01T09:00:00-08:00','end':'2026-01-01T18:00:00Z','uncertainty':'Declared interval only.'})
        self.assertEqual(self.app.record(r['id'])['body']['period']['start'],'2026-01-01T17:00:00+00:00')
        with self.assertRaises(Refusal):self.save(key='reversed-period',period={'start':'2026-01-02T00:00:00Z','end':'2026-01-01T00:00:00Z','uncertainty':'Invalid'})

    def test_hierarchy_seal_amendment_and_overlap_union(self):
        entry=self.save();m=lambda r:{'id':r['id'],'revision':r['revision']}
        chapter=self.save('chapter',key='narrative-chapter',members=[m(entry)])
        self.decide(chapter);self.decide(chapter,'seal')
        book=self.save('book',key='narrative-book',members=[m(chapter)])
        volume=self.save('volume',key='narrative-volume',members=[m(book)])
        self.assertEqual(n.detail(self.app,volume['id'])['coverage']['unique_native_identities'],1)
        p=self.payload('chapter',members=[m(entry)],change_reason='Clarify omitted scope.');p.update(id=chapter['id'],expected_revision=1)
        new=self.app.save_record(p,'amended-chapter')
        self.assertEqual(self.app.record(new['id'])['body']['amends']['revision'],1)
        self.assertTrue(n.detail(self.app,chapter['id'],1)['curation']['sealed'])
        self.assertFalse(n.detail(self.app,new['id'],2)['curation']['sealed'])
        self.assertEqual(n.detail(self.app,volume['id'])['coverage']['members'][-1]['id'],entry['id'])
        self.assertEqual(self.app.record(book['id'])['body']['members'],[m(chapter)])

    def test_last_accepted_synopsis_survives_draft_and_501_word_failure(self):
        accepted=self.save('synopsis',key='synopsis-original',text='\u2003'.join(['word']*500))
        self.decide(accepted)
        self.assertEqual(n.current(self.app)['items'][0]['body']['word_count'],500)
        p=self.payload('synopsis',text='Proposed new text with uncertainty.',change_reason='A proposal, not yet accepted.');p.update(id=accepted['id'],expected_revision=1)
        draft=self.app.save_record(p,'synopsis-draft')
        self.assertEqual(n.current(self.app)['selection']['revision'],1)
        self.assertEqual(self.app.overview()['synopsis'][0]['revision'],1)
        self.assertEqual(self.app.context()['latest_synopsis']['revision'],1)
        bad=self.payload('synopsis',text=' '.join(['word']*501),change_reason='Too long');bad.update(id=accepted['id'],expected_revision=2)
        with self.assertRaises(Refusal):self.app.save_record(bad,'synopsis-overlong')
        self.assertEqual(n.current(self.app)['selection']['revision'],1)
        self.decide(draft)
        self.assertEqual(n.current(self.app)['selection']['revision'],2)

    def test_reviewer_conflict_and_synopsis_publication_conflict_are_atomic(self):
        one=self.save('synopsis',key='synopsis-one');two=self.save('synopsis',key='synopsis-two')
        self.decide(one)
        before=self.app.store.verify_history()
        with self.assertRaises(Refusal) as err:self.decide(two,expected_synopsis=None)
        self.assertEqual(err.exception.code,'synopsis_selection_changed')
        with self.assertRaises(Refusal):self.decide(one,'reject',expected_review_seq=0)
        self.assertEqual(before,self.app.store.verify_history())
        p,r=self.decide(one,'reject',key='explicit-withdraw')
        self.assertEqual(n.current(self.app)['state'],'no_accepted_synopsis')
        self.assertEqual(r,n.review(Dreamer(self.data),p,'explicit-withdraw'))

    def test_malformed_member_refuses_without_writing(self):
        before=self.app.store.verify_history()
        for kind in ['synopsis','chapter']:
            with self.assertRaises(Refusal) as error:self.save(kind,key='malformed-'+kind,members=[{'id':[], 'revision':1}])
            self.assertEqual(error.exception.status,400)
        self.assertEqual(before,self.app.store.verify_history())

    def test_withdrawal_hides_current_prose_export_and_related_descendants(self):
        entry=self.save();lore=self.save(key='lore-withdrawal',layer='lore',links=[{'kind':'record','id':entry['id'],'revision':1,'relation':'grounded_sibling'}])
        synopsis=self.save('synopsis',key='synopsis-withdrawal',members=[{'id':entry['id'],'revision':1}]);self.decide(synopsis)
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,))
        cur=n.current(self.app);self.assertEqual(cur['state'],'accepted_unavailable');self.assertEqual(cur['items'],[])
        self.assertEqual(n.catalog(self.app)['items'],[])
        with self.assertRaises(Refusal):self.app.record(lore['id'])
        with self.assertRaises(Refusal):n.export(self.app,{'privacy_scope':'local-private','records':[{'id':synopsis['id'],'revision':1}]})
        raw=json.dumps(n.changes(self.app));self.assertNotIn('Accepted only for',raw)

    def test_legacy_draft_visible_but_cannot_be_accepted_or_downgraded(self):
        old=self.app.save_record({'kind':'synopsis','title':'Legacy','source_refs':[self.ref],'body':{'text':'Old draft.'}},'old-synopsis')
        self.assertEqual(n.current(self.app)['state'],'legacy_unreviewed')
        with self.assertRaises(Refusal):self.decide(old)
        new=self.payload('synopsis',change_reason='Add explicit metadata and review.');new.update(id=old['id'],expected_revision=1)
        revised=self.app.save_record(new,'typed-synopsis')
        self.assertEqual(n.current(self.app)['state'],'no_accepted_synopsis')
        downgraded={'id':old['id'],'expected_revision':2,'kind':'synopsis','title':'Unstructured','source_refs':[self.ref],'body':{'text':'Drop controls.'}}
        with self.assertRaises(Refusal):self.app.save_record(downgraded,'downgrade-refused')
        self.decide(revised)
        self.assertEqual(n.current(self.app)['selection']['revision'],2)

    def test_private_export_exact_manifest_and_changes_cursor_are_read_only(self):
        entry=self.save();book=self.save('chapter',key='export-chapter',members=[{'id':entry['id'],'revision':1}])
        before=self.app.store.verify_history();export=n.export(self.app,{'privacy_scope':'local-private','records':[{'id':book['id'],'revision':1}]})
        self.assertEqual([r['kind'] for r in export['records']],['chapter','narrative_entry'])
        self.assertEqual(len(export['citations']),1);self.assertNotIn('excerpt',export['citations'][0])
        with self.assertRaises(Refusal):n.export(self.app,{'privacy_scope':'public','records':[book]})
        changes=n.changes(self.app,0,1);more=n.changes(self.app,changes['next_cursor'],1)
        self.assertNotEqual(changes['items'][0]['record']['id'],more['items'][0]['record']['id'])
        self.assertEqual(before,self.app.store.verify_history())


if __name__=='__main__':unittest.main()
