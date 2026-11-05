"""Attribution-only corrections must reach frozen descendants without rewriting them."""
import json
import sqlite3
import unittest
import test_reading as fixture
import test_domain as domain_fixture
import test_lineage as lineage_fixture
from dreamer import reading,lineage
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal


class AttributionTests(unittest.TestCase):
    tearDown=fixture.ReadingTests.tearDown
    record=domain_fixture.DomainTests.record
    card=domain_fixture.DomainTests.card
    chain=lineage_fixture.LineageTests.chain
    detail=lineage_fixture.LineageTests.detail
    def setUp(self):
        fixture.ReadingTests.setUp(self)
        self.data=self.root/'data';Store(self.data).initialize()
        (self.data/'sources.json').write_text(json.dumps(self.config));self.app=Dreamer(self.data)
        self.payload={'source_id':'turns-ledger','native_id':'m1','offset':12000,'limit':12000,'conversation':'conv','edition':'capture-1'}
    def pin(self,key='attribution-pin'):
        return self.app.pin_message(self.payload,key)
    def test_roles_and_models_are_declarations_not_inferred_identity(self):
        with sqlite3.connect(self.path) as db:db.execute("UPDATE corpus_messages SET actor='Declared label',model='Declared model' WHERE message_id='m1'")
        before=self.path.read_bytes();m=reading.message(self.app.sources,'turns-ledger','m1');a=m['attribution_profile']
        self.assertEqual(a['native_role'],'user');self.assertEqual(a['source_author'],'Declared label')
        self.assertEqual(a['model'],'Declared model');self.assertEqual(a['harness'],'Codex')
        for k in ['human_identity','agent_identity','agent_instance','provider','human_read','human_accepted','source_event_time']:self.assertIsNone(a[k])
        self.assertIsNone(a['observer']['agent_identity']);self.assertIsNone(a['transforming_process']['process_identity'])
        ev=self.app.evidence_detail(self.pin()['id']);self.assertEqual(ev['locator']['attribution_profile'],a)
        self.assertEqual(self.path.read_bytes(),before)
    def test_attribution_only_correction_invalidates_descendants_and_keeps_old_editions(self):
        self.ref=self.pin()['id'];chain=self.chain();old=self.app.record(chain[0]['id'],1)
        with sqlite3.connect(self.path) as db:db.execute("UPDATE corpus_messages SET attribution='corrected origin declaration',role='tool' WHERE message_id='m1'")
        with self.assertRaises(Refusal) as e:self.app.expand_evidence(self.ref,12000)
        self.assertEqual(e.exception.code,'source_revision_changed')
        current=self.pin('attribution-corrected-pin');self.assertNotEqual(current['id'],self.ref)
        for record in chain[:-1]:self.assertEqual(self.detail(record)['state'],'needs_review')
        self.assertEqual(self.app.run(chain[-1]['run_id'])['lineage']['state'],'needs_review')
        self.assertEqual(self.app.queue()['items'][0]['lineage']['state'],'needs_review')
        historical=self.app.record(chain[0]['id'],1);self.assertEqual(historical['body'],old['body']);self.assertEqual(historical['source_refs'],[self.ref])
        self.assertEqual(self.app.evidence_detail(self.ref)['locator']['role'],'user')
        self.assertEqual(self.app.evidence_detail(current['id'])['locator']['role'],'tool')
        impact=lineage.detail(self.app,{'kind':'evidence','id':self.ref})
        self.assertEqual(impact['descendant_scope']['total'],8)
        self.assertEqual(len(self.detail(chain[3])['causes']),1)
    def test_another_page_or_branch_is_not_a_correction(self):
        self.ref=self.pin()['id'];record=self.app.save_record(self.record(),'attribution-original')
        self.app.pin_message({**self.payload,'offset':0},'attribution-other-page')
        self.app.pin_message({**self.payload,'conversation':'alternate','edition':'capture-2'},'attribution-other-branch')
        self.assertEqual(self.detail(record)['state'],'no_observed_change')
        self.assertEqual(self.app.expand_evidence(self.ref,12000)['selected_placement']['conversation_key'],'conv')
    def test_changed_preview_refuses_and_committed_replay_needs_no_native_read(self):
        m=reading.message(self.app.sources,'turns-ledger','m1',12000,12000,'conv','capture-1')
        payload={**self.payload,'native_digest':m['native_digest']}
        saved=self.app.pin_message(payload,'attribution-replay')
        before=self.app.store.verify_history()
        with sqlite3.connect(self.path) as db:db.execute("UPDATE corpus_messages SET actor='Changed' WHERE message_id='m1'")
        with self.assertRaises(Refusal):self.app.pin_message(payload,'attribution-stale-preview')
        self.assertEqual(self.app.store.verify_history(),before)
        self.path.rename(self.root/'offline.sqlite')
        self.assertEqual(self.app.pin_message(payload,'attribution-replay'),saved)
        self.assertEqual(self.app.store.verify_history(),before)
    def test_changed_owner_route_refuses_even_with_identical_bytes(self):
        saved=self.pin();other=self.root/'other.sqlite';other.write_bytes(self.path.read_bytes())
        self.app.sources.config['turns-ledger']['path']=str(other)
        with self.assertRaises(Refusal) as e:self.app.expand_evidence(saved['id'],12000)
        self.assertEqual(e.exception.code,'source_route_changed')
    def test_legacy_retained_attribution_changes_reach_existing_derivatives(self):
        from dreamer.sources import evidence
        from dreamer.store import encoded
        current=self.app.evidence_detail(self.pin()['id']);loc=current['locator']
        for key in ['native_digest','citation_scope','attribution_profile','attribution','path']:loc.pop(key,None)
        legacy=evidence(current['source_id'],current['native_id'],current['title'],current['kind'],current['excerpt'],loc,current['source_time'],current['truth'])
        with self.app.store.connect(write=True) as db:
            db.execute('INSERT INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(encoded(legacy[k]) if k=='locator' else legacy[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']));db.commit()
        self.ref=legacy['id'];record=self.app.save_record(self.record(),'legacy-origin-record')
        with sqlite3.connect(self.path) as db:db.execute("UPDATE corpus_messages SET actor='Corrected source label' WHERE message_id='m1'")
        self.pin('legacy-origin-corrected')
        self.assertEqual(self.detail(record)['state'],'needs_review')
        self.assertEqual(self.app.evidence_detail(self.ref)['locator']['actor'],None)

    def test_legacy_citations_keep_their_recorded_fields_and_declared_gap(self):
        ev=self.app.evidence_detail(self.pin()['id']);loc=ev['locator']
        for key in ['native_digest','citation_scope','attribution_profile','attribution','path']:loc.pop(key,None)
        result=reading.expand(self.app.sources,ev,12000)
        self.assertIn('Legacy citation',result['verification'])
        with sqlite3.connect(self.path) as db:db.execute("UPDATE corpus_messages SET role='tool' WHERE message_id='m1'")
        with self.assertRaises(Refusal):reading.expand(self.app.sources,ev,12000)

if __name__=='__main__':unittest.main()
