import copy
import unittest
from unittest.mock import patch
import test_cycle
from dreamer import cycle, mining
from dreamer.service import Dreamer
from dreamer.store import Refusal


class MiningTests(unittest.TestCase):
    setUp = test_cycle.CycleTests.setUp
    prepare = test_cycle.CycleTests.prepare

    def stages(self):
        return [{'step':0,'action':'mine'},{'step':9,'action':'lore_cards'},
                {'step':10,'action':'card_queue','set_from_stage':9,'model':'unselected'}, {'step':6,'action':'context'}]

    def findings(self, empty=False):
        ev=self.app.evidence_detail(self.ev);quote=ev['excerpt'][:20]
        return {'actor':'Fixture miner','method':'Read the frozen source; extracted scoped claims.',
                'text':'Finish useful connected work.','limitations':'One selected source, no runtime verification.',
                'candidates':[] if empty else [{'concept_id':'delivery.finished-bridge','category':'card','title':'The Finisher',
                    'text':'A design about completing a connected user journey.','basis':'inference','confidence':'medium',
                    'confidence_basis':'Grounded in the explicit source direction.','limitations':'Not an executable capability.',
                    'novelty':'new_candidate','novelty_reason':'Useful representation; global novelty unproven.',
                    'intended_owner':'hapa-avatar-builder','related_records':[],
                    'anchors':[{'evidence_id':self.ev,'start':0,'end':len(quote),'quote':quote}]}],
                'no_candidate_reason':'No distinct useful finding within the selected source.'}

    def mine(self, rid, empty=False):
        return cycle.advance(self.app,{'run_id':rid,'step':0,'mining':self.findings(empty)},'mine-'+rid)['outputs'][0]

    def review(self, ref, disposition='accepted'):
        r=self.app.record(ref['id']);b=r['body'];b['review']={'actor':'Fixture reviewer','reason':'Review for useful cultivation, not factual verification.',
            'decisions':[{'concept_id':c['concept_id'],'disposition':disposition,'reason':'Scoped to the exact evidence.'} for c in b['candidates']]}
        return self.app.save_record({'id':r['id'],'expected_revision':r['revision'],'kind':r['kind'],'title':r['title'],'source_refs':r['source_refs'],'body':b},'review-'+str(r['revision'])+r['id'])

    def lore(self, ref, cards=True):
        design={**self.app.records(kind='card_design')['items'][0]['body'],'concept_id':'delivery.finished-bridge'}
        return {'actor':'Fixture author','mining_review':ref,'narrative':self.narrative,'set_title':'Mined Cards',
                'cards':[{'design':design}] if cards else [],'no_candidate_reason':'No accepted concepts warrant a Card.'}

    def test_mined_review_lore_cards_queue_context_share_lineage(self):
        rid=self.prepare(self.stages());raw=self.mine(rid);review=self.review(raw)
        self.assertIsNone(self.app.record(raw['id'],1)['body']['review'])
        a=cycle.advance(self.app,{'run_id':rid,'step':9,'bundle':self.lore(review)},'mine-lore')
        lore=self.app.record(a['outputs'][0]['id']);self.assertEqual(lore['body']['mining_review']['revision'],2)
        cycle.advance(self.app,{'run_id':rid,'step':10},'mine-queue')
        last=cycle.advance(self.app,{'run_id':rid,'step':6},'mine-context')
        self.assertEqual(last['state'],'completed_for_scope')
        self.assertEqual(self.app.record(self.app.queue()['items'][0]['body']['id'])['body']['concept_id'],'delivery.finished-bridge')
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_all_required_categories_and_exact_quote_validation(self):
        rid=self.prepare(self.stages());bundle=self.findings();base=bundle['candidates'][0]
        bundle['candidates']=[{**copy.deepcopy(base),'concept_id':'fixture.'+c,'category':c} for c in sorted(mining.CATEGORIES)]
        bad=copy.deepcopy(bundle);bad['candidates'][0]['anchors'][0]['quote']='Invented quotation'
        before=self.app.store.verify_history()
        with self.assertRaises(Refusal) as e:cycle.advance(self.app,{'run_id':rid,'mining':bad},'invalid-mining-quote')
        self.assertEqual(e.exception.code,'mining_quote_mismatch');self.assertEqual(before,self.app.store.verify_history())
        result=cycle.advance(self.app,{'run_id':rid,'mining':bundle},'all-mining-categories')
        self.assertEqual(len(self.app.record(result['outputs'][0]['id'])['body']['candidates']),9)

    def test_empty_result_review_and_zero_queue_are_explicit(self):
        rid=self.prepare(self.stages());review=self.review(self.mine(rid,True))
        cycle.advance(self.app,{'run_id':rid,'step':9,'bundle':self.lore(review,False)},'empty-mining-lore')
        result=cycle.advance(self.app,{'run_id':rid,'step':10},'empty-mining-queue')
        self.assertEqual(result['outputs'],[]);self.assertFalse(self.app.queue()['items'])

    def test_review_cannot_replace_source_claims_or_drop_schema(self):
        rid=self.prepare(self.stages());ref=self.mine(rid);r=self.app.record(ref['id'])
        for change in ['text','schema','source_refs']:
            p={'id':r['id'],'expected_revision':1,'kind':'finding','title':r['title'],'body':copy.deepcopy(r['body']),'source_refs':r['source_refs']}
            if change=='source_refs':p['source_refs']=[]
            else:p['body'][change]='replaced'
            with self.assertRaises(Refusal):self.app.save_record(p,'bad-mining-review-'+change)
        self.assertEqual(self.app.record(ref['id'])['revision'],1)

    def test_unreviewed_rejected_or_wrong_cycle_cannot_feed_cards(self):
        rid=self.prepare(self.stages());raw=self.mine(rid)
        for ref in [raw,self.review(raw,'rejected')]:
            with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':9,'bundle':self.lore(ref)},'not-accepted-'+str(ref['revision']))
        other=self.prepare(self.stages(),'another-mining-cycle');self.mine(other)
        accepted=self.review(raw)
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':other,'step':9,'bundle':self.lore(accepted)},'wrong-mining-cycle')

    def test_two_interruptions_replay_and_repeated_evidence_do_not_add_support(self):
        rid=self.prepare(self.stages());original=self.app.store.event
        def interrupt(db,typ,payload,key):
            if typ=='cycle.unit_accepted':raise RuntimeError('before commit')
            return original(db,typ,payload,key)
        for _ in range(2):
            before=self.app.store.verify_history()
            with patch.object(self.app.store,'event',side_effect=interrupt):
                with self.assertRaises(RuntimeError):self.mine(rid)
            self.app=Dreamer(self.data);original=self.app.store.event;self.assertEqual(before,self.app.store.verify_history())
        first=self.mine(rid);before=self.app.store.verify_history();self.assertEqual(first,self.mine(rid));self.assertEqual(before,self.app.store.verify_history())
        other=self.prepare(self.stages(),'repeat-mining-selection');second=self.mine(other)
        a=self.app.record(first['id'])['body']['candidates'][0]['anchors'];b=self.app.record(second['id'])['body']['candidates'][0]['anchors']
        self.assertEqual(a,b)

    def test_duplicate_concepts_anchors_and_unlinked_related_records_refused(self):
        rid=self.prepare(self.stages())
        for case in ['concept','anchor','related']:
            b=self.findings();c=b['candidates'][0]
            if case=='concept':b['candidates'].append(copy.deepcopy(c))
            elif case=='anchor':c['anchors'].append(copy.deepcopy(c['anchors'][0]))
            else:c['novelty']='reuse'
            with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'mining':b},'bad-mining-'+case)

    def test_cli_agent_submission_uses_same_empty_result_contract(self):
        import contextlib
        import io
        import json
        from dreamer.__main__ import main
        rid=self.prepare(self.stages());path=self.root/'mined.json'
        path.write_text(json.dumps({'run_id':rid,'step':0,'mining':self.findings(True)}))
        output=io.StringIO()
        with patch('sys.argv',['dreamer','--data',str(self.data),'cycle-advance',str(path),'--request-key','cli-mining-empty']),contextlib.redirect_stdout(output):
            self.assertEqual(main(),0)
        result=json.loads(output.getvalue());record=self.app.record(result['outputs'][0]['id'])
        self.assertEqual(record['body']['candidates'],[]);self.assertTrue(record['body']['no_candidate_reason'])

    def test_lore_amendment_keeps_mining_origin(self):
        rid=self.prepare(self.stages());review=self.review(self.mine(rid))
        result=cycle.advance(self.app,{'run_id':rid,'step':9,'bundle':self.lore(review)},'mining-amend-origin')
        lore=self.app.record(result['outputs'][0]['id'])
        body={k:v for k,v in lore['body'].items() if k!='mining_review'}
        with self.assertRaises(Refusal) as error:
            self.app.save_record({'id':lore['id'],'expected_revision':1,'title':lore['title'],'kind':'narrative_entry','source_refs':lore['source_refs'],'body':body},'mining-drop-origin')
        self.assertEqual(error.exception.code,'mining_lineage_required')
        body=copy.deepcopy(lore['body']);body.pop('targets',None);body['text']='A clarified version of the same Lore.'
        amended=self.app.save_record({'id':lore['id'],'expected_revision':1,'title':lore['title'],'kind':'narrative_entry','source_refs':lore['source_refs'],'body':body},'mining-retain-origin')
        self.assertEqual(self.app.record(amended['id'])['body']['targets'][0]['id'],review['id'])


    def test_source_withdrawal_propagates_to_review_and_lore(self):
        rid=self.prepare(self.stages());review=self.review(self.mine(rid));result=cycle.advance(self.app,{'run_id':rid,'step':9,'bundle':self.lore(review)},'before-mining-withdrawal')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.assertRaises(Refusal):self.app.record(review['id'])
        with self.assertRaises(Refusal):self.app.record(result['outputs'][0]['id'])
        with self.assertRaises(Refusal):cycle.advance(self.app,{'run_id':rid,'step':10},'withdrawn-mining-no-queue')

if __name__=='__main__':unittest.main()
