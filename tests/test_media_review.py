"""Review checkpoints over the existing synthetic catalog; no owner execution."""
import json
import sqlite3
import unittest
from unittest.mock import patch
from datetime import datetime, timedelta, timezone
import test_media as fixtures
from dreamer import media_review as review, cycle, discovery, lineage
from dreamer.service import Dreamer
from dreamer.store import Refusal


class MediaReviewTests(unittest.TestCase):
    def setUp(self):fixtures.MediaTests.setUp(self)

    def prepare(self,start='existing',key='review-prepare'):
        return review.prepare(self.app,{'start':start} if start else {},key)['run_id']

    def decide(self,rid,oid,choice='selected',key=None):
        v=review.inspect(self.app,rid,oid)
        return review.decide(self.app,{'run_id':rid,'observation_id':oid,'digest':v['digest'],
            'actor':'Fixture reviewer','reason':'Selected exact source for further interpretation.' if choice=='selected' else 'No additional useful candidate in this analysis.',
            'disposition':choice},key or 'review-decide-'+oid)

    def append(self,count=1):
        with sqlite3.connect(self.path) as db:
            for n in range(4,4+count):
                db.execute("INSERT INTO observations SELECT ?,analysis,asset,revision,kind,stream,start_us,end_us,bbox,payload,artifact,producer,uncertainty,'1990-01-01' FROM observations WHERE id='o1'",('o'+str(n),))

    def test_two_interrupted_decisions_resume_same_window_then_late_delta(self):
        rid=self.prepare();native=self.path.read_bytes()
        a=self.decide(rid,'o1');self.assertEqual(a['remaining'],2)
        for oid in ['o2','o3']:
            original=self.app.store.event
            def interrupted(db,typ,payload,key):
                if typ=='media.review_decided':raise RuntimeError('interrupted before atomic commit')
                return original(db,typ,payload,key)
            with patch.object(self.app.store,'event',side_effect=interrupted):
                with self.assertRaises(RuntimeError):self.decide(rid,oid)
            self.app=Dreamer(self.data)
            self.assertEqual(self.prepare(None,'resume-'+oid),rid)
            self.assertEqual(review.latest(self.app)['run']['checkpoint'],0)
            self.assertEqual(len(self.app.evidence()['items']),1 if oid=='o2' else 2)
            result=self.decide(rid,oid,'no_candidate')
            with patch.object(review,'inspected',side_effect=AssertionError('replay must not reread')):
                # Stable complete request replay returns the first accepted response.
                v=result
                payload={'run_id':rid,'observation_id':oid,'digest':v['digest'],'actor':'Fixture reviewer','reason':'No additional useful candidate in this analysis.','disposition':'no_candidate'}
                self.assertEqual(review.decide(self.app,payload,'review-decide-'+oid),result)
        self.assertEqual(self.path.read_bytes(),native)
        t=review.latest(self.app)['run'];self.assertEqual((t['checkpoint'],t['pending'],t['selected'],t['no_candidate']),(3,0,1,2))
        events=self.app.store.verify_history()['events'];self.prepare(None,'review-no-new');self.assertEqual(self.app.store.verify_history()['events'],events)
        self.append();next_id=self.prepare(None,'review-next-delta')
        self.assertEqual([x['id'] for x in self.app.run(next_id)['manifest']['items']],['o4'])
        self.assertEqual(review.inspect(self.app,next_id,'o4')['body']['observation']['created'],'1990-01-01')

    def test_explicit_baseline_does_not_claim_existing_reviewed(self):
        with self.assertRaises(Refusal):self.prepare(None)
        rid=self.prepare('from_now');r=self.app.run(rid)
        self.assertEqual(r['status'],'baseline');self.assertEqual(r['units'],[])
        self.assertEqual(r['media_review_progress']['checkpoint'],3)
        self.assertIn('not reviewed',r['manifest']['baseline_excluded']['meaning'])
        with self.assertRaises(Refusal):self.prepare('from_now','reset-baseline')
        self.append();n=self.prepare(None,'baseline-next')
        self.assertEqual([x['id'] for x in self.app.run(n)['manifest']['items']],['o4'])

    def test_freeze_oldest_128_does_not_skip_tail_or_new_arrivals(self):
        self.append(128);rid=self.prepare();r=self.app.run(rid)
        self.assertEqual(len(r['units']),128);self.assertEqual(r['manifest']['upper'],128)
        self.assertTrue(r['manifest']['more_at_prepare'])
        self.assertEqual(r['manifest']['items'][0]['id'],'o1')
        self.assertEqual(r['manifest']['items'][-1]['id'],'o128')
        self.assertEqual(self.prepare(None,'reuse-active'),rid)
        with self.assertRaises(Refusal):review.inspect(self.app,rid,'o129')
        for n in range(1,129):self.decide(rid,'o'+str(n),'no_candidate')
        next_id=self.prepare(None,'review-next-chunk')
        self.assertEqual([x['id'] for x in self.app.run(next_id)['manifest']['items']],['o129','o130','o131'])

    def test_unavailable_item_stays_pending_and_new_arrival_waits(self):
        rid=self.prepare();self.append()
        self.assertEqual(self.prepare(None,'reuse-with-new-arrival'),rid)
        with self.assertRaises(Refusal):review.inspect(self.app,rid,'o4')
        with sqlite3.connect(self.path) as db:db.execute("DELETE FROM observations WHERE id='o2'")
        with self.assertRaises(Refusal):self.decide(rid,'o2')
        self.decide(rid,'o1');self.decide(rid,'o3','no_candidate')
        t=review.latest(self.app)['run'];self.assertEqual((t['pending'],t['checkpoint']),(1,0))

    def test_stale_content_identity_and_checkpoint_refuse_without_advancement(self):
        rid=self.prepare();v=review.inspect(self.app,rid,'o1')
        with sqlite3.connect(self.path) as db:db.execute("UPDATE observations SET payload=? WHERE id='o1'",(json.dumps({'text':'changed'}),))
        with self.assertRaises(Refusal):review.decide(self.app,{'run_id':rid,'observation_id':'o1','digest':v['digest'],'actor':'Fixture','reason':'Old inspected content','disposition':'selected'},'stale-decision')
        self.assertEqual(review.latest(self.app)['run']['pending'],3)
        with sqlite3.connect(self.path) as db:db.execute("UPDATE observations SET analysis='new-analysis' WHERE id='o1'")
        with self.assertRaises(Refusal):review.inspect(self.app,rid,'o1')
        self.assertEqual(review.latest(self.app)['run']['checkpoint'],0)

    def test_checkpoint_replacement_and_route_drift_do_not_reset(self):
        self.prepare('from_now')
        with sqlite3.connect(self.path) as db:db.execute("UPDATE observations SET id='replaced-o3' WHERE id='o3'")
        with self.assertRaises(Refusal):self.prepare(None,'replaced-boundary')
        self.app.sources.config['photos-catalog']['identity']=[0,0]
        self.assertIn('route_error',review.latest(self.app))
        with self.assertRaises(Refusal):self.prepare(None,'replaced-route')

    def test_decision_evidence_enters_existing_cycle_and_retains_review_lineage(self):
        self.app.refresh(['photos-catalog'],'review-source-refresh')
        rid=self.prepare();out=self.decide(rid,'o1');ev=out['evidence_id']
        with self.app.store.connect() as db:
            graph,_=lineage.graph(self.app,db)
            self.assertIn('evidence|'+ev,graph['run|'+rid]['dependencies'])
            discovery._permit(self.app,db,'run',self.app.run(rid))
        cycle_id=cycle.prepare(self.app,{'purpose':'Cultivate a reviewed media source','sources':['photos-catalog'],'source_refs':[ev],
          'deadline':(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat(),
          'stages':[{'step':0,'action':'mine'},{'step':6,'action':'context'}]},'review-cycle-prepare')['run_id']
        mining={'actor':'Fixture agent','method':'Exact saved citation review','text':'The screenshot may repeat a discussion.','limitations':'Not independent corroboration.','candidates':[],'no_candidate_reason':'No distinct concept after deeper review.'}
        cycle.advance(self.app,{'run_id':cycle_id,'step':0,'mining':mining},'review-cycle-mine')
        result=cycle.advance(self.app,{'run_id':cycle_id,'step':6},'review-cycle-context')
        self.assertEqual(result['state'],'completed_for_scope')
        self.assertEqual(review.latest(self.app)['run']['pending'],2)
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(ev,))
        with self.assertRaises(Refusal):self.app.run(rid)

    def test_invalid_disposition_and_completed_decision_cannot_overwrite(self):
        rid=self.prepare();self.decide(rid,'o1')
        with self.assertRaises(Refusal):self.decide(rid,'o1','no_candidate','different-decision')
        with self.assertRaises(Refusal):self.decide(rid,'o2','deferred','invalid-decision')
        self.assertEqual(review.latest(self.app)['run']['pending'],2)
