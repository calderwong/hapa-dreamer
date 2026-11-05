import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from dreamer import capture
from dreamer.sources import Sources
from dreamer.store import Refusal


class CaptureTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-capture-');self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'native.sqlite'
        with sqlite3.connect(self.path) as db:
            db.executescript('''
                CREATE TABLE refresh_events(seq INTEGER PRIMARY KEY,cycle,kind,at,payload_json);
                CREATE TABLE bulk_runs(run_id,source_id,status,created_at,updated_at,active_seconds,initial_bytes,pause_requested,pid,error_code);
                CREATE TABLE bulk_files(run_id,ordinal,captured_bytes,done_bytes,status,attempts,error_code);
                CREATE TABLE bulk_events(seq INTEGER PRIMARY KEY,run_id,kind,recorded_at,payload_json);
            ''')
        self.sources=Sources({'turns-ledger':{'kind':'ledger','path':str(self.path)}})

    def populate(self):
        with sqlite3.connect(self.path) as db:
            db.executemany('INSERT INTO refresh_events VALUES(?,?,?,?,?)',[
                (1,'control','resume','2026-01-01','{}'),
                (2,'cycle:1','started','2026-01-02','{}'),
                (3,'cycle:1','source_finished','2026-01-02',json.dumps({'source_id':'codex','status':'error','error_code':'frozen_gap','private_path':'PRIVATE'})),
                (4,'cycle:1','finished','2026-01-02',json.dumps({'status':'complete_with_gaps','added_messages':8}))])
            db.execute('INSERT INTO bulk_runs VALUES(?,?,?,?,?,?,?,?,?,?)',('bulk:1','codex','paused','2026-01-02','2026-01-02',10,10,1,999,None))
            db.executemany('INSERT INTO bulk_files VALUES(?,?,?,?,?,?,?)',[('bulk:1',1,100,100,'complete',0,None),('bulk:1',2,100,40,'quarantined',3,'prefix_diverged')])
            db.executemany('INSERT INTO bulk_events VALUES(?,?,?,?,?)',[(1,'bulk:1','planned','2026-01-02','{"files":2,"private_path":"PRIVATE"}'),(2,'bulk:1','batch','2026-01-02','{"end":100,"messages_added":8}'),(3,'bulk:1','pause_requested','2026-01-02','{}')])

    def test_control_progress_gaps_and_liveness_stay_separate_and_passive(self):
        self.populate();before=self.path.read_bytes();r=capture.status(self.sources)
        self.assertEqual(r['refresh']['control'],'enabled')
        self.assertEqual(r['refresh']['sources'][0]['error_code'],'frozen_gap')
        self.assertEqual(r['bulk']['status'],'paused');self.assertEqual(r['bulk']['pause_requested'],1)
        self.assertEqual(r['bulk']['processed_bytes'],140);self.assertEqual(r['bulk']['pending_bytes'],60)
        self.assertEqual(r['bulk']['consumed_file_attempts'],3);self.assertEqual(r['bulk']['last_committed_batch']['seq'],2)
        self.assertEqual(r['source_instance']['database_path'],str(self.path.resolve()))
        self.assertEqual(r['bulk']['issues_omitted'],0)
        self.assertEqual(r['worker_liveness'],'unprobed');self.assertEqual(r['schedule_state'],'unprobed')
        self.assertEqual(self.path.read_bytes(),before);self.assertNotIn('PRIVATE',json.dumps(r))

    def test_history_freezes_watermark_excludes_growth_and_counts_omissions(self):
        self.populate();first=capture.events(self.sources,'turns-ledger','bulk:1',limit=1)
        self.assertEqual(first['items'][0]['omitted_payload_fields'],1)
        with sqlite3.connect(self.path) as db:db.execute("INSERT INTO bulk_events VALUES(4,'bulk:1','batch','2026-01-03','{}')")
        second=capture.events(self.sources,'turns-ledger','bulk:1',first['next_cursor'],first['watermark'])
        self.assertEqual([x['seq'] for x in second['items']],[2,3]);self.assertIsNone(second['next_cursor'])
        self.assertNotIn('PRIVATE',json.dumps(first))

    def test_publication_failure_is_distinct_from_capture_and_keeps_reason_visible(self):
        self.populate()
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE bulk_runs SET status='complete',pause_requested=0")
            db.execute('INSERT INTO bulk_events VALUES(?,?,?,?,?)',(4,'bulk:1','publication_result','2026-01-03',json.dumps({'ok':False,'status':'publication_deferred','reason':'execution_window_exhausted','source_watermark':10,'private_path':'PRIVATE'})))
        r=capture.status(self.sources)
        self.assertEqual(r['bulk']['status'],'complete')
        pub=r['bulk']['reading_publication'];self.assertEqual(pub['receipt']['reason'],'execution_window_exhausted')
        self.assertEqual(pub['omitted_payload_fields'],1);self.assertNotIn('PRIVATE',json.dumps(r))
        event=capture.events(self.sources,'turns-ledger','bulk:1',after=3)['items'][0]
        self.assertEqual(event['data']['source_watermark'],10);self.assertEqual(event['omitted_payload_fields'],1)

    def test_recovery_progress_keeps_full_restore_and_independent_backup_unproven(self):
        native=Path(self.tmp.name).resolve()/'owner'/'state';native.mkdir(parents=True)
        cfg={'path':str(native/'ledger.sqlite')};folder=native.parent/'dreamer-capture-rollback'
        self.assertEqual(capture.recovery_status(cfg)['status'],'not_recorded')
        folder.mkdir();scope={'schema':'hapa.turns.rollback.v1','source':str(native),'source_device':native.stat().st_dev,
            'files':2,'bytes':512,'inventory_digest':'frozen','source_commit':'fixture','payload_ceiling_bytes':1024,'metadata_ceiling_bytes':1024,'block_bytes':128}
        (folder/'scope.json').write_text(json.dumps(scope))
        with sqlite3.connect(folder/'journal.sqlite') as db:
            db.executescript("CREATE TABLE control(id,phase);INSERT INTO control VALUES(1,'hashing');CREATE TABLE files(size,cloned,verified_bytes,content_root);INSERT INTO files VALUES(256,1,256,'root'),(256,1,128,NULL);CREATE TABLE attempts(id,started,finished,status,units,error_type);INSERT INTO attempts VALUES(1,1,2,'checkpoint',4,NULL);")
        r=capture.recovery_status(cfg);self.assertEqual(r['status'],'hashing');self.assertEqual(r['remaining_verification_bytes'],128)
        self.assertFalse(r['recorded_content_verification_complete']);self.assertFalse(r['independent_backup'])
        self.assertEqual(r['full_restore_proof'],'not_recorded');self.assertEqual(r['worker_liveness'],'unprobed')
        with sqlite3.connect(folder/'journal.sqlite') as db:db.execute("UPDATE control SET phase='verified'")
        self.assertEqual(capture.recovery_status(cfg)['error'],'recovery_scope_mismatch')
        with sqlite3.connect(folder/'journal.sqlite') as db:
            db.execute("UPDATE control SET phase='verified'");db.execute("UPDATE files SET verified_bytes=256,content_root='root'")
        self.assertTrue(capture.recovery_status(cfg)['recorded_content_verification_complete'])
        scope['source']='another-owner';(folder/'scope.json').write_text(json.dumps(scope))
        self.assertEqual(capture.recovery_status(cfg)['error'],'recovery_scope_mismatch')

    def test_missing_telemetry_is_unknown_and_unfinished_receipt_is_not_liveness(self):
        with sqlite3.connect(self.path) as db:
            db.execute('DROP TABLE refresh_events');db.execute('DROP TABLE bulk_events')
        r=capture.status(self.sources);self.assertEqual(r['refresh']['control'],'unknown');self.assertIsNone(r['bulk'])
        self.assertIn('refresh_events',r['unavailable_tables'])
        with self.assertRaises(Refusal):capture.status(self.sources,'unregistered')

    def test_oversize_receipt_fails_visibly_before_returning_payload(self):
        self.populate()
        with sqlite3.connect(self.path) as db:db.execute('UPDATE bulk_events SET payload_json=? WHERE seq=1',(json.dumps({'private':'x'*70000}),))
        with self.assertRaises(Refusal) as caught:capture.events(self.sources,'turns-ledger','bulk:1')
        self.assertEqual(caught.exception.code,'source_limit')
