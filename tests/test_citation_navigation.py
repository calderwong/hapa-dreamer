import unittest
import test_domain as fixtures
from dreamer.store import Refusal


class CitationNavigationTests(unittest.TestCase):
    setUp=fixtures.DomainTests.setUp
    tearDown=fixtures.DomainTests.tearDown
    record=fixtures.DomainTests.record

    def test_labels_follow_exact_citations_not_the_latest_source(self):
        old=self.ref
        self.source.write_text('A corrected source with the same display title.')
        self.app.refresh(['source'],'navigation-source-correction')
        current=self.app.evidence()['items'][0]['id']
        saved=self.app.save_record(self.record(source_refs=[old,current]),'navigation-record-create')
        before=self.app.store.verify_history()
        r=self.app.record(saved['id'],1)
        self.assertEqual([c['id'] for c in r['citations']],[old,current])
        self.assertEqual([c['title'] for c in r['citations']],['Test intention']*2)
        self.assertNotEqual(r['citations'][0]['revision'],r['citations'][1]['revision'])
        self.assertEqual(set(r['citations'][0]),{'id','title','source_id','kind','revision'})
        self.assertEqual(before,self.app.store.verify_history())

    def test_withdrawal_refuses_the_record_and_its_citation_metadata(self):
        saved=self.app.save_record(self.record(),'navigation-restricted-record')
        self.app.store.mutation('navigation-source-withdrawal',{},lambda db:
            (db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        with self.assertRaises(Refusal) as e:self.app.record(saved['id'],1)
        self.assertEqual(e.exception.code,'source_restricted')
