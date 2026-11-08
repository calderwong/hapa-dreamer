import json
from pathlib import Path
import tempfile
import unittest
import io
from unittest.mock import Mock
from unittest.mock import patch
from dreamer.node_probe import github_repo,comparison,probe
from dreamer.node_status import facets,save,saved,Observer
from dreamer.service import Dreamer
from dreamer import metrics

class NodeStatusTests(unittest.TestCase):
    def test_completed_worker_does_not_signal_vanished_group(self):
        observer=Observer(None);observer.child=Mock();observer.child.poll.return_value=0;observer.output=io.BytesIO(b'{}')
        with patch('dreamer.node_status.os.killpg') as kill:
            self.assertTrue(observer.close());kill.assert_not_called()
        self.assertIsNone(observer.child)

    def test_denied_cleanup_holds_handle_without_repeated_signals_or_launches(self):
        observer=Observer(None);observer.child=Mock();observer.child.poll.return_value=None;observer.output=io.BytesIO()
        with patch('dreamer.node_status.os.killpg',side_effect=PermissionError('denied')) as kill,patch('dreamer.node_status.subprocess.Popen') as start:
            self.assertFalse(observer.close())
            for _ in range(20):observer.poll()
            self.assertFalse(observer.close());self.assertEqual(kill.call_count,1);start.assert_not_called()
            self.assertIsNotNone(observer.child);self.assertIn('no new probe',observer.last_error)
        observer.output.close()

    def test_remote_normalization_rejects_credentials_and_other_hosts(self):
        for s in ['https://github.com/calderwong/app.git','git@github.com:calderwong/app.git','ssh://git@github.com/calderwong/app.git']:
            self.assertEqual(github_repo(s),'calderwong/app')
        for s in ['https://token@github.com/a/b','https://github.com.evil/a/b','file:///tmp/a','--upload-pack=evil']:
            self.assertIsNone(github_repo(s))

    def test_direction(self):
        self.assertEqual(comparison(3,0),('behind','GitHub behind by 3 commits'))
        self.assertEqual(comparison(0,2)[0],'ahead')
        self.assertEqual(comparison(2,3)[0],'diverged')
        self.assertEqual(comparison(0,0)[0],'current')

    def test_live_tip_not_tracking_cache_and_dirty_is_separate(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'.git').mkdir()
            seen=[]
            def run(args):
                seen.append(args)
                if 'rev-parse' in args:return 0,'a'*40
                if 'symbolic-ref' in args:return 0,'main'
                if 'status' in args:return 0,'?? new/'
                if 'config' in args:return 0,'remote.origin.url git@github.com:calderwong/app.git'
                if 'for-each-ref' in args:return 0,'origin\trefs/heads/release'
                if 'api' in args:return 0,json.dumps({'sha':'b'*40})
                if 'rev-list' in args:return 0,'0\t3'
                raise AssertionError(args)
            with patch('dreamer.node_probe.command',run),patch('dreamer.node_probe.Path.exists',return_value=True):v=probe(d)
            self.assertEqual(v['sync'],'behind');self.assertEqual(v['local_only_commits'],3)
            self.assertTrue(v['dirty']);self.assertEqual(v['remote_branch'],'release')
            self.assertTrue(any('repos/calderwong/app/branches/release' in a for a in seen))
            self.assertFalse(any('fetch' in a or 'push' in a for a in seen))

    def test_no_git_does_not_walk_to_parent_and_unverified_is_not_no(self):
        with tempfile.TemporaryDirectory() as d,patch('dreamer.node_probe.command') as run:
            self.assertEqual(probe(d)['github'],'unlinked');run.assert_not_called()
        f=facets({'assessment':{'sections':{'Documentation':{'found':15,'total':15}},'protocol_state':'Source coverage present · verification needed'}},{'github':'unverified'})
        self.assertEqual(f['github']['label'],'Unreachable');self.assertEqual(f['protocol']['label'],'Review needed')

    def test_different_local_branch_uses_labeled_github_default(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'.git').mkdir()
            def run(args):
                if 'rev-parse' in args:return 0,'a'*40
                if 'symbolic-ref' in args:return 0,'gitlab-main'
                if 'status' in args:return 0,''
                if 'config' in args:return 0,'remote.origin.url https://github.com/calderwong/app'
                if 'for-each-ref' in args:return 0,''
                if any('/branches/gitlab-main' in s for s in args):return 1,'{}'
                if any('/branches/main' in s for s in args):return 0,json.dumps({'sha':'a'*40})
                return 0,json.dumps({'name':'calderwong/app','default_branch':'main'})
            with patch('dreamer.node_probe.command',run),patch('dreamer.node_probe.Path.exists',return_value=True):v=probe(d)
            self.assertEqual(v['sync'],'current');self.assertEqual(v['remote_branch'],'main')
            self.assertIn('default branch',v['comparison_basis']);self.assertIn('GitHub main',v['sync_label'])

    def test_failed_check_retains_last_good_across_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            app=Dreamer(d);app.store.initialize()
            save(app,'/fixture',{'github':'yes','sync':'current','checked_at':'2026-11-06'})
            save(app,'/fixture',{'github':'unknown','sync':'unknown','error':'offline'})
            save(Dreamer(d),'/fixture',{'github':'unknown','sync':'unknown','error':'still offline'})
            item=saved(Dreamer(d))['/fixture']['body']
            self.assertEqual(item['last_good']['sync'],'current');self.assertNotIn('last_good',item['last_good'])

    def test_repeated_polling_reuses_one_worker_without_terminal(self):
        with tempfile.TemporaryDirectory() as d:
            app=Dreamer(d);app.store.initialize();metrics.enable(app,True)
            metrics.save(app,'nodes',{'metrics':[],'items':[],'directory':[{'id':'n','name':'Fixture','path':d}]})
            observer=Observer(app)
            with patch('dreamer.node_status.subprocess.Popen') as start,patch('dreamer.node_status.os.killpg'):
                start.return_value.poll.return_value=None
                try:
                    observer.poll()
                    for _ in range(100):observer.poll()
                    self.assertEqual(start.call_count,1)
                    args=start.call_args.args[0]
                    self.assertIn('node_status_probe.py',args[-2]);self.assertEqual(args[1:4],['-E','-s','-B'])
                    self.assertNotIn('Terminal',str(args));self.assertNotIn('/usr/bin/open',args)
                    self.assertTrue(start.call_args.kwargs['start_new_session'])
                    self.assertNotIn('shell',start.call_args.kwargs)
                finally:observer.close()

if __name__=='__main__':unittest.main()
