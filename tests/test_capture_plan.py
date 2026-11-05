import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from dreamer import capture_plan as cp
from dreamer.service import Dreamer
from dreamer.store import Refusal


class CapturePlanTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-capture-plan-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name).resolve();self.native=self.root/'owner';(self.native/'turn_ledger').mkdir(parents=True)
        (self.native/'turn_ledger/__init__.py').write_text('# fixture owner\n')
        self.database=self.native/'ledger.sqlite'
        with sqlite3.connect(self.database) as db:db.execute('CREATE TABLE existing(value)')
        self.app=Dreamer(self.root/'data');self.app.store.initialize()
        sources={'turns-ledger':{'kind':'ledger','path':str(self.database),'owner':'hapa-turns-ledger'}}
        (self.app.store.root/'sources.json').write_text(json.dumps(sources));self.app=Dreamer(self.app.store.root)
        st=self.database.stat()
        self.cfg={'source':'turns-ledger','root':str(self.native),'database':str(self.database),'database_identity':[st.st_dev,st.st_ino],
                  'native_source':'source:codex-local-default','code_digest':cp.code_digest(self.native)}
        (self.app.store.root/'capture-owner.json').write_text(json.dumps(self.cfg))
        self.result={'ok':True,'mode':'dry_run','source_id':'source:codex-local-default','files':3,'captured_bytes':240,'previous_cursor_bytes':90,'inventory_digest':'a'*64}

    def test_preview_is_durable_and_replay_never_rescans_or_writes_native(self):
        before=self.database.read_bytes()
        with patch.object(cp,'invoke',return_value=self.result) as invoke:
            r=cp.preview(self.app,{'source':'turns-ledger'},'capture-test-preview')
            self.assertTrue(r['ok']);self.assertEqual(r['manifest']['inventory']['pending_bytes'],150)
            self.assertEqual(r['manifest']['native_dispatch'],'none');self.assertEqual(len(r['manifest']['execution_holds']),3)
            self.result['captured_bytes']=999
            again=cp.preview(Dreamer(self.app.store.root),{'source':'turns-ledger'},'capture-test-preview')
            self.assertEqual(r,again);self.assertEqual(invoke.call_count,1)
        self.assertEqual(self.database.read_bytes(),before)
        saved=self.app.run(r['run_id']);self.assertEqual(saved['status'],'preview_observed')
        self.assertEqual(len(saved['history']),1);self.assertEqual(cp.latest(self.app)['latest']['id'],r['run_id'])
        self.assertTrue(self.app.store.verify_history()['ok'])
        with self.assertRaises(Refusal):cp.preview(self.app,{},'capture-test-preview')

    def test_changed_owner_and_database_are_retained_failures_without_dispatch(self):
        (self.native/'turn_ledger/__init__.py').write_text('# changed\n')
        with patch.object(cp,'invoke') as invoke:
            r=cp.preview(self.app,{},'changed-code-preview');invoke.assert_not_called()
        self.assertFalse(r['ok']);self.assertEqual(r['manifest']['error']['code'],'capture_owner_changed')
        self.assertIsNone(r['manifest']['inventory']);self.assertEqual(cp.latest(self.app)['latest']['status'],'preview_failed')

    def test_owner_changes_during_preview_discard_inventory(self):
        def change(_):
            (self.native/'turn_ledger/new.py').write_text('# new code\n')
            return self.result
        with patch.object(cp,'invoke',side_effect=change):r=cp.preview(self.app,{},'during-change-preview')
        self.assertFalse(r['ok']);self.assertIsNone(r['manifest']['inventory'])

    def test_wrong_mode_counts_and_identity_refuse_and_paths_are_never_persisted(self):
        for change in ({'mode':'apply'},{'source_id':'other'},{'files':True},{'previous_cursor_bytes':241},{'inventory_digest':'bad'}):
            with self.subTest(change=change),self.assertRaises(Refusal):cp.receipt({**self.result,**change},self.cfg)
        self.result['private_path']='private/path'
        with patch.object(cp,'invoke',return_value=self.result):r=cp.preview(self.app,{},'no-private-payload')
        self.assertNotIn('private/path',json.dumps(r))
        with self.assertRaises(Refusal):cp.preview(self.app,{'command':'run'},'no-command-dispatch')

    def test_native_command_cannot_apply_resume_or_reset_attempts(self):
        command=cp.command(self.cfg)
        self.assertIn('--dry-run',command);self.assertIn('--preserve-pause',command)
        self.assertNotIn('--apply',command);self.assertNotIn('--retry-gaps',command)
        self.assertEqual(command[:5],[sys.executable,'-E','-s','-B','-m'])
        with patch.dict(os.environ,{'HAPA_DREAMER_ROLE':'capture-preview'}),self.assertRaises(Refusal):cp.invoke(self.cfg)

    def test_real_child_cleanup_success_native_pause_timeout_and_output_cap(self):
        fixture=Path(__file__).with_name('capture_preview_fixture.py').resolve()
        original=subprocess.Popen;children=[]
        def tracked(*a,**kw):
            self.assertEqual(kw['env']['HAPA_DREAMER_ROLE'],'capture-preview')
            self.assertNotIn('shell',kw);child=original(*a,**kw);children.append(child);return child
        for mode,code in [('ok',None),('paused','source_capture_operator_paused'),('private-error','native_preview_failed'),('stall','capture_preview_timeout'),('overflow','capture_receipt_limit')]:
            with self.subTest(mode=mode),patch.object(cp,'command',return_value=[sys.executable,'-E','-s','-B',str(fixture),mode]),patch.object(cp.subprocess,'Popen',side_effect=tracked):
                if code:
                    with self.assertRaises(Refusal) as error:cp.invoke(self.cfg,timeout=.5)
                    self.assertEqual(error.exception.code,code)
                else:self.assertEqual(cp.invoke(self.cfg,timeout=2)['files'],3)
            self.assertIsNotNone(children[-1].poll())
            for stream in (children[-1].stdout,children[-1].stderr):self.assertTrue(stream.closed)
            with self.assertRaises(ProcessLookupError):os.kill(children[-1].pid,0)

if __name__=='__main__':unittest.main()
