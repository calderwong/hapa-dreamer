import json
import sqlite3
import unittest
from unittest.mock import patch
import test_library as fixture
from dreamer import semantic
from dreamer.service import Dreamer
from dreamer.store import Refusal,encoded


class SemanticTests(unittest.TestCase):
    tearDown=fixture.LibraryTests.tearDown
    add_batch=fixture.LibraryTests.add_batch
    def setUp(self):
        fixture.LibraryTests.setUp(self)
        self.sid='semantic:'+'d'*32;self.result='enrichment-result:'+'c'*32;self.flag='ornith/'+self.result
        self.sensitive='Synthetic private fixture summary, never a real credential.'
        self.doc={'name':'Fixture semantic edition','reading_edition':self.ed,'parent_edition':None,'actor_ref':'fixture','agent_ref':'fixture','model_ref':'fixture','harness_ref':'fixture','first_turn':1,'last_turn':2,'input_results':[self.result],
            'chapters':[{'key':'chapter-1','name':'Proposed · Fixture source label','summary':'Before. '+self.sensitive+' After.','first_turn':1,'last_turn':1,'evidence_results':[self.result],'analysis':{'objective':self.sensitive,'outcome':'Not verified'}},
                        {'key':'chapter-2','name':'Another chapter','summary':'Visible second summary','first_turn':2,'last_turn':2}],
            'topics':[{'key':'topic-a','name':'General topic','summary':'Neutral grouping','members':['chapter-1'],'evidence_results':[self.result]},
                      {'key':'topic-b','name':'Overlapping topic','summary':'Another grouping','members':['chapter-1','chapter-2','HTLN1/'+self.ed+'/E0000001']}],
            'bodies':[{'key':'body-a','name':'A body','summary':'Body grouping','members':['topic-a','topic-b'],'evidence_results':[self.result]}],
            'libraries':[{'key':'library-a','name':'A Library','summary':'Library grouping','members':['body-a'],'evidence_results':[self.result]}]}
        with sqlite3.connect(self.ledger) as db:
            db.executescript('CREATE TABLE semantic_editions(seq INTEGER PRIMARY KEY,edition TEXT UNIQUE,recorded_at TEXT,document_json TEXT); CREATE TABLE corpus_enrichment_results(result_id TEXT PRIMARY KEY,output_json TEXT);')
            db.execute('INSERT INTO semantic_editions VALUES(1,?,?,?)',(self.sid,'2026-01-01',encoded(self.doc)))
            db.execute('INSERT INTO corpus_enrichment_results VALUES(?,?)',(self.result,encoded({'name':'Fixture source label','summary':self.sensitive})))
            db.executemany('INSERT INTO reading_units VALUES(?,?,?,?,?,?,?)',[(self.ed,2,'Fixture','Execution original','E',1,1),(self.ed,3,'Fixture','Turn original','T',2,2)])
            db.executemany('INSERT INTO reading_members VALUES(?,?,?,?)',[(self.ed,2,1,'m2'),(self.ed,3,1,'m2'),(self.ed,3,2,'m3')]);db.execute("INSERT INTO corpus_messages VALUES('m3')")
    def pointer(self,code='LB',ordinal=1):return f'HTLS1/{self.sid}/{code}{ordinal:07d}'
    def flag_source(self):self.policy.write_text(encoded({'interpretation_refs':{self.flag:'Fixture owner reports sensitive text.','luna/10517':'Separate owner result.'}}))

    def test_exact_fragment_notice_preserves_safe_text_and_parent_navigation(self):
        self.flag_source();before=self.ledger.read_bytes()
        chapter=semantic.resolve(self.app.sources,'turns-ledger',self.pointer('CH'))
        self.assertNotIn(self.sensitive,encoded(chapter));self.assertIn('Before.',chapter['node']['summary']);self.assertIn('After.',chapter['node']['summary'])
        self.assertEqual(len(chapter['node']['visibility']['masked_fragments']),3);self.assertFalse(chapter['node']['restricted'])
        for code in ['TP','BD','LB']:
            r=semantic.resolve(self.app.sources,'turns-ledger',self.pointer(code));self.assertFalse(r['node']['restricted']);self.assertEqual(r['node']['visibility']['masked_fragments'],[]);self.assertTrue(r['members'])
        page=semantic.nodes(self.app.sources,edition=self.sid,level='chapters',query=self.sensitive)
        self.assertEqual(page['items'],[]);self.assertIsNone(page['next_after']);self.assertEqual(page['visibility']['whole_nodes_hidden'],0)
        self.assertEqual(chapter['policy_mapping']['separate_luna_owner_refs'],['luna/10517']);self.assertEqual(before,self.ledger.read_bytes())

    def test_membership_and_source_counts_deduplicate_overlaps(self):
        c=semantic.coverage(self.app.sources,'turns-ledger',self.pointer())
        self.assertEqual(c['unique_message_revisions'],3);self.assertEqual(c['distinct_reading_units'],3);self.assertEqual(c['resolved_message_placements'],5);self.assertTrue(c['complete_for_selected_membership'])
        topic=semantic.resolve(self.app.sources,'turns-ledger',self.pointer('TP',2),limit=1)
        self.assertEqual(topic['members'][0]['pointer'],self.pointer('CH'));self.assertEqual(topic['next_after'],1)
        end=semantic.resolve(self.app.sources,'turns-ledger',self.pointer('TP',2),after=2)
        self.assertEqual(end['members'][0]['edition'],self.ed);self.assertEqual(end['members'][0]['ordinal'],2)
        with sqlite3.connect(self.ledger) as db:db.execute("DELETE FROM corpus_messages WHERE message_id='m3'")
        incomplete=semantic.coverage(self.app.sources,'turns-ledger',self.pointer());self.assertFalse(incomplete['complete_for_selected_membership']);self.assertEqual(incomplete['missing_message_revisions'],1)

    def test_parent_citation_stays_readable_when_only_linked_source_becomes_flagged(self):
        parent=self.app.pin_semantic({'source_id':'turns-ledger','pointer':self.pointer()},'semantic-parent-pin')
        child=self.app.pin_semantic({'source_id':'turns-ledger','pointer':self.pointer('CH')},'semantic-child-pin')
        self.flag_source();self.assertEqual(self.app.evidence_detail(parent['id'])['kind'],'semantic_node')
        with self.assertRaises(Refusal) as e:self.app.evidence_detail(child['id'])
        self.assertEqual(e.exception.code,'source_restricted')
        safe=self.app.pin_semantic({'source_id':'turns-ledger','pointer':self.pointer('CH')},'semantic-safe-pin')
        self.assertNotIn(self.sensitive,self.app.expand_evidence(safe['id'])['text'])
        self.assertEqual(safe,self.app.pin_semantic({'source_id':'turns-ledger','pointer':self.pointer('CH')},'semantic-safe-pin'))

    def test_exact_editions_survive_later_publication_and_route_changes_refuse(self):
        first=semantic.editions(self.app.sources,limit=1)['items'][0]
        with sqlite3.connect(self.ledger) as db:db.execute('INSERT INTO semantic_editions VALUES(2,?,?,?)',('semantic:'+'e'*32,'2026-02-01',encoded({**self.doc,'name':'Later edition'})))
        original=semantic.nodes(self.app.sources,edition=first['edition']);self.assertEqual(original['edition']['name'],'Fixture semantic edition')
        prior=semantic.editions(self.app.sources,before=2);self.assertEqual(prior['items'][0]['edition'],self.sid)
        ev=self.app.pin_semantic({'source_id':'turns-ledger','pointer':self.pointer()},'semantic-route-pin')
        self.app.sources.config['turns-ledger']['path']=str(self.root/'different.sqlite')
        with self.assertRaises(Refusal) as e:self.app.evidence_detail(ev['id'])
        self.assertEqual(e.exception.code,'source_route_changed')

    def test_size_unknown_policy_missing_native_node_and_bad_cursors_are_explicit(self):
        with patch('dreamer.semantic.PARSE_LIMIT',10):
            with self.assertRaises(Refusal) as e:semantic.nodes(self.app.sources)
            self.assertEqual(e.exception.code,'source_limit')
        with self.assertRaises(Refusal):semantic.resolve(self.app.sources,'turns-ledger',self.pointer('CH',99))
        with self.assertRaises(Refusal):semantic.resolve(self.app.sources,'turns-ledger',self.pointer(),after=999)
        self.policy.write_text(encoded({'interpretation_refs':{'unknown/123':'Unqualified namespace'}}))
        with self.assertRaises(Refusal) as e:semantic.editions(self.app.sources)
        self.assertEqual(e.exception.code,'source_schema_changed')
