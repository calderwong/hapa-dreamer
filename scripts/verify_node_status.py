"""Bounded file-based process proof: one fixture repo, one observer worker."""
import json
import os
from pathlib import Path
import sys
import tempfile
import time
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dreamer.node_probe import command,probe
from dreamer.node_status import Observer,saved
from dreamer.service import Dreamer
from dreamer import metrics

def main():
    with tempfile.TemporaryDirectory(prefix='dreamer-node-proof-') as temp:
        root=Path(temp);repo=root/'repo';repo.mkdir()
        def git(*args):
            code,out=command(['/usr/bin/git','-C',str(repo),*args]);assert code==0,(args,out);return out
        git('init','-b','main');git('config','user.name','Fixture');git('config','user.email','fixture@example.invalid')
        (repo/'README.md').write_text('Original\n');git('add','README.md');git('commit','-m','original');remote=git('rev-parse','HEAD')
        (repo/'README.md').write_text('Updated\n');git('add','README.md');git('commit','-m','local-only');git('remote','add','origin','https://github.com/fixture/node-status-proof.git')
        (repo/'untracked.txt').write_text('Not published\n')
        def with_remote(args):
            if args[0].endswith('/gh'):return 0,json.dumps({'sha':remote})
            return command(args)
        with patch('dreamer.node_probe.command',with_remote):v=probe(str(repo))
        assert v['sync']=='behind' and v['local_only_commits']==1 and v['dirty'],v
        git('remote','remove','origin')
        app=Dreamer(root/'data');app.store.initialize();metrics.enable(app,True)
        metrics.save(app,'nodes',{'metrics':[],'items':[],'directory':[{'id':'fixture','name':'Fixture','path':str(repo)}]})
        observer=Observer(app);pid=None
        try:
            observer.poll();pid=observer.child.pid;until=time.monotonic()+15
            while observer.child and time.monotonic()<until:
                time.sleep(.1);observer.poll()
            assert observer.child is None,'Worker did not finish'
            assert saved(Dreamer(root/'data'))[str(repo)]['body']['github']=='unlinked'
            # Reopening reuses committed status, no repeat probe before due time.
            other=Observer(Dreamer(root/'data'));other.poll();assert other.child is None;other.close()
        finally:observer.close()
        try:os.killpg(pid,0)
        except ProcessLookupError:pass
        else:raise AssertionError('Owned process group survived cleanup')
    assert not root.exists()
    print(json.dumps({'ok':True,'real_git_ahead_and_dirty':True,'worker_committed':True,'resume_reused':True,'unowned_descendants':0,'fixture_removed':True}))

if __name__=='__main__':main()
