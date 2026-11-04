import json
import sqlite3
import unittest
from unittest.mock import patch
import test_library as fixture
from dreamer import visibility,library
from dreamer.service import Dreamer
from dreamer.store import Refusal,encoded


class VisibilityTests(unittest.TestCase):
    setUp=fixture.LibraryTests.setUp
    tearDown=fixture.LibraryTests.tearDown
    add_batch=fixture.LibraryTests.add_batch

    def flag(self,text='Owner reports a credential in this interpretation.'):
        self.policy.write_text(encoded({'interpretation_refs':{'interpretation-1':text}}))

    def test_passive_audit_then_append_only_observed_changes_and_replay(self):
        before=self.app.store.path.read_bytes();native=self.ledger.read_bytes()
        self.assertEqual(visibility.snapshot(self.app)['counts']['native_policy_entries'],0)
        self.assertEqual(before,self.app.store.path.read_bytes());self.assertEqual(native,self.ledger.read_bytes())
        first=visibility.observe(self.app,'visibility-first');self.assertTrue(first['changes']['baseline'])
        self.flag();second=visibility.observe(self.app,'visibility-second');self.assertEqual(len(second['changes']['added']),1)
        self.assertEqual(visibility.observe(self.app,'visibility-second'),second)
        self.assertEqual(visibility.observe(self.app,'visibility-nochange')['state'],'unchanged')
        self.flag('Sensitivity is unverified; requires owner review.')
        third=visibility.observe(self.app,'visibility-third');self.assertEqual(len(third['changes']['changed']),1)
        self.policy.write_text(encoded({'interpretation_refs':{}}))
        fourth=visibility.observe(self.app,'visibility-fourth');self.assertEqual(len(fourth['changes']['removed']),1)
        history=visibility.history(self.app);self.assertEqual(len(history['items']),4)
        old=visibility.history_detail(self.app,history['items'][2]['seq'])
        self.assertIn('Owner reports',old['observation']['policy_entries'][0]['reason'])
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_current_and_inherited_hidden_outputs_are_identified_without_body_leak(self):
        ev=self.app.pin_volume({'source_id':'turns-library','edition_ref':'volume-edition:1'},'visibility-pin')
        record=self.app.save_record({'kind':'narrative_entry','title':'PRIVATE-TITLE','body':{'text':'PRIVATE-BODY','layer':'interpretive'},'source_refs':[ev['id']]},'visibility-record')
        parent=self.app.save_record({'kind':'chapter','title':'PRIVATE-PARENT','body':{'members':[{'id':record['id'],'revision':1}]},'source_refs':[]},'visibility-parent')
        self.flag();view=visibility.snapshot(self.app)
        self.assertEqual(view['counts']['restricted_outputs'],3)
        self.assertEqual({x['id'] for x in view['affected']},{ev['id'],record['id'],parent['id']})
        self.assertNotIn('PRIVATE-',encoded(view));self.assertEqual(view['affected'][-1]['causes'][0]['id'],ev['id'])
        results=self.app.evidence(kind='library_volume');self.assertEqual(results['items'],[]);self.assertEqual(results['visibility']['excluded_count'],1)
        page=library.catalog(self.app.sources,query='Memory');self.assertEqual(page['items'],[]);self.assertEqual(page['visibility']['excluded_count'],1)
        self.assertEqual(page['visibility']['excluded'][0]['interpretation_refs'],['interpretation-1'])

    def test_missing_policy_is_unavailable_not_a_new_restriction(self):
        self.app.pin_volume({'source_id':'turns-library','edition_ref':'volume-edition:1'},'visibility-missing-pin')
        self.policy.unlink();view=visibility.snapshot(self.app)
        self.assertEqual(view['counts']['policy_read_errors'],1);self.assertEqual(view['counts']['restricted_outputs'],0)
        self.assertEqual(view['counts']['unavailable_outputs'],1)
        visibility.observe(self.app,'visibility-unavailable')

    def test_legacy_explicit_restriction_has_an_attribution_gap(self):
        ev=self.app.pin_volume({'source_id':'turns-library','edition_ref':'volume-edition:1'},'visibility-legacy-pin')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(ev['id'],));db.commit()
        item=visibility.snapshot(self.app)['affected'][0]
        self.assertEqual(item['rule'],'explicit_evidence_restriction');self.assertIsNone(item['actor']);self.assertIsNone(item['decision_time'])

    def test_native_census_resumes_and_replays_without_native_writes(self):
        self.add_batch(2);self.add_batch(3);self.flag();native=(self.campaign/'queue.sqlite').read_bytes();catalog=library.catalog
        def one(*args,**kwargs):kwargs['limit']=1;return catalog(*args,**kwargs)
        with patch('dreamer.library.catalog',one):
            first=visibility.inspect_library(self.app,{},'visibility-page1');self.assertEqual(first['scanned_total'],1)
            self.app=Dreamer(self.data)
            second=visibility.inspect_library(self.app,{},'visibility-page2');self.assertEqual(second['scanned_total'],2)
            self.app=Dreamer(self.data)
            third=visibility.inspect_library(self.app,{},'visibility-page3');self.assertEqual(third['state'],'complete_for_frozen_catalog')
            self.assertEqual(visibility.inspect_library(self.app,{},'visibility-page1'),first)
        status=visibility.snapshot(self.app)['library_audit'];self.assertEqual(status['withheld_total'],1);self.assertEqual(status['scanned_total'],3)
        self.assertEqual(status['affected'][0]['edition_ref'],'volume-edition:1');self.assertEqual(native,(self.campaign/'queue.sqlite').read_bytes())
        self.flag('Revised owner reason.');self.assertEqual(visibility.snapshot(self.app)['library_audit']['state'],'policy_changed')

    def test_policy_change_requires_explicit_new_census_and_preserves_progress(self):
        self.add_batch(2);catalog=library.catalog
        def one(*args,**kwargs):kwargs['limit']=1;return catalog(*args,**kwargs)
        with patch('dreamer.library.catalog',one):
            first=visibility.inspect_library(self.app,{},'visibility-start')
            self.flag()
            with self.assertRaises(Refusal) as caught:visibility.inspect_library(self.app,{},'visibility-hold')
            self.assertEqual(caught.exception.code,'policy_changed')
            new=visibility.inspect_library(self.app,{'restart':True},'visibility-restart')
            self.assertNotEqual(new['audit_id'],first['audit_id']);self.assertEqual(new['scanned_total'],1)
        self.assertTrue(self.app.store.verify_history()['ok'])
