import json
import unittest
from test_narrative import NarrativeTests
from test_cycle import CycleTests
from dreamer import narrative as n, cycle
from dreamer.store import Refusal


class NarrativeGrowthTests(unittest.TestCase):
    setUp=NarrativeTests.setUp
    tearDown=NarrativeTests.tearDown
    payload=NarrativeTests.payload
    save=NarrativeTests.save

    def test_export_pages_budget_actual_citation_locators_without_losing_tail(self):
        children=[]
        for i in range(3):
            with self.app.store.connect(write=True) as db:
                ev=dict(db.execute('SELECT * FROM evidence WHERE id=?',(self.ref,)).fetchone())
                loc=json.loads(ev['locator']);loc['fixture_padding']='x'*90000
                ev.update(id='ev:large-locator-'+str(i),locator=json.dumps(loc))
                db.execute('INSERT INTO evidence('+','.join(ev)+') VALUES('+','.join('?' for _ in ev)+')',list(ev.values()))
            payload=self.payload();payload['source_refs']=[ev['id']]
            children.append(self.app.save_record(payload,'locator-entry-'+str(i)))
        root=self.save('chapter',key='locator-chapter',members=[{'id':r['id'],'revision':1} for r in children])
        refs=[{'id':root['id'],'revision':1}];cursor=0;found=[];pages=0
        while cursor is not None:
            result=n.export(self.app,{'privacy_scope':'local-private','records':refs,'after':cursor})
            self.assertLessEqual(len(n.encoded(result).encode()),240*1024)
            found.extend(r['id'] for r in result['records']);cursor=result['next_cursor'];pages+=1
        self.assertGreater(pages,1)
        self.assertEqual(found,[root['id']]+[r['id'] for r in children])

    def test_complete_large_collection_pages_without_loss_or_duplicates(self):
        children=[self.save(key='growth-entry-'+str(i)) for i in range(270)]
        chapter=self.save('chapter',key='growth-chapter',members=[{'id':r['id'],'revision':1} for r in children])
        detail=n.detail(self.app,chapter['id'],1)
        self.assertEqual(detail['coverage']['unique_record_editions'],271)
        self.assertEqual(detail['coverage']['unique_evidence_ids'],1)
        self.assertEqual(len(detail['direct_members']),270)
        members=[];cursor=0
        while cursor is not None:
            page=n.coverage_page(self.app,chapter['id'],1,cursor)
            members+=page['members'];cursor=page['next_cursor']
        self.assertEqual({r['id'] for r in members},{r['id'] for r in children})
        self.assertEqual(len(members),270)
        exported=[];cursor=0
        while cursor is not None:
            page=n.export(self.app,{'privacy_scope':'local-private','records':[{'id':chapter['id'],'revision':1}],'after':cursor})
            exported+=page['records'];cursor=page['next_cursor']
        self.assertEqual(len(exported),271)
        self.assertEqual(len({r['id'] for r in exported}),271)
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,))
        with self.assertRaises(Refusal):n.coverage_page(self.app,chapter['id'],1,40)
        with self.assertRaises(Refusal):n.export(self.app,{'privacy_scope':'local-private','records':[{'id':chapter['id'],'revision':1}],'after':32})

    def test_amendment_retains_citations_beyond_new_batch_allowance(self):
        refs=[]
        with self.app.store.connect(write=True) as db:
            original=dict(db.execute('SELECT * FROM evidence WHERE id=?',(self.ref,)).fetchone())
            for i in range(65):
                r={**original,'id':'ev:growth-'+str(i),'native_id':'fixture-'+str(i)}
                db.execute('INSERT INTO evidence('+','.join(r)+') VALUES('+','.join('?' for _ in r)+')',list(r.values()));refs.append(r['id'])
        entry=self.save()
        p=self.payload('chapter',members=[{'id':entry['id'],'revision':1}]);p['source_refs']=refs[:64]
        first=self.app.save_record(p,'growth-64-citations')
        p.update(id=first['id'],expected_revision=1,source_refs=refs);p['body']['change_reason']='Add one new source, preserve64 prior citations.'
        second=self.app.save_record(p,'growth-65-citations')
        self.assertEqual(len(self.app.record(second['id'])['source_refs']),65)
        fresh=self.payload('chapter',members=[{'id':entry['id'],'revision':1}]);fresh['source_refs']=refs
        with self.assertRaises(Refusal):self.app.save_record(fresh,'growth-invalid-new-65')
        self.assertEqual(len(self.app.record(first['id'],1)['source_refs']),64)


class CycleAmendmentTests(unittest.TestCase):
    setUp=CycleTests.setUp
    prepare=CycleTests.prepare

    def test_only_exact_prior_citations_are_retained_outside_new_batch(self):
        prior=self.app.save_record(self.narrative,'prior-narrative')
        old=self.ev
        (self.root/'intent.md').write_text('New material for this cycle.')
        self.app.refresh(['intent'],'new-growth-source')
        self.ev=next(r['id'] for r in self.app.evidence()['items'] if r['id']!=old)
        rid=self.prepare([{'step':9,'action':'author'}])
        update={**self.narrative,'id':prior['id'],'expected_revision':1,'source_refs':[old,self.ev]}
        cycle.advance(self.app,{'run_id':rid,'step':9,'records':[update],'finish_stage':False,'remaining_work':'More source batches.'},'growth-amend')
        self.assertEqual(self.app.record(prior['id'])['revision'],2)
        unrelated={**self.narrative,'source_refs':[old]}
        with self.assertRaises(Refusal) as exc:cycle.advance(self.app,{'run_id':rid,'step':9,'records':[unrelated]},'growth-unadmitted')
        self.assertEqual(exc.exception.code,'evidence_outside_scope')
        with self.assertRaises(Refusal) as exc:cycle.advance(self.app,{'run_id':rid,'step':9,'records':[update]},'growth-stale')
        self.assertEqual(exc.exception.code,'stale_revision')


if __name__=='__main__':unittest.main()
