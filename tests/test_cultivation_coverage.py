"""Reuse saved outputs; attached inputs are not authorship. No workers or sockets."""
import unittest
from unittest.mock import patch
import test_media_edition as fixtures
from dreamer import agent_work, cycle, media, cultivation_coverage as coverage
from dreamer.store import encoded, Refusal


class CoverageTests(unittest.TestCase):
    setUp = fixtures.EditionTests.setUp
    editions = fixtures.EditionTests.editions

    def prepare(self):
        self.editions();self.app.refresh([media.SOURCE],'coverage-refresh')
        ev=self.app.pin_media({'observation_id':'o1','digest':media.read(self.app.sources,'o1')['digest']},'coverage-origin')
        rid=cycle.prepare(self.app,{'purpose':'Continue cultivation','sources':[media.SOURCE],
            'source_refs':[ev['id']],
            'stages':[{'step':9,'action':'author'},{'step':1,'action':'author'}]},'coverage-cycle')['run_id']
        with self.app.store.connect(write=True) as db:
            unit=next(u for u in cycle.units(db,rid) if u['stage']=='7')
            unit['result']['media_backlog']={'id':'fixture-plan','digest':'fixture-plan'}
            agent_work.save_unit(db,rid,unit)
            for start in (0,8,16):
                entry={'start':start,'end':start+8,'child_id':'child-'+str(start),'receipt_digest':'receipt-'+str(start)}
                db.execute('INSERT INTO meta VALUES(?,?)',('cycle.media.backlog:fixture-plan:batch:'+str(start),encoded(entry)))
        self.plan={'eligible':list(range(32)),'held':[['held','owner review']],'scope':'All fixture identities'}
        self.patch=patch('dreamer.cycle_media_backlog.load',return_value=self.plan);self.patch.start();self.addCleanup(self.patch.stop)
        return rid

    def attach(self,rid,start,key):
        batch={'batch':{'start':start,'end':start+8,'child_id':'child-'+str(start),'receipt_digest':'receipt-'+str(start)},'items':[{'edition':'e1','uuid':'u1'},{'edition':'e2','uuid':'u2'}]}
        with patch('dreamer.cycle_media_backlog.reading_batch',return_value=batch):
            return agent_work.media_inputs(self.app,{'run_id':rid,'step':9,'start':start},key)

    def submit(self,rid,title,origin=None,finish_input=True):
        claim=agent_work.claim(self.app,{'run_id':rid,'step':9,'worker':'fixture'},title+'-claim')
        record={'kind':'narrative_entry','title':title,'source_refs':[e['id'] for e in claim['evidence']],
                'body':{'text':'A substantive fixture reading.', 'layer':'lore'}}
        if origin:record['body']['acquisition_batch']=origin
        return agent_work.submit(self.app,{'run_id':rid,'step':9,'worker':'fixture','claim_id':claim['claim_id'],
            'input_digest':claim['input_digest'],'summary':'Saved reading, wider work remains.',
            'result':{'records':[record],'finish_stage':False,'finish_input':finish_input,'remaining_work':'Cultivate remaining source batches.'}},title+'-submit')

    def test_existing_output_and_new_batch_advance_once_with_stage_specific_coverage(self):
        rid=self.prepare()
        self.submit(rid,'Legacy reading',{'run_id':rid,'child_id':'child-0','start':0,'end':8})
        # A historical receipt predating explicit input-completion flags.
        with self.app.store.connect(write=True) as db:
            u=next(u for u in cycle.units(db,rid) if u['stage']=='9')
            u['result']['completed_batches'][0].pop('input_complete');agent_work.save_unit(db,rid,u)
        before=coverage.read(self.app,rid)
        self.assertEqual(before['counts']['authored_items'],8)
        self.assertEqual(before['items'][0]['association'],'explicit_output_metadata')
        self.assertEqual(before['next_batch']['start'],8)
        attached=self.attach(rid,8,'attach-batch-eight')
        pending=coverage.read(self.app,rid)
        self.assertEqual(pending['counts']['authored_items'],8)
        self.assertEqual(pending['counts']['attached_items'],8)
        self.assertEqual(pending['next_batch']['start'],8)
        result=self.submit(rid,'Second reading')
        after=coverage.read(self.app,rid,limit=1)
        self.assertEqual(after['counts']['authored_items'],16)
        self.assertEqual(after['counts']['awaiting_acquisition'],8)
        self.assertEqual(after['counts']['held_items'],1)
        self.assertEqual(after['counts']['target_items'],33)
        self.assertEqual(after['next_batch']['start'],16)
        self.assertEqual(after['next_offset'],1)
        page=coverage.read(self.app,rid,offset=1,limit=1)
        self.assertEqual(page['items'][0]['outputs'],[result['outputs'][-1]])
        self.assertEqual(coverage.read(self.app,rid,step=1)['counts']['authored_items'],0)
        repeat=self.attach(rid,8,'reattach-completed-batch')
        self.assertTrue(repeat['reused']);self.assertEqual(repeat['batch'],attached['batch'])
        self.assertEqual(coverage.read(self.app,rid)['counts'],after['counts'])
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_older_pending_input_can_resume_without_reassigning_newer_work(self):
        rid=self.prepare();first=self.attach(rid,0,'first-attachment');self.attach(rid,8,'second-attachment')
        self.assertEqual(coverage.read(self.app,rid)['next_batch']['start'],0)
        self.attach(rid,0,'resume-first-attachment')
        packet=agent_work.read(self.app,rid,9)
        self.assertEqual(packet['active_input_batch'],first['batch']['id'])
        self.assertEqual(len(packet['input_batches']),2)
        claim=agent_work.claim(self.app,{'run_id':rid,'step':9,'worker':'fixture'},'active-first-claim')
        with self.assertRaises(Refusal):self.attach(rid,8,'cannot-switch-claim')
        self.assertFalse(coverage.read(self.app,rid)['can_pick_up'])
        agent_work.release(self.app,{'run_id':rid,'step':9,'worker':'fixture','claim_id':claim['claim_id'],'reason':'Continue fixture submission.'},'release-first-claim')
        self.submit(rid,'Resumed first reading')
        saved=agent_work.read(self.app,rid,9)
        self.assertEqual(saved['completed_batches'][-1]['input_batch'],first['batch']['id'])
        self.assertEqual(coverage.read(self.app,rid)['next_batch']['start'],8)
        cycle.control(self.app,{'run_id':rid,'action':'pause'},'pause-coverage-cycle')
        self.assertFalse(coverage.read(self.app,rid)['can_pick_up'])
        with self.assertRaises(Refusal):self.attach(rid,8,'cannot-switch-paused')

    def test_similar_legacy_name_or_wrong_parent_is_not_coverage(self):
        rid=self.prepare()
        self.submit(rid,'Unrelated reading',{'run_id':'another-cycle','child_id':'child-0','start':0,'end':8})
        self.submit(rid,'Wrong child reading',{'run_id':rid,'child_id':'different-child','start':8,'end':16})
        report=coverage.read(self.app,rid)
        self.assertEqual(report['counts']['authored_items'],0)
        self.assertEqual(report['next_batch']['start'],0)

    def test_draft_output_does_not_skip_unfinished_input(self):
        rid=self.prepare();self.attach(rid,0,'draft-reading-input')
        self.submit(rid,'Partial reading',{'run_id':rid,'child_id':'child-0','start':0,'end':8},finish_input=False)
        report=coverage.read(self.app,rid)
        self.assertEqual(report['counts']['authored_items'],0)
        self.assertEqual(report['next_batch']['start'],0)
        self.assertEqual(len(report['next_batch']['outputs']),1)
        self.submit(rid,'Finished reading')
        self.assertEqual(coverage.read(self.app,rid)['counts']['authored_items'],8)
        self.assertEqual(coverage.read(self.app,rid)['next_batch']['start'],8)

    def test_later_dream_credits_exact_completed_acquisition_once(self):
        rid=self.prepare()
        other=cycle.prepare(self.app,{'purpose':'Later dream continues saved acquisition',
            'sources':[media.SOURCE], 'source_refs':[],
            'stages':[{'step':9,'action':'author'}]},'later-dream')['run_id']
        self.attach(other,8,'later-reading')
        with self.app.store.connect(write=True) as db:
            u=next(u for u in cycle.units(db,other) if u['stage']=='9')
            b=u['result']['input_batches'][0]
            b.update(acquisition_run_id=rid,acquisition_start=8,acquisition_end=16)
            agent_work.save_unit(db,other,u)
        self.submit(other,'Later draft',finish_input=False)
        self.assertEqual(coverage.read(self.app,rid)['counts']['authored_items'],0)
        self.submit(other,'Later finished reading')
        result=coverage.read(self.app,rid)
        self.assertEqual(result['counts']['authored_items'],8)
        self.assertEqual(result['items'][1]['continued_in'],[{'run_id':other,'step':9}])
        self.assertEqual(result['next_batch']['start'],0)
        self.assertEqual(coverage.read(self.app,rid,step=1)['counts']['authored_items'],0)
        self.assertEqual(coverage.read(self.app,rid)['counts'],result['counts'])
        with self.app.store.connect(write=True) as db:
            u=next(u for u in cycle.units(db,other) if u['stage']=='9')
            u['result']['input_batches'][0]['media_batch']['receipt_digest']='different-receipt'
            agent_work.save_unit(db,other,u)
        self.assertEqual(coverage.read(self.app,rid)['counts']['authored_items'],0)


if __name__=='__main__':unittest.main()
