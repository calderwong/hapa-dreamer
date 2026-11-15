import json,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
import test_reading_publication as fixture
from dreamer import source_refresh as sr, capture_execution as ce,cycle,cycle_owners
from dreamer.cycle_execution import Coordinator
from dreamer.store import Refusal
from types import SimpleNamespace

class SourceRefreshTests(unittest.TestCase):
    setUp=fixture.PublicationTests.setUp
    spawn=fixture.PublicationTests.spawn
    finish=fixture.PublicationTests.finish
    captured=fixture.PublicationTests.captured
    reading_child=fixture.PublicationTests.reading_child

    def source_child(self,**options):
        def launch(argv,**kw):
            self.options=kw
            return self.real_popen([sys.executable,'-E','-s','-B',str(Path(__file__).with_name('source_refresh_fixture.py')),json.dumps({**json.loads(argv[-1]),**options})],**kw)
        return patch.object(ce.subprocess,'Popen',side_effect=launch)

    def inventory(self):
        return patch.object(sr,'inventory',return_value=[{'source_id':'source:fixture','adapter':'openai_export','locator':'/fixture'}])

    def test_shared_handle_receipt_replay_and_lost_ack(self):
        rid=self.captured()
        with self.inventory(),self.source_child():started=self.worker.refresh_sources({'run_id':rid},'sources-start')
        child=self.worker.child
        self.assertEqual(self.worker.refresh_sources({'run_id':rid},'sources-start'),{**started,'state':'starting'})
        with patch.object(self.worker,'_message'):self.finish()
        self.assertEqual(self.app.run(rid)['units'][0]['result']['source_refresh']['state'],'awaiting_receipt')
        with patch.object(ce.subprocess,'Popen') as spawn:self.worker.sources_reconcile({'run_id':rid},'sources-readback');spawn.assert_not_called()
        u=self.app.run(rid)['units'][0]['result'];self.assertEqual(u['source_refresh']['receipt']['added_messages'],7);self.assertEqual(u['receipt']['latest']['status'],'complete')
        with self.inventory(),self.assertRaises(Refusal):self.worker.refresh_sources({'run_id':rid},'sources-no-repeat')
        with self.assertRaises(ProcessLookupError):os.kill(child.pid,0)
        self.assertEqual(len(self.options['pass_fds']),1)

    def test_cycle_runs_sources_before_reading_and_propagates_pause(self):
        rid=self.captured();payload={'purpose':'all source capture','sources':['fixture'],'stages':[{'step':0,'action':'execute','request':{'run_id':rid,'publish_reading':True,'refresh_sources':True}}]}
        run=cycle.prepare(self.app,payload,'source-cycle')['run_id'];co=Coordinator(self.app,self.worker,SimpleNamespace(child=None))
        with self.inventory(),self.source_child():started=co.continue_run({'run_id':run},'sources-cycle-start')
        self.assertEqual(started['operation'],'sources_refresh');self.finish()
        with self.reading_child():reading=co.continue_run({'run_id':run},'sources-cycle-reading')
        self.assertEqual(reading['operation'],'reading_publish');self.finish()
        self.assertEqual(co.continue_run({'run_id':run},'sources-cycle-finish')['accepted_step'],0)
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_stop_keeps_capture_and_never_relaunches(self):
        rid=self.captured()
        with self.inventory(),self.source_child(stall=True):self.worker.refresh_sources({'run_id':rid},'sources-stall')
        child=self.worker.child;self.worker.stop({'run_id':rid},'sources-stop')
        self.assertIsNotNone(child.poll());u=self.app.run(rid)['units'][0]['result']
        self.assertEqual(u['source_refresh']['reason'],'operator_stopped');self.assertEqual(u['receipt']['latest']['status'],'complete')
        with self.inventory(),patch.object(ce.subprocess,'Popen') as spawn,self.assertRaises(Refusal):self.worker.refresh_sources({'run_id':rid},'sources-unreconciled')
        spawn.assert_not_called()
