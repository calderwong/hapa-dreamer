import json,os,sys,unittest,sqlite3
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import test_capture_execution as fixture
from dreamer import capture_execution as ce,cycle
from dreamer.cycle_execution import Coordinator
from dreamer.store import encoded,now,Refusal

class PublicationTests(unittest.TestCase):
    setUp=fixture.CaptureExecutionTests.setUp
    spawn=fixture.CaptureExecutionTests.spawn
    finish=fixture.CaptureExecutionTests.finish

    def test_later_source_refresh_requires_new_reading_target(self):
        capture=self.captured()
        with self.reading_child():self.worker.publish({'run_id':capture},'first-reading')
        self.finish()
        old=self.app.run(capture)['units'][0]['result']['reading']['native_key']
        with self.app.store.connect(write=True) as db:
            u=ce.unit(db,capture);u['source_refresh']={'state':'observed','receipt':{'status':'complete','text_weights':{'message_watermark':9}}}
            db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded(u),capture))
        with self.reading_child():result=self.worker.publish({'run_id':capture},'updated-reading')
        self.assertEqual(result['target_watermark'],9)
        self.finish()
        current=self.app.run(capture)['units'][0]['result']['reading']
        self.assertNotEqual(current['native_key'],old)
        self.assertEqual(current['target_watermark'],9)
        self.assertEqual(current['state'],'observed')

    def captured(self):
        with self.spawn():result=self.worker.start(self.p,'publication-capture')
        self.finish();rid=result['run_id']
        with self.app.store.connect(write=True) as db:
            u=ce.unit(db,rid);u['receipt']['publication']={'source_watermark':3}
            db.execute('UPDATE units SET result=? WHERE run_id=?',(encoded(u),rid))
            db.execute('INSERT OR IGNORE INTO sources VALUES(?,?,?,?,?,?)',('fixture','document','available','v1',now(),encoded({})))
        with sqlite3.connect(self.database) as db:
            db.execute('CREATE TABLE IF NOT EXISTS corpus_messages(row_id INTEGER PRIMARY KEY)')
        return rid

    def test_inbox_only_delta_advances_publication_without_reimport(self):
        capture=self.captured()
        with self.reading_child():self.worker.publish({'run_id':capture},'inbox-before')
        self.finish()
        with sqlite3.connect(self.database) as db:
            db.execute('INSERT INTO corpus_messages VALUES(18)')
        with self.reading_child():result=self.worker.publish({'run_id':capture},'inbox-after')
        self.assertEqual(result['target_watermark'],18)
        self.finish()
        self.assertEqual(self.app.run(capture)['units'][0]['result']['reading']['state'],'observed')
        with self.assertRaisesRegex(Refusal,'already has'):
            self.worker.publish({'run_id':capture},'inbox-unchanged')

    def reading_child(self,**options):
        def launch(argv,**kw):
            payload={**json.loads(argv[-1]),**options}
            self.options=kw
            return self.real_popen([sys.executable,'-E','-s','-B',str(Path(__file__).with_name('reading_execution_fixture.py')),json.dumps(payload)],**kw)
        return patch.object(ce.subprocess,'Popen',side_effect=launch)

    def test_cycle_waits_for_reading_then_accepts_verified_edition(self):
        capture=self.captured()
        rid=cycle.prepare(self.app,{'purpose':'Capture and publish','sources':['fixture'],'stages':[{'step':0,'action':'execute','request':{'run_id':capture,'publish_reading':True}},{'step':6,'action':'context'}]},'reading-cycle')['run_id']
        c=Coordinator(self.app,self.worker,SimpleNamespace(child=None))
        with self.reading_child():started=c.continue_run({'run_id':rid},'reading-start')
        self.assertEqual(started['operation'],'reading_publish');child=self.worker.child
        self.assertEqual(c.continue_run({'run_id':rid},'reading-start'),started)
        self.finish()
        self.assertEqual(c.continue_run({'run_id':rid},'reading-accept')['accepted_step'],0)
        self.assertEqual(c.continue_run({'run_id':rid},'reading-context')['state'],'completed_for_scope')
        u=self.app.run(capture)['units'][0]['result']
        self.assertEqual(u['reading']['receipt']['turns'],2);self.assertEqual(u['receipt']['processed_bytes'],240)
        self.assertEqual(u['reading']['attempts'],1)
        with self.assertRaises(ProcessLookupError):os.kill(child.pid,0)
        self.assertTrue(self.app.store.verify_history()['ok'])

    def test_lost_publication_ack_reconciles_without_repeating_work(self):
        capture=self.captured()
        with self.reading_child():self.worker.publish({'run_id':capture},'reading-ack-start')
        with patch.object(self.worker,'_message'):self.finish()
        self.assertEqual(self.app.run(capture)['units'][0]['result']['reading']['state'],'awaiting_receipt')
        with patch.object(ce.subprocess,'Popen') as spawn:
            self.assertEqual(self.worker.publication_reconcile({'run_id':capture},'reading-ack-reconcile')['state'],'observed')
            spawn.assert_not_called()
        self.assertEqual(self.app.run(capture)['units'][0]['result']['reading']['attempts'],1)

    def test_parent_pause_stops_reading_and_preserves_completed_capture(self):
        capture=self.captured()
        rid=cycle.prepare(self.app,{'purpose':'Pause publication','sources':['fixture'],'stages':[{'step':0,'action':'execute','request':{'run_id':capture,'publish_reading':True}}]},'reading-pause-cycle')['run_id']
        c=Coordinator(self.app,self.worker,SimpleNamespace(child=None))
        with self.reading_child(stall=True):c.continue_run({'run_id':rid},'reading-pause-start')
        child=self.worker.child;c.control({'run_id':rid,'action':'pause'},'reading-pause-stop')
        self.assertIsNotNone(child.poll());self.assertIsNone(self.worker.child)
        u=self.app.run(capture)['units'][0]['result'];self.assertEqual(u['receipt']['latest']['status'],'complete')
        self.assertEqual(u['reading']['reason'],'cycle_paused')
        with self.assertRaises(Refusal):c.continue_run({'run_id':rid},'reading-paused-no-respawn')
