import json
import unittest
from unittest.mock import patch
import test_cycle
from dreamer import cycle
from dreamer.service import Dreamer
from dreamer.store import Refusal


class CultivationTests(unittest.TestCase):
    setUp = test_cycle.CycleTests.setUp
    prepare = test_cycle.CycleTests.prepare

    def stages(self):
        return [{'step':9,'action':'lore_cards'}, {'step':10,'action':'card_queue','set_from_stage':9,'model':'fixture-model'}, {'step':6,'action':'context'}]

    def bundle(self, cards=True):
        body=self.app.records(kind='card_design')['items'][0]['body']
        return {'actor':'Fixture author','narrative':self.narrative,'set_title':'Cultivated concepts',
            'cards':[{'design':{**body,'concept_id':'delivery.finished-bridge'}}] if cards else [],
            'no_candidate_reason':'This passage adds context to the Lore, not a distinct useful concept.'}

    def test_new_lore_design_set_queue_and_handoff_are_connected(self):
        rid=self.prepare(self.stages());bundle=self.bundle()
        a=cycle.advance(self.app,{'run_id':rid,'step':9,'bundle':bundle},'produce-lore-cards')
        lore,cardset=a['outputs'];saved=self.app.record(cardset['id']);member=saved['body']['members'][0]
        design=self.app.record(member['id']);self.assertEqual(design['source_refs'],self.narrative['source_refs'])
        self.assertEqual(design['body']['targets'][0]['id'],lore['id'])
        self.assertEqual(design['body']['concept_id'],'delivery.finished-bridge')
        b=cycle.advance(self.app,{'run_id':rid,'step':10},'queue-produced-cards')
        run=self.app.run(b['outputs'][0]['id']);self.assertEqual(run['manifest']['set_id'],cardset['id'])
        self.assertEqual(run['manifest']['members'][0]['prompt'],bundle['cards'][0]['design']['image_prompt'])
        self.assertEqual(self.app.queue()['items'][0]['body']['id'],design['id'])
        c=cycle.advance(self.app,{'run_id':rid,'step':6},'context-produced-cards')
        self.assertEqual(c['state'],'completed_for_scope');self.assertTrue(self.app.store.verify_history()['ok'])

    def test_zero_candidates_is_explicit_without_empty_set_or_model_run(self):
        rid=self.prepare(self.stages());before=len(self.app.queue()['items'])
        a=cycle.advance(self.app,{'run_id':rid,'bundle':self.bundle(False)},'zero-candidate-lore')
        self.assertEqual(len(a['outputs']),1)
        b=cycle.advance(self.app,{'run_id':rid,'step':10},'zero-candidate-queue')
        self.assertEqual(b['outputs'],[]);self.assertEqual(len(self.app.queue()['items']),before)
        result=next(u for u in self.app.run(rid)['units'] if u['stage']=='10')['result']
        self.assertEqual(result['disposition'],'no_candidate');self.assertIn('distinct useful',result['reason'])

    def test_repeat_concept_reuses_exact_edition_and_preserves_occurrences(self):
        rid=self.prepare(self.stages());first=cycle.advance(self.app,{'run_id':rid,'bundle':self.bundle()},'first-concept-occurrence')
        member=self.app.record(first['outputs'][1]['id'])['body']['members'][0]
        other=self.prepare(self.stages(),'another-cultivation-cycle')
        before=self.app.store.verify_history()
        with self.assertRaises(Refusal) as error:cycle.advance(self.app,{'run_id':other,'bundle':self.bundle()},'duplicate-concept-attempt')
        self.assertEqual(error.exception.code,'concept_exists');self.assertEqual(before,self.app.store.verify_history())
        bundle=self.bundle();bundle['cards']=[{'record':member}]
        second=cycle.advance(self.app,{'run_id':other,'bundle':bundle},'reuse-concept-occurrence')
        saved=self.app.record(second['outputs'][1]['id'])
        self.assertEqual(saved['body']['members'],[member]);self.assertEqual(saved['body']['occurrences'][0]['origin'],'reused')
        self.assertNotEqual(saved['body']['targets'][0]['id'],first['outputs'][0]['id'])

    def test_invalid_six_fields_and_evidence_rollback_lore_too(self):
        rid=self.prepare(self.stages());before=self.app.store.verify_history()
        for field in ['flavor_text','image_prompt']:
            bundle=self.bundle();bundle['cards'][0]['design'][field]=''
            with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'bundle':bundle},'missing-field-'+field)
            self.assertEqual(before,self.app.store.verify_history())
        bundle=self.bundle();bundle['narrative']={**bundle['narrative'],'source_refs':['outside']}
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'bundle':bundle},'outside-frozen-evidence')
        self.assertEqual(before,self.app.store.verify_history())

    def test_two_interruptions_and_lost_ack_reuse_all_outputs(self):
        rid=self.prepare(self.stages());original=self.app.store.event
        def stop(db,typ,payload,key):
            if typ=='cycle.unit_accepted':raise RuntimeError('before atomic cycle commit')
            return original(db,typ,payload,key)
        for n in range(2):
            before=self.app.store.verify_history()
            with patch.object(self.app.store,'event',side_effect=stop):
                with self.assertRaises(RuntimeError):cycle.advance(self.app,{'run_id':rid,'bundle':self.bundle()},'recover-coproduction')
            self.app=Dreamer(self.data);original=self.app.store.event
            self.assertEqual(before,self.app.store.verify_history())
        payload={'run_id':rid,'bundle':self.bundle()};receipt=cycle.advance(self.app,payload,'recover-coproduction')
        self.app=Dreamer(self.data);before=self.app.store.verify_history()
        self.assertEqual(receipt,cycle.advance(self.app,payload,'recover-coproduction'))
        self.assertEqual(before,self.app.store.verify_history())

    def test_source_withdrawal_blocks_new_queue_and_retains_history(self):
        rid=self.prepare(self.stages());a=cycle.advance(self.app,{'run_id':rid,'bundle':self.bundle()},'before-cultivation-withdrawal')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':10},'withdrawn-no-queue')
        with self.assertRaises(Refusal):self.app.record(a['outputs'][1]['id'])
        self.assertIn('visibility',self.app.run(rid))

    def test_concept_cannot_be_renamed_or_schema_dropped_on_edit(self):
        rid=self.prepare(self.stages());a=cycle.advance(self.app,{'run_id':rid,'bundle':self.bundle()},'concept-edit-origin')
        ref=self.app.record(a['outputs'][1]['id'])['body']['members'][0];record=self.app.record(ref['id'])
        for body in [{**record['body'],'concept_id':'another.concept'}, {k:v for k,v in record['body'].items() if k!='schema'}]:
            with self.assertRaises(Refusal):self.app.save_record({'id':record['id'],'expected_revision':1,'title':record['title'],'kind':'card_design','source_refs':[self.ev],'body':body},'concept-edit-reject-'+str(len(body)))

    def test_bounded_many_candidates_and_cli_zero_disposition(self):
        import contextlib
        import io
        from dreamer.__main__ import main
        rid=self.prepare(self.stages());bundle=self.bundle();design=bundle['cards'][0]['design']
        bundle['cards']=[{'design':{**design,'concept_id':'fixture.concept-'+str(n)}} for n in range(128)]
        result=cycle.advance(self.app,{'run_id':rid,'bundle':bundle},'bounded-many-candidates')
        self.assertEqual(len(self.app.record(result['outputs'][1]['id'])['body']['members']),128)
        other=self.prepare(self.stages(),'cli-zero-cultivation-cycle')
        path=self.root/'bundle.json';path.write_text(json.dumps({'run_id':other,'bundle':self.bundle(False)}))
        output=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'cycle-advance',str(path),'--request-key','cli-zero-cultivation']),contextlib.redirect_stdout(output):self.assertEqual(main(),0)
        self.assertEqual(len(json.loads(output.getvalue())['outputs']),1)

if __name__=='__main__':unittest.main()
