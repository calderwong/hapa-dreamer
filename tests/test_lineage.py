import json
import unittest
from unittest.mock import patch
import test_domain as fixtures
import test_research as research_fixtures
from dreamer import lineage,research,knowledge
from dreamer.service import Dreamer
from dreamer.store import Refusal,encoded


class LineageTests(unittest.TestCase):
    setUp=fixtures.DomainTests.setUp
    tearDown=fixtures.DomainTests.tearDown
    record=fixtures.DomainTests.record
    card=fixtures.DomainTests.card

    def chain(self):
        entry=self.app.save_record(self.record(),'lineage-entry')
        chapter=self.app.save_record(self.record('chapter',{'members':[{'id':entry['id'],'revision':1}]}),'lineage-chapter')
        book=self.app.save_record(self.record('book',{'members':[{'id':chapter['id'],'revision':1}]}),'lineage-book')
        volume=self.app.save_record(self.record('volume',{'members':[{'id':book['id'],'revision':1}]}),'lineage-volume')
        design=self.app.save_record(self.card(),'lineage-design')
        cardset=self.app.save_record(self.record('card_set',{'members':[{'id':design['id'],'revision':1}]}),'lineage-set')
        run=self.app.prepare_card_run({'set_id':cardset['id'],'set_revision':1,'model':'fixture','purpose':'Frozen design only'},'lineage-art')
        return entry,chapter,book,volume,design,cardset,run

    def change(self,key='lineage-source-change'):
        self.source.write_text('A corrected intention: keep disagreement visible, with exact source context.\n')
        self.app.refresh(['source'],key)
        return self.app.evidence()['items'][0]['id']

    def detail(self,r):return lineage.detail(self.app,{'kind':'record','id':r['id'],'revision':r['revision']})

    def test_source_change_reaches_hierarchy_cards_runs_queue_without_rewriting_history(self):
        chain=self.chain();original=self.app.record(chain[0]['id']);new_ref=self.change()
        for record in chain[:-1]:self.assertEqual(self.detail(record)['state'],'needs_review')
        run=self.app.run(chain[-1]['run_id']);self.assertEqual(run['lineage']['state'],'needs_review')
        self.assertEqual(self.app.queue()['items'][0]['lineage']['state'],'needs_review')
        old=self.app.record(chain[0]['id'],1);self.assertEqual(old['body'],original['body']);self.assertEqual(old['source_refs'],[self.ref])
        self.assertEqual(old['lineage']['state'],'needs_review');self.assertNotEqual(new_ref,self.ref)
        impact=lineage.detail(self.app,{'kind':'evidence','id':self.ref})
        self.assertEqual(impact['descendant_scope']['total'],8)
        self.assertEqual(len(self.detail(chain[3])['causes']),1,'Shared source repeated through a hierarchy is one cause')
        current=self.app.save_record({**self.record(),'source_refs':[new_ref]},'lineage-current-record')
        self.assertEqual(self.detail(current)['state'],'no_observed_change')

    def test_new_edition_marks_only_pinned_dependents_and_preserves_frozen_membership(self):
        entry,chapter,*_=self.chain()
        update={**self.record(), 'id':entry['id'],'expected_revision':1,'body':{'text':'A later attributed correction with preserved disagreement.','layer':'factual'}}
        current=self.app.save_record(update,'lineage-edition-two')
        self.assertEqual(self.detail(current)['state'],'no_observed_change')
        self.assertEqual(self.detail(chapter)['causes'][0]['code'],'newer_record_edition')
        self.assertEqual(self.app.record(chapter['id'])['body']['members'][0]['revision'],1)
        self.assertEqual(self.app.record(entry['id'],1)['body']['text'],'Evidence survived.')

    def test_review_is_exact_attributed_append_only_and_does_not_clear_descendants(self):
        entry,chapter,*_=self.chain();self.change();n=self.detail(entry)
        p={'target':n['target'],'impact_digest':n['impact_digest'],'author':'Fixture reviewer','decision':'valid_for_frozen_scope','reason':'This entry describes the earlier observed intention, with its date and exact old source retained.'}
        result=lineage.review(self.app,p,'lineage-review-first');self.assertEqual(result,lineage.review(Dreamer(self.data),p,'lineage-review-first'))
        self.assertEqual(self.detail(entry)['state'],'reviewed_frozen_scope');self.assertEqual(self.detail(chapter)['state'],'needs_review')
        self.source.write_text('A second correction changes the scope again.');self.app.refresh(['source'],'lineage-second-change')
        self.assertEqual(self.detail(entry)['state'],'needs_review')
        with self.assertRaises(Refusal) as e:lineage.review(self.app,p,'lineage-stale-review')
        self.assertEqual(e.exception.code,'lineage_changed')
        self.assertEqual(len(lineage.history(self.app)['items']),1)
        event=lineage.history(self.app)['items'][0]
        self.assertEqual(lineage.event_detail(self.app,event['seq'])['payload']['reason'],p['reason'])
        self.app.store.mutation('lineage-later-withdrawal',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        old=lineage.event_detail(self.app,event['seq'])
        self.assertIn('visibility',old);self.assertNotIn('reason',old['payload']);self.assertNotIn('author',old['payload'])

    def test_source_withdrawal_and_missing_scope_keep_operational_metadata_visible(self):
        entry,chapter,*_=self.chain()
        self.app.store.mutation('lineage-withdrawal',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        n=self.detail(chapter);self.assertEqual(n['state'],'restricted');self.assertIn('visibility',n);self.assertNotEqual(n['label'],'An attributed entry')
        self.assertEqual(n['causes'][0]['origin']['id'],self.ref)
        with self.assertRaises(Refusal):lineage.review(self.app,{'target':n['target'],'impact_digest':n['impact_digest'],'author':'Fixture','decision':'valid_for_frozen_scope','reason':'Cannot override source policy'},'lineage-no-policy-override')
        with patch('dreamer.lineage.MAX_GRAPH_BYTES',1):
            with self.assertRaises(Refusal):lineage.audit(self.app)
            self.assertEqual(self.app.records()['items'][0]['lineage']['state'],'unknown')

    def test_paging_observation_replay_and_context_keep_change_qualifications(self):
        self.chain();self.change();first=lineage.audit(self.app,limit=1)
        self.assertTrue(first['next_cursor']);self.assertTrue(lineage.audit(self.app,after=1,limit=1,watermark=first['watermark'])['items'])
        o=lineage.observe(self.app,'lineage-observation-one');self.assertEqual(o['state'],'recorded')
        self.assertEqual(lineage.observe(Dreamer(self.data),'lineage-observation-two')['state'],'unchanged')
        history=lineage.history(self.app)['items'];self.assertEqual(len(history),1)
        self.assertEqual(lineage.event_detail(self.app,history[0]['seq'])['payload']['watermark'],o['watermark'])
        self.source.write_text('Another observed source change.');self.app.refresh(['source'],'lineage-pagination-change')
        with self.assertRaises(Refusal):lineage.audit(self.app,after=1,watermark=first['watermark'])
        p=self.app.context('Preserve changes',24000)
        self.assertTrue(all(r['lineage']['state']=='needs_review' for r in p['output_refs']))
        self.assertIn('not a live-source census',p['lineage_rule'])

    def test_board_receipt_advance_does_not_change_unchanged_task_meaning(self):
        from dreamer.sources import evidence
        first=evidence('source','task-x','Task','task',{'title':'Task','column':'backlog'},{'kind':'board','sha256':'a'})
        second=evidence('source','task-x','Task','task',{'title':'Task','column':'backlog'},{'kind':'board','sha256':'b'})
        def seed(db):
            for ev in (first,second):
                db.execute('INSERT INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(json.dumps(ev[k]) if k=='locator' else ev[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']))
            db.execute('UPDATE sources SET body=? WHERE id=?',(json.dumps({'record_ids':[second['id']]}),'source'));return {'ok':True}
        self.app.store.mutation('lineage-board-receipts',{},seed)
        n=lineage.detail(self.app,{'kind':'evidence','id':first['id']})
        self.assertEqual(n['state'],'no_observed_change');self.assertEqual(n['equivalent_current_refs'],[second['id']])

    def test_task_text_does_not_exhaust_metadata_allowance_or_change_history(self):
        from dreamer.sources import evidence
        rows=[evidence('source','task-'+str(i),'Task '+str(i),'task',
                       {'description':'private-fixture-body '+'x'*9000,'column':'backlog'},
                       {'kind':'board','sha256':'a'}) for i in range(600)]
        self.assertGreater(sum(len(r['excerpt'].encode()) for r in rows),lineage.MAX_GRAPH_BYTES)
        def seed(db):
            db.executemany('INSERT INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                [tuple(encoded(r[k]) if k=='locator' else r[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']) for r in rows])
            db.execute('UPDATE sources SET body=? WHERE id=?',(encoded({'record_ids':[r['id'] for r in rows]}),'source'))
            return {'ok':True}
        self.app.store.mutation('lineage-large-board',{},seed)
        before=self.app.store.path.read_bytes()
        with self.app.store.connect() as db:nodes,coverage=lineage.graph(self.app,db)
        self.assertTrue(coverage['complete']);self.assertEqual(coverage['inspected']['evidence'],601)
        self.assertLess(len(encoded(nodes).encode()),lineage.MAX_GRAPH_BYTES)
        self.assertLess(coverage['metadata_bytes'],coverage['serialized_stage_ceiling_bytes'])
        self.assertEqual(coverage['expanded_graph_bytes'],len(encoded(nodes).encode()))
        self.assertNotIn('private-fixture-body',encoded(nodes))
        self.assertEqual(self.app.store.path.read_bytes(),before)

    def test_changed_and_truncated_task_excerpts_never_become_equivalent(self):
        from dreamer.sources import evidence
        rows=[]
        for native,body1,body2 in [('changed','Café','Cafe\u0301'),('truncated','x'*12000,'x'*12000)]:
            for stamp,text in [('a',body1),('b',body2)]:
                rows.append(evidence('source',native,native,'task',text,{'kind':'board','sha256':stamp}))
        def seed(db):
            for r in rows:
                db.execute('INSERT INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(encoded(r[k]) if k=='locator' else r[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']))
            db.execute('UPDATE sources SET body=? WHERE id=?',(encoded({'record_ids':[rows[1]['id'],rows[3]['id']]}),'source'))
            return {'ok':True}
        self.app.store.mutation('lineage-exact-task-comparison',{},seed)
        for r in (rows[0],rows[2]):
            n=lineage.detail(self.app,{'kind':'evidence','id':r['id']})
            self.assertEqual(n['state'],'needs_review');self.assertNotIn('equivalent_current_refs',n)


class ResearchLineageTests(unittest.TestCase):
    setUp=research_fixtures.ResearchTests.setUp
    tearDown=research_fixtures.ResearchTests.tearDown
    base=research_fixtures.ResearchTests.base
    gap=research_fixtures.ResearchTests.gap
    brief=research_fixtures.ResearchTests.brief
    start=research_fixtures.ResearchTests.start
    def test_changed_research_inputs_hold_new_claims_without_consuming_allowance(self):
        run=self.start(passes=1);self.source.write_text('A changed source for the frozen investigation.');self.app.refresh(['source'],'lineage-research-change')
        with self.assertRaises(Refusal) as e:research.claim(self.app,{'run_id':run['run_id'],'worker':'Fixture','lease_seconds':10},'lineage-research-held')
        self.assertEqual(e.exception.code,'lineage_review_required')
        r=self.app.run(run['run_id']);self.assertEqual(r['research_telemetry']['charged_seconds'],0)
        self.assertEqual(r['lineage']['state'],'needs_review')
