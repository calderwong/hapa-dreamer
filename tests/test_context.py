import unittest
import test_domain as fixtures
from dreamer.store import encoded,Refusal


class ContextTests(unittest.TestCase):
    setUp=fixtures.DomainTests.setUp
    tearDown=fixtures.DomainTests.tearDown
    record=fixtures.DomainTests.record
    def test_all_stages_exact_outputs_and_budget_are_preserved(self):
        entry=self.app.save_record(self.record(),'context-entry')
        self.app.save_record(self.record('synopsis',{'text':'A scoped intention, with no demonstrated deployment.'}),'context-synopsis')
        p=self.app.context('Continue a bounded review')
        self.assertEqual([s['step'] for s in p['stages']],list(range(12)))
        self.assertEqual(p['latest_by_kind']['narrative_entry']['id'],entry['id'])
        self.assertEqual(p['latest_by_kind']['narrative_entry']['revision'],1)
        self.assertEqual(p['serialized_bytes'],len(encoded(p).encode()))
        self.assertEqual(p['stages'][7]['disposition'],'partial')
        self.assertEqual(p['stages'][4]['disposition'],'partial')
        self.assertIn('local dossiers',p['stages'][4]['scope'])
        self.assertIn('verifies exact article/index readback',p['stages'][4]['scope']);self.assertIn('explicit native article withdrawal are connected',p['stages'][4]['scope'])
        self.assertIn('remain open',p['stages'][4]['scope'])
        before=self.app.store.verify_history();self.app.context();self.assertEqual(before,self.app.store.verify_history())
        with self.assertRaises(Refusal):self.app.context(max_bytes=1024)
    def test_restrictions_hide_handoff_content_and_optional_omissions_are_counted(self):
        for n in range(12):self.app.save_record(self.record(body={'text':'A source-bound note '+str(n),'layer':'factual'}),'context-entry-'+str(n))
        full=self.app.context(max_bytes=48000);limited=self.app.context(max_bytes=full['serialized_bytes']-1000)
        self.assertLessEqual(limited['serialized_bytes'],full['serialized_bytes']-1000)
        self.assertEqual(limited['latest_by_kind'],full['latest_by_kind'])
        self.assertTrue(any('omitted for budget' in s for s in limited['omissions']))
        self.app.store.mutation('context-test-restrict',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        withheld=self.app.context();self.assertNotIn('narrative_entry',withheld['latest_by_kind']);self.assertEqual(withheld['output_refs'],[])
