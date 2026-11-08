"""Whole-population coordination with real saved pages; no spawned workers."""
import json
import sqlite3
import unittest
from types import SimpleNamespace
from unittest.mock import patch
import test_media_ingest as fixtures
from test_cycle_execution import source
from dreamer import cycle, media_ingest
from dreamer.cycle_execution import Coordinator
from dreamer.store import Refusal, digest


class PopulationTests(unittest.TestCase):
    setUp = fixtures.IngestTests.setUp
    native = fixtures.IngestTests.native

    def setup_round(self):
        source(self.app)
        with sqlite3.connect(self.journal.parent/'dreamer-deltas.sqlite') as db:
            db.executescript('CREATE TABLE rounds(id PRIMARY KEY,upper_seq,cursor,state);'
                'CREATE TABLE pages(request PRIMARY KEY,result);'
                'CREATE TABLE windows(request PRIMARY KEY,round,start_seq,page_size,max_pages,result);')
            db.execute('INSERT INTO rounds VALUES(?,?,?,?)',('round-1',4,0,'active'))
        self.first=media_ingest.prepare(self.app,{'purpose':'Known population','mode':'discovery',
            'lane':'stills','round_id':'round-1','max_items':2,'max_pages':1},'population-first-window')['run_id']
        self.complete(self.first,0,2)
        self.rid=cycle.prepare(self.app,{'purpose':'Continue whole known population','sources':['fixture'],
            'stages':[{'step':7,'action':'execute','request':{'run_id':self.first,'continue_round':True}}]},'population-cycle')['run_id']
        self.c=Coordinator(self.app,SimpleNamespace(child=None),SimpleNamespace(child=None))

    def complete(self,rid,start,end,registered=False):
        m=self.app.run(rid)['manifest'];native=m['native_request']
        items=[{'uuid':f'u{i}','state':'metadata_unchanged'} for i in range(start,end)]
        counts={'metadata_unchanged':len(items)} if items else {}
        page={'request_id':native+':0','round':'round-1','start_cursor':start,'cursor':end,
              'frozen_upper':4,'round_complete':end==4,'items':items,'counts':counts}
        window={'request_id':native,'round':'round-1','start_cursor':start,'cursor':end,
                'frozen_upper':4,'round_complete':end==4,'counts':counts,'page_size':2,'max_pages':1,
                'pages':[{'request_id':page['request_id'],'digest':digest(page)}],'window_complete':True}
        with sqlite3.connect(self.journal.parent/'dreamer-deltas.sqlite') as db:
            db.execute('INSERT OR REPLACE INTO pages VALUES(?,?)',(page['request_id'],json.dumps(page)))
            db.execute('INSERT OR REPLACE INTO windows VALUES(?,?,?,?,?,?)',(native,'round-1',start,2,1,json.dumps(window)))
            db.execute('UPDATE rounds SET cursor=?,state=?',(end,'complete' if end==4 else 'active'))
        receipt={'ok':True,'request_id':native,'execution':{'state':'complete'},'window':window,
                 'launch':{'registered':registered,'running':False}}
        with patch.object(media_ingest,'invoke',return_value=receipt):
            media_ingest.advance(self.app,{'run_id':rid,'action':'inspect'},'complete-'+rid+str(start)+str(end)+str(registered))

    def proceed(self,key):return self.c.continue_run({'run_id':self.rid},key)

    def test_two_windows_retain_target_and_outputs_without_accepting_backup(self):
        self.setup_round();self.complete(self.first,0,2,registered=True)
        receipt=self.app.run(self.first)['media_ingest']['receipt'];receipt['launch']['registered']=False
        with patch.object(media_ingest,'invoke',return_value=receipt) as release:
            self.assertEqual(self.proceed('population-release')['operation'],'media_advance')
            self.assertEqual(release.call_args.args[1][0],'release')
        result=self.proceed('population-next-window');second=result['child_id']
        self.assertNotEqual(second,self.first)
        self.assertEqual(self.proceed('population-next-window'),result)
        self.assertEqual(self.app.run(second)['manifest']['round_id'],'round-1')
        self.complete(second,2,4)
        final=self.proceed('population-finished-metadata')
        self.assertEqual(final['state'],'held')
        self.assertEqual(final['media_population']['cursor'],4)
        unit=next(u for u in self.app.run(self.rid)['units'] if u['stage']=='7')
        self.assertNotEqual(unit['status'],'accepted')
        self.assertEqual({r['id'] for r in unit['result']['outputs']},{self.first,second})
        owner=next(o for o in self.app.run(self.rid)['owner_progress'] if o['step']==7)
        self.assertEqual(owner['run']['id'],second)
        self.assertEqual(owner['media_population']['cursor'],4)
        self.assertEqual(self.proceed('population-await-cultivation')['state'],'waiting_for_agent')
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_lost_parent_commit_reuses_prepared_window_and_pause_blocks_progress(self):
        self.setup_round();save=self.c.save_native
        def fail(rid,uid,changes,key,accepted=False):
            if key.endswith(':result'):raise RuntimeError('lost parent result')
            return save(rid,uid,changes,key,accepted)
        with patch.object(self.c,'save_native',side_effect=fail):
            with self.assertRaises(RuntimeError):self.proceed('population-lost-parent')
        with self.app.store.connect() as db:
            before=db.execute("SELECT count(*) FROM runs WHERE json_extract(manifest,'$.kind')='media_ingest'").fetchone()[0]
        self.assertTrue(self.proceed('population-lost-parent')['recovered'])
        result=self.proceed('population-recover-parent')
        with self.app.store.connect() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM runs WHERE json_extract(manifest,'$.kind')='media_ingest'").fetchone()[0],before)
        self.assertNotEqual(result['child_id'],self.first)
        self.c.control({'run_id':self.rid,'action':'pause'},'population-pause')
        with self.assertRaises(Refusal):self.proceed('population-do-not-restart')

    def test_nonadvancement_and_changed_target_do_not_create_retry_windows(self):
        self.setup_round();self.complete(self.first,2,2)
        result=self.proceed('population-no-progress')
        self.assertIn('no cursor progress',result['reason'])
        with sqlite3.connect(self.journal.parent/'dreamer-deltas.sqlite') as db:db.execute('UPDATE rounds SET upper_seq=5')
        with self.assertRaisesRegex(Refusal,'target changed'):self.proceed('population-target-changed')

    def test_failed_native_window_holds_without_repeated_reconciliation(self):
        self.setup_round()
        second=self.proceed('population-before-failure')['child_id']
        receipt={'ok':True,'execution':{'state':'needs_review'},'launch':{'registered':True,'running':False}}
        with patch.object(media_ingest,'invoke',return_value=receipt):
            media_ingest.advance(self.app,{'run_id':second,'action':'inspect'},'population-native-failure')
        with patch.object(media_ingest,'invoke') as no_retry:
            self.assertEqual(self.proceed('population-hold-failure')['state'],'held')
            self.assertEqual(self.proceed('population-still-held')['state'],'held')
            no_retry.assert_not_called()

    def repaired_pair(self):
        self.owner['files']={'worker.py':'old-code'}
        self.setup_round()
        failed=self.proceed('repair-create-second')['child_id']
        receipt={'ok':True,'request_id':self.app.run(failed)['manifest']['native_request'],'execution':{'state':'needs_review'},'launch':{'registered':False,'running':False}}
        with patch.object(media_ingest,'invoke',return_value=receipt):
            media_ingest.advance(self.app,{'run_id':failed,'action':'inspect'},'repair-inspected-released')
        self.owner['files']={'worker.py':'new-code'}
        new=media_ingest.prepare(self.app,{'purpose':'Reviewed repaired continuation','mode':'discovery','lane':'stills','round_id':'round-1','max_items':2,'max_pages':1},'repair-new-request')['run_id']
        return {'run_id':self.rid,'predecessor':failed,'successor':new,'reason':'Verified startup fix with unchanged source and budgets.'}

    def test_reviewed_repair_preserves_population_and_failed_history(self):
        p=self.repaired_pair();before=self.app.run(self.rid)['manifest'];failed=self.app.run(p['predecessor'])['manifest']
        result=self.c.media_repair(p,'reviewed-repair-binding')
        self.assertEqual(result,self.c.media_repair(p,'reviewed-repair-binding'))
        self.assertEqual(result['population']['cursor'],2)
        self.assertEqual(self.app.run(self.rid)['manifest'],before)
        self.assertEqual(self.app.run(p['predecessor'])['manifest'],failed)
        self.complete(p['successor'],2,4)
        self.assertEqual(self.proceed('repaired-population-finished')['media_population']['cursor'],4)
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_repair_rejects_running_stopped_and_retargeted_requests(self):
        p=self.repaired_pair()
        original=self.app.run(p['predecessor'])['media_ingest']['receipt']
        for receipt in ({**original,'stop_requested':True},{**original,'launch':{'registered':True,'running':True}}):
            with patch.object(media_ingest,'invoke',return_value=receipt):
                media_ingest.advance(self.app,{'run_id':p['predecessor'],'action':'inspect'},'repair-reject-'+digest(receipt))
            with self.assertRaises(Refusal):self.c.media_repair(p,'repair-reject-binding-'+digest(receipt))
        with patch.object(media_ingest,'invoke',return_value=original):
            media_ingest.advance(self.app,{'run_id':p['predecessor'],'action':'release'},'repair-release-again')
        self.owner['root']='other-owner'
        with self.assertRaises(Refusal):self.c.media_repair(p,'repair-reject-other-owner')


if __name__=='__main__':unittest.main()
