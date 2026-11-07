import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dreamer import attention,cycle,truth_overview,whole_coverage
from dreamer.service import Dreamer
from dreamer.store import Store

class AttentionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        root=Path(self.tmp.name);Store(root/'data').initialize();source=root/'intent.md';source.write_text('Finish the whole requested outcome.')
        (root/'data/sources.json').write_text(json.dumps({'intent':{'kind':'document','path':str(source),'title':'Intent'}}))
        self.app=Dreamer(root/'data');self.app.refresh(['intent'],'fixture-refresh')
    def test_attention_uses_current_origin_counts_and_keeps_board_gap_separate(self):
        from dreamer import metrics
        metrics.enable(self.app)
        data=metrics.result([],scope='fixture')
        data['directory']=[{'path':'/fixture','board_ids':[], 'assessment':{'origin':{'category':'Hapa Brewed'}}}]
        metrics.save(self.app,'nodes',data)
        first=attention.current(self.app)
        item=next(i for i in first['items'] if i['id']=='roles')
        self.assertIn('0 unresolved',item['summary'])
        self.assertIn('1 locations lack',item['summary'])
        data['directory'][0]['assessment']['origin']['category']='Origin unresolved'
        metrics.save(self.app,'nodes',data)
        second=attention.current(self.app)
        self.assertIn('1 unresolved',next(i for i in second['items'] if i['id']=='roles')['summary'])
        self.assertNotEqual(first['fingerprint'],second['fingerprint'])

    def state(self,state):
        return attention.reconcile({'board':{'watermark':state,'tasks':{'task':{'id':'task','title':'Full outcome','column':state,'acceptance':['All items'],'latest_status_event':{'id':state}}}}})
    @patch.object(attention,'SPECS',[('gap','memory','Finish coverage',[('board','task')],'Batch success is not full coverage.')])
    def test_task_changes_drive_live_summary_and_immutable_cycle_history(self):
        with patch.object(attention,'read_boards',return_value={'board':{'tasks':{}}}):
            self.assertEqual(attention.current(self.app)['items'][0]['state'],'needs_mapping')
        saved=[]
        for state in ['backlog','done']:
            with patch.object(attention,'current',return_value=self.state(state)):
                rid=cycle.prepare(self.app,{'purpose':'Reconcile attention','sources':['intent'],'stages':[{'step':6,'action':'context'}]},'prepare-'+state)['run_id']
                self.assertEqual(next(p for p in self.app.run(rid)['manifest']['stages'] if p['step']==8)['action'],'reconcile')
                cycle.advance(self.app,{'run_id':rid,'step':8},'attention-'+state)
                out=cycle.advance(self.app,{'run_id':rid,'step':6},'context-'+state)
                self.assertEqual(out['state'],'completed_for_scope')
                packet=self.app.record(out['outputs'][0]['id'])['body']
                self.assertIn('attention_receipt',next(s for s in packet['stages'] if s['step']==8))
                saved.append(self.app.run(rid))
                v=truth_overview.view(self.app);self.assertIn(state,next(a for a in v['areas'] if a['id']=='memory')['gap'])
        old=next(u for u in saved[0]['units'] if u['stage']=='8')['result']['attention']
        new=next(u for u in saved[1]['units'] if u['stage']=='8')['result']['attention']
        self.assertEqual(old['items'][0]['state'],'open');self.assertEqual(new['items'][0]['state'],'recorded_done')
        self.assertEqual(new['changes'][0]['before'],'Finish coverage: 1 backlog.')
        self.assertTrue(self.app.store.verify_history()['ok'])
    def test_finite_metadata_selection_is_inspectable_and_not_backup(self):
        run={'id':'r','created_at':'2026-11-06','status':'complete','manifest':{'kind':'media_ingest','mode':'discovery','lane':'video','max_items':16},'units':[{'result':{'receipt':{'page':{'items':[{'uuid':'a','title':'A','state':'metadata_unchanged'},{'uuid':'b','title':'B','state':'metadata_changed'}],'start_cursor':16,'cursor':18,'frozen_upper':100},'counts':{'metadata_unchanged':1,'metadata_changed':1}}}}]}
        with patch.object(self.app,'run',return_value=run):
            first=whole_coverage.selection(self.app,'r',limit=1);second=whole_coverage.selection(self.app,'r',first['next_cursor'],1)
        self.assertEqual(first['total'],2);self.assertEqual(first['items'][0]['uuid'],'a');self.assertEqual(second['items'][0]['uuid'],'b');self.assertIsNone(second['next_cursor']);self.assertIn('Metadata comparison only',first['meaning'])
    def test_reconciliation_accompanies_context_without_a_manual_step(self):
        rid=cycle.prepare(self.app,{'purpose':'Keep attention current','sources':['intent'],'stages':[{'step':6,'action':'context'}]},'auto-prepare')['run_id']
        result=cycle.advance(self.app,{'run_id':rid,'step':6},'auto-context')
        self.assertEqual(result['state'],'completed_for_scope')
        u=next(u for u in self.app.run(rid)['units'] if u['stage']=='8')
        self.assertEqual(u['status'],'accepted');self.assertIn('attention',u['result'])
        before=self.app.store.verify_history();self.assertEqual(result,cycle.advance(self.app,{'run_id':rid,'step':6},'auto-context'));self.assertEqual(before,self.app.store.verify_history())
    @patch.object(attention,'SPECS',[('subscriber','apps','Viewer work',[('board','task')],'')])
    def test_detail_content_changes_even_when_task_status_is_unchanged(self):
        task={'id':'task','title':'Viewer controls','column':'backlog','description':'Define the video input.','acceptance':['A usable video input.'],'blockers':[{'reason':'Need a supported source','cleared':False},{'reason':'Old issue','cleared':True}]}
        first=attention.reconcile({'board':{'tasks':{'task':task}}})
        task['description']='Define video and Tarot inputs.'
        second=attention.reconcile({'board':{'tasks':{'task':task}}})
        self.assertNotEqual(first['fingerprint'],second['fingerprint'])
        self.assertEqual(first['items'][0]['tasks'][0]['description'],'Define the video input.')
        self.assertEqual(second['items'][0]['tasks'][0]['description'],'Define video and Tarot inputs.')
        self.assertEqual(len(second['items'][0]['tasks'][0]['blockers']),1)
        self.assertIn('Tarot',second['items'][0]['explanation']['what'])
        self.assertIn('No backend API',second['items'][0]['explanation']['today'])
