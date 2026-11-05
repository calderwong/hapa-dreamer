import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch
from dreamer.service import Dreamer
from dreamer.store import Refusal,Store
from dreamer.sources import readonly


class DomainTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-test-')
        self.root=Path(self.tmp.name);self.data=self.root/'data';Store(self.data).initialize()
        self.source=self.root/'source.md';self.source.write_text('A recorded intention: keep useful evidence and preserve corrections.\n')
        (self.data/'sources.json').write_text(json.dumps({'source':{'kind':'document','path':str(self.source),'title':'Test intention'}}))
        self.app=Dreamer(self.data);self.app.refresh(['source'],'initial-refresh')
        self.ref=self.app.evidence()['items'][0]['id']
    def tearDown(self):self.tmp.cleanup()
    def record(self,kind='narrative_entry',body=None,**extra):
        return {'kind':kind,'title':'An attributed entry','body':body or {'text':'Evidence survived.','layer':'factual'},'source_refs':[self.ref],**extra}
    def card(self):
        return self.record('card_design',{'name':'Keeper','description':'Preserve source links.','flavor_text':'Follow the thread.','abilities':[{'name':'Trace','purpose':'Find evidence','trigger':'Review a claim','effect':'Open its source','limits':'No proof of endorsement','implementation_status':'proposed'}],'parameters':[],'no_parameters_reason':'No game parameters.','image_prompt':'A keeper tracing a golden thread to a library at dusk.'})
    def test_native_source_unchanged_and_repeat_refresh_deduplicates_evidence(self):
        raw=self.source.read_bytes();self.app.refresh(['source'],'second-refresh')
        self.assertEqual(raw,self.source.read_bytes())
        with self.app.store.connect() as db:self.assertEqual(db.execute('SELECT count(*) FROM evidence').fetchone()[0],1)
        self.assertTrue(self.app.store.verify_history()['ok'])
    def test_unavailable_source_retains_last_good_and_recovers(self):
        raw=self.source.read_bytes();self.source.unlink()
        result=self.app.refresh(['source'],'missing-refresh');self.assertFalse(result['ok'])
        self.assertEqual(self.app.overview()['sources'][0]['status'],'stale')
        self.assertEqual(len(self.app.evidence()['items']),1)
        self.source.write_bytes(raw);self.app.refresh(['source'],'recovery-refresh')
        self.assertEqual(self.app.overview()['sources'][0]['status'],'available')
    def test_saved_editions_and_idempotency_survive_reopen(self):
        payload=self.record();first=self.app.save_record(payload,'entry-create-001')
        app=Dreamer(self.data);self.assertEqual(first,app.save_record(payload,'entry-create-001'))
        change=self.record(body={'text':'A correction.','layer':'interpretive'},id=first['id'],expected_revision=1)
        second=app.save_record(change,'entry-change-002');self.assertEqual(second['revision'],2)
        self.assertEqual(Dreamer(self.data).record(first['id'],1)['body']['text'],'Evidence survived.')
        with self.assertRaises(Refusal):app.save_record(change,'stale-change-003')
        with self.assertRaises(Refusal):app.save_record(change,'entry-create-001')
    def test_synopsis_boundary_unicode_whitespace_preserves_valid_head(self):
        text='\u2003'.join(['word']*500)
        saved=self.app.save_record(self.record('synopsis',{'text':text}),'synopsis-500')
        self.assertEqual(self.app.record(saved['id'])['body']['word_count'],500)
        with self.assertRaises(Refusal) as error:self.app.save_record(self.record('synopsis',{'text':text+' extra'},id=saved['id'],expected_revision=1),'synopsis-501')
        self.assertEqual(error.exception.code,'synopsis_too_long')
        self.assertEqual(self.app.record(saved['id'])['revision'],1)
    def test_card_fields_and_frozen_model_variants(self):
        payload=self.card();invalid=json.loads(json.dumps(payload));invalid['body']['flavor_text']=''
        with self.assertRaises(Refusal):self.app.save_record(invalid,'invalid-card')
        design=self.app.save_record(payload,'complete-card')
        member={'id':design['id'],'revision':design['revision']}
        cardset=self.app.save_record({'kind':'card_set','title':'Selected designs','body':{'members':[member]},'source_refs':[self.ref]},'set-create-001')
        one=self.app.prepare_card_run({'set_id':cardset['id'],'set_revision':1,'model':'fixture-model-a'},'run-model-a')
        two=self.app.prepare_card_run({'set_id':cardset['id'],'set_revision':1,'model':'fixture-model-b','parent_run':one['run_id']},'run-model-b')
        self.assertNotEqual(one['run_id'],two['run_id']);self.assertEqual(len(self.app.queue()['items']),2)
        self.assertEqual({q['body']['prompt_digest'] for q in self.app.queue()['items']}, {self.app.queue()['items'][0]['body']['prompt_digest']})
        self.assertEqual(len(self.app.overview()['runs']),2)
    def test_hierarchy_rejects_wrong_level_and_keeps_membership(self):
        entry=self.app.save_record(self.record(),'hierarchy-entry')
        with self.assertRaises(Refusal):self.app.save_record(self.record('book',{'members':[{'id':entry['id'],'revision':1}]}),'invalid-book')
        chapter=self.app.save_record(self.record('chapter',{'members':[{'id':entry['id'],'revision':1}]}),'chapter-create')
        book=self.app.save_record(self.record('book',{'members':[{'id':chapter['id'],'revision':1}]}),'book-create')
        volume=self.app.save_record(self.record('volume',{'members':[{'id':book['id'],'revision':1}]}),'volume-create')
        self.assertEqual(self.app.record(volume['id'])['body']['members'][0]['id'],book['id'])
    def test_missing_evidence_and_storage_limit_refuse_without_partial_record(self):
        payload=self.record(source_refs=['missing'])
        with self.assertRaises(Refusal):self.app.save_record(payload,'missing-evidence')
        with patch('dreamer.store.MAX_LOCAL_BYTES',1):
            with self.assertRaises(Refusal) as err:self.app.save_record(self.record(),'budget-exhausted')
            self.assertEqual(err.exception.code,'storage_held')
        self.assertEqual(self.app.records()['items'],[])
    def test_read_connections_cannot_mutate_and_context_budget_is_exact(self):
        with self.app.store.connect() as db:
            with self.assertRaises(sqlite3.OperationalError):db.execute("DELETE FROM events")
        with readonly(self.app.store.path) as db:
            with self.assertRaises(sqlite3.OperationalError):db.execute("DELETE FROM events")
        packet=self.app.context();from dreamer.store import encoded
        self.assertEqual(packet['serialized_bytes'],len(encoded(packet).encode()))
        with self.assertRaises(Refusal):self.app.context(max_bytes=10)

    def test_refresh_admission_does_not_partially_write_invalid_selection(self):
        before=self.app.store.verify_history()
        self.source.write_text('Changed evidence must not be read for an invalid request.')
        for selected,key in [(['source','unregistered'],'valid-key-001'),(['source'],'bad'),([{}],'valid-key-002')]:
            with self.assertRaises(Refusal):self.app.refresh(selected,key)
        self.assertEqual(before,self.app.store.verify_history())

    def test_pinned_passage_selector_matches_saved_unicode_text(self):
        self.app.sources.config['fixture-ledger']={'kind':'ledger','path':str(self.source)}
        message={'native_digest':'a'*64,'attribution':'fixture','attribution_profile':{},'title':'Exact passage','text':'🌙'*12000,'characters':13000,'role':'user','actor':'fixture','model':None,'selected_placement':None,'evidence':{},'source_time':'2026-01-01'}
        with patch('dreamer.reading.message',return_value=message):
            result=self.app.pin_message({'source_id':'fixture-ledger','native_id':'message-1'},'pin-message-001')
        ev=self.app.evidence_detail(result['id'])
        self.assertEqual(len(ev['excerpt']),12000)
        self.assertEqual(ev['locator']['selector']['end'],len(ev['excerpt']))
        self.assertTrue(ev['locator']['truncated'])

    def test_inherited_restriction_hides_card_queue_and_frozen_runs(self):
        design=self.app.save_record(self.card(),'restricted-card')
        cardset=self.app.save_record({'kind':'card_set','title':'Private set','body':{'members':[{'id':design['id'],'revision':1}]},'source_refs':[]},'restricted-set')
        run=self.app.prepare_card_run({'set_id':cardset['id'],'set_revision':1,'model':'fixture-model'},'restricted-run')
        self.assertEqual(self.app.run(run['run_id'])['manifest']['members'][0]['name'],'Keeper')
        # Simulates an owner restriction receipt; no native source is changed.
        self.app.store.mutation('fixture-restrict',{},lambda db: (db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        for call in [lambda:self.app.record(cardset['id']),lambda:self.app.run(run['run_id']),lambda:self.app.prepare_card_run({'set_id':cardset['id'],'set_revision':1,'model':'another'},'restricted-next')]:
            with self.assertRaises(Refusal):call()
        self.assertEqual(self.app.queue()['items'][0]['state'],'source_restricted')
        self.assertNotIn('golden thread',json.dumps(self.app.overview()))
        self.assertEqual(self.app.records('card_set')['items'][0]['title'],'Restricted authored record')

    def test_comparison_requires_exact_parent_set_and_typed_parameters(self):
        invalid=self.card();invalid['body']['parameters']=[{'name':'cost','type':'integer','value':True,'domain':'game','constraints':'positive','purpose':'cost'}]
        with self.assertRaises(Refusal):self.app.save_record(invalid,'invalid-parameter')
        design=self.app.save_record(self.card(),'comparison-card')
        payload={'kind':'card_set','title':'Collection','body':{'members':[{'id':design['id'],'revision':1}]},'source_refs':[]}
        one=self.app.save_record(payload,'comparison-set-one');two=self.app.save_record(payload,'comparison-set-two')
        run=self.app.prepare_card_run({'set_id':one['id'],'set_revision':1,'model':'fixture-a'},'comparison-run-one')
        with self.assertRaises(Refusal):self.app.prepare_card_run({'set_id':two['id'],'set_revision':1,'model':'fixture-b','parent_run':run['run_id']},'comparison-run-two')

if __name__=='__main__':unittest.main()
