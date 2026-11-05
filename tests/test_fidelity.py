import unittest
import test_narrative as fixture
from dreamer import narrative as n
from dreamer.store import Refusal,encoded
from dreamer.service import Dreamer


class FidelityTests(unittest.TestCase):
    tearDown=fixture.NarrativeTests.tearDown
    payload=fixture.NarrativeTests.payload
    save=fixture.NarrativeTests.save
    decide=fixture.NarrativeTests.decide
    def setUp(self):
        fixture.NarrativeTests.setUp(self)
        self.source.write_text('Trial failed. Keep the worker paused. Research was proposed, not completed. Two models read the same source; agreement is not independent evidence. The goal changed from more outputs to finishing the existing app.')
        self.app.refresh(['source'],'fidelity-source');self.ref=self.app.evidence()['items'][0]['id']
    def assessment(self,record,outcome='preserved',field='caveats',quote='Keep the worker paused.'):
        r=n.detail(self.app,record['id'],record['revision'])
        return {'record':{k:r[k] for k in ['id','revision','digest']},'author':'Fixture reviewer','scope':'Selected pause qualification only; not all claims.',
                'expected_fidelity_seq':r['fidelity']['seq'],'checks':[{'category':'caveat','critical':True,'evidence_id':self.ref,'source_quote':'Keep the worker paused.','field':field,'summary_quote':quote,'outcome':outcome,'reason':'Compare the pause qualification with the selected summary field.'}]}
    def test_fidelity_is_separate_from_schema_curation_and_model_agreement(self):
        a=self.save(text='First interpretation.',attribution={**self.payload()['body']['attribution'],'model':'model-a'})
        b=self.save(key='second-model',text='Second interpretation.',attribution={**self.payload()['body']['attribution'],'model':'model-b'})
        chapter=self.save('chapter',key='combined-models',members=[{'id':r['id'],'revision':1} for r in [a,b]],caveats='Keep the worker paused.')
        self.decide(chapter)
        detail=n.detail(self.app,chapter['id']);self.assertEqual(detail['coverage']['unique_native_identities'],1);self.assertEqual(detail['fidelity']['state'],'not_assessed')
        p=self.assessment(chapter);review=n.review_fidelity(self.app,p,'fidelity-preserved')
        self.assertEqual(review['state'],'preserved_in_reviewed_sample');self.assertIn('reviewer-assessed',review['meaning'])
        self.assertEqual(n.detail(self.app,chapter['id'])['curation']['state'],'accept')
        exported=n.export(self.app,{'privacy_scope':'local-private','records':[{'id':chapter['id'],'revision':1}]})
        self.assertEqual(exported['records'][0]['fidelity']['checks'][0]['source_quote'],'Keep the worker paused.')
        self.assertEqual(n.review_fidelity(Dreamer(self.data),p,'fidelity-preserved'),review)
        with self.assertRaises(Refusal):n.review_fidelity(self.app,p,'stale-fidelity-review')

    def test_critical_omission_is_visible_and_never_rewrites_or_accepts_prose(self):
        r=self.save('synopsis',text='The trial delivered.',caveats='All good.')
        self.decide(r);before=self.app.record(r['id'])
        p=self.assessment(r,'omitted','text','');result=n.review_fidelity(self.app,p,'critical-omission')
        self.assertEqual(result['state'],'needs_revision');self.assertEqual(result['critical_failures'],1)
        self.assertEqual(self.app.record(r['id'])['body'],before['body'])
        self.assertEqual(n.current(self.app)['items'][0]['fidelity']['state'],'needs_revision')
        self.assertEqual(n.current(self.app)['state'],'accepted_local_narrative')
        self.assertTrue(any(x['type']=='narrative.fidelity_reviewed' for x in n.changes(self.app)['items']))

    def test_unmatched_or_uncited_quotes_and_access_changes_refuse_atomically(self):
        r=self.save(caveats='Keep the worker paused.');p=self.assessment(r);before=self.app.store.verify_history()
        for field,value in [('source_quote','Invented source quote'),('summary_quote','Invented summary quote'),('evidence_id','ev:outside')]:
            bad={**p,'checks':[{**p['checks'][0],field:value}]}
            with self.assertRaises(Refusal):n.review_fidelity(self.app,bad,'bad-'+field)
        self.assertEqual(before,self.app.store.verify_history())
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,))
        with self.assertRaises(Refusal):n.review_fidelity(self.app,p,'restricted-review')
        with self.assertRaises(Refusal):n.detail(self.app,r['id'])

    def test_context_preserves_full_qualifications_and_refuses_insufficient_budget(self):
        r=self.save('synopsis',text='Trial failed; finish the existing app.',caveats='Keep the worker paused.',disagreements='Research was proposed, not completed.',omissions='No independent runtime validation.',scope='One selected trial.');self.decide(r)
        p=self.assessment(r);n.review_fidelity(self.app,p,'context-fidelity')
        packet=self.app.context(max_bytes=48000);q=packet['latest_synopsis']['qualifications']
        self.assertEqual(q['caveats'],'Keep the worker paused.');self.assertEqual(q['disagreements'],'Research was proposed, not completed.')
        self.assertEqual(packet['latest_synopsis']['fidelity']['sample_count'],1)
        self.assertEqual(packet['serialized_bytes'],len(encoded(packet).encode()))
        with self.assertRaises(Refusal) as e:self.app.context(max_bytes=1024)
        self.assertEqual(e.exception.code,'insufficient_budget')

    def test_correction_creates_new_summary_chapter_volume_and_old_citations_resolve(self):
        entry=self.save(text='Research completed.',caveats='Keep the worker paused.')
        chain=[entry]
        for kind in ['chapter','book','volume']:
            chain.append(self.save(kind,key='old-'+kind,members=[{'id':chain[-1]['id'],'revision':1}]))
        old_source=self.ref
        self.source.write_text('Correction: research was proposed, not completed. Trial failed. Keep the worker paused.')
        self.app.refresh(['source'],'corrected-source');self.ref=self.app.evidence()['items'][0]['id']
        corrected=[]
        for i,r in enumerate(chain):
            kind=['narrative_entry','chapter','book','volume'][i]
            body={'text':'Research was proposed, not completed. Trial failed. Keep the worker paused.','caveats':'Keep the worker paused.','disagreements':'Research completion claim corrected.','change_reason':'Follow the newly cited source correction.'}
            if i:body['members']=[{'id':corrected[-1]['id'],'revision':2}]
            payload=self.payload(kind,**body);payload.update(id=r['id'],expected_revision=1)
            corrected.append(self.app.save_record(payload,'corrected-'+kind))
            self.assertEqual(self.app.record(r['id'],1)['source_refs'],[old_source])
            self.assertEqual(self.app.record(r['id'],2)['body']['amends']['revision'],1)
        self.assertEqual(self.app.record(chain[1]['id'],1)['body']['members'][0]['revision'],1)
        self.assertEqual(self.app.evidence_detail(old_source)['excerpt'].startswith('Trial failed.'),True)
        self.assertEqual(n.detail(self.app,chain[-1]['id'],1)['lineage']['state'],'needs_review')
        self.assertEqual(n.detail(self.app,corrected[-1]['id'],2)['fidelity']['state'],'not_assessed')

if __name__=='__main__':unittest.main()
