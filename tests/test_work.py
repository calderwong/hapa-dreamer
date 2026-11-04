import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal
from dreamer.sources import Sources
from dreamer.reading import expand
from dreamer.board_projection import replay,VERSION
from dreamer import work


class WorkTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-work-');self.root=Path(self.tmp.name);self.log=self.root/'events.ndjson';self.doc=self.root/'intent.md';self.doc.write_text('Preserve useful source evidence.')
        self.events=[{'id':'e1','type':'task_created','task_id':'a','actor':'Owner','ts':'2026-01-01T00:00:00Z','payload':{'title':'Task A','column':'ready','owner':'Owner','priority':'P1','dependsOn':['b'],'acceptance':['Open exact evidence.']}},
          {'id':'e2','type':'task_created','task_id':'b','actor':'Owner','ts':'2026-01-02T00:00:00Z','payload':{'title':'Task B','column':'backlog','dependsOn':['a']}}]
        self.write();Store(self.root/'data').initialize();self.config={'board':{'kind':'board','path':str(self.log),'project_id':'fixture'},'doc':{'kind':'document','path':str(self.doc)}}
        (self.root/'data/sources.json').write_text(json.dumps(self.config));self.app=Dreamer(self.root/'data');self.app.refresh(['board','doc'],'initial-work-refresh')
        self.ref=self.app.evidence(source='doc')['items'][0]['id']
        self.goal=self.app.save_record({'kind':'goal','title':'Fixture intention','source_refs':[self.ref],'body':{'text':'Preserve evidence.','subject':'Fixture','objective_type':'goal','basis':'source_declared','status':'active','known_at':None,'time_note':'Unknown in fixture.','author':'Fixture'}},'work-fixture-goal')
    def tearDown(self):self.tmp.cleanup()
    def write(self):self.log.write_text(''.join(json.dumps(e)+'\n' for e in self.events))
    def proposal(self):
        d=work.diagnose(self.app,'board');item=d['items'][0];t=item['task']
        return {'kind':'board_proposal','title':'Make the evidence check explicit','source_refs':[item['evidence_id'],self.ref],'body':{'baseline':{'evidence_id':item['evidence_id'],'source_id':'board','project_id':'fixture','task_id':'a','native_watermark':item['locator']['sha256']},'changes':{'acceptance':{'before':t['acceptance'],'after':t['acceptance']+['Retain the exact revision.']}},'rationale':'Improve evidence recovery.','impact':'A reviewer can return to the exact source.','responsible_owner':'Owner','author':'Fixture','review_state':'proposed','priority_assessment':{'precedence':'goal_value','human_constraints':'No deadline known.','blockers':'B remains unfinished.','benefit':'Evidence survives handoff.','effort':'Small scoped description; not cross-owner effort calibration.','uncertainty':'Does not prove implementation.'},'acceptance':['Exact source can be reopened.'],'objectives':[{'id':self.goal['id'],'revision':1}]}}
    def test_owner_assignment_blocking_status_and_receipts_are_projected(self):
        events=self.events+[{'id':'e3','type':'task_assigned','task_id':'a','payload':{'owner':'Reviewer'}},{'id':'e4','type':'task_blocked','task_id':'a','payload':{'reason':'Owner pause'}},{'id':'e5','type':'task_unblocked','task_id':'a','payload':{'nextColumn':'in_progress'}},{'id':'e6','type':'task_status_changed','task_id':'a','payload':{'status':'completed'}}]
        t=replay(events)[0];self.assertEqual(t['owner'],'Reviewer');self.assertEqual(t['column'],'done');self.assertTrue(t['blockers'][0]['cleared']);self.assertEqual(t['latest_status_event']['id'],'e6')
        events.append({'id':'checkpoint','type':'checkpoint','task_id':'a','ts':'later','payload':{}})
        self.assertNotEqual(replay(events)[0]['updated_at'],'later')
        self.assertEqual(replay(events,'hapa.dreamer.board-projection.v2')[0]['updated_at'],'later')
    def test_diagnostics_detect_cycles_dependencies_and_do_not_invent_failure(self):
        before=self.log.read_bytes();d=work.diagnose(self.app,'board');a=d['items'][0]
        self.assertIn('dependency_cycle',a['flags']);self.assertIn('ready_without_completed_dependencies',a['flags']);self.assertIn('quiet_30_days_not_failure',a['flags']);self.assertIsNone(d['wip_limit']);self.assertEqual(before,self.log.read_bytes())
        first=work.diagnose(self.app,'board',limit=1);self.assertEqual(work.diagnose(self.app,'board',after=first['next_cursor'],watermark=first['watermark'])['items'][0]['task']['id'],'b')
        self.events.append({'type':'task_moved','task_id':'b','payload':{'to':'done'}});self.write();self.app.refresh(['board'],'work-snapshot-next')
        with self.assertRaises(Refusal):work.diagnose(self.app,'board',after=1,watermark=first['watermark'])
    def test_legacy_citation_expansion_stays_legacy_while_new_snapshot_is_versioned(self):
        # Construct an exact legacy locator and observation without changing native bytes.
        native=self.app.sources.inspect('board');new=native['records'][0];legacy=copy.deepcopy(new);legacy['locator'].pop('projection_version')
        old=json.loads(expand(self.app.sources,legacy)['text']);current=json.loads(expand(self.app.sources,new)['text'])
        self.assertNotIn('latest_status_event',old);self.assertIn('latest_status_event',current)
        self.assertNotEqual(native['watermark'],native['body']['watermark']);self.assertEqual(new['locator']['projection_version'],VERSION)
    def test_proposal_validation_and_disposition_preserve_exact_prior_editions(self):
        original=self.log.read_bytes();p=self.proposal();saved=self.app.save_record(p,'proposal-save-one');self.assertEqual(saved,self.app.save_record(p,'proposal-save-one'))
        for change in ['wrong_before','wrong_project','no_goal','false_applied']:
            bad=copy.deepcopy(p)
            if change=='wrong_before':bad['body']['changes']['acceptance']['before']=[]
            if change=='wrong_project':bad['body']['baseline']['project_id']='another-owner'
            if change=='no_goal':bad['body']['objectives']=[]
            if change=='false_applied':bad['body']['review_state']='applied'
            with self.assertRaises(Refusal):self.app.save_record(bad,'invalid-'+change)
        updated=copy.deepcopy(p);updated.update(id=saved['id'],expected_revision=1);updated['body'].update(review_state='deferred',decision_reason='Wait for owner review.',change_reason='Defer while preserving the proposed diff.')
        self.app.save_record(updated,'proposal-defer');self.assertEqual(self.app.record(saved['id'],1)['body']['review_state'],'proposed');self.assertEqual(self.app.record(saved['id'])['body']['review_state'],'deferred');self.assertEqual(original,self.log.read_bytes())
    def test_native_preflight_detects_concurrent_event_even_when_fields_unchanged(self):
        saved=self.app.save_record(self.proposal(),'proposal-preflight');c=work.check_proposal(self.app,saved['id']);self.assertEqual(c['state'],'same_native_event_watermark');self.assertFalse(c['apply_supported'])
        self.events.append({'id':'later','type':'task_comment','task_id':'b','payload':{'body':'Concurrent owner work.'}});self.write();before=self.log.read_bytes()
        c=work.check_proposal(self.app,saved['id']);self.assertEqual(c['state'],'board_changed_requires_review');self.assertEqual(c['field_conflicts'],{});self.assertEqual(before,self.log.read_bytes())
        self.events.append({'type':'task_updated','task_id':'a','payload':{'acceptance':['New owner criteria']}});self.write();self.assertIn('acceptance',work.check_proposal(self.app,saved['id'])['field_conflicts'])
    def test_native_route_change_and_inherited_goal_restriction_refuse(self):
        saved=self.app.save_record(self.proposal(),'proposal-restriction');other=self.root/'other.ndjson';other.write_bytes(self.log.read_bytes());self.app.sources.config['board']['path']=str(other)
        with self.assertRaises(Refusal):work.check_proposal(self.app,saved['id'])
        self.app.sources.config['board']['path']=str(self.log)
        self.app.store.mutation('work-restrict-goal',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        with self.assertRaises(Refusal):self.app.record(saved['id'])
        self.assertEqual(self.app.records('board_proposal')['items'][0]['title'],'Restricted authored record')


if __name__=='__main__':unittest.main()
