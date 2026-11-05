"""File-based no-spend Electron boundary proof; one owned group, isolated profile."""
import json,os,signal,subprocess,tempfile,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
config=json.loads((root/'data/card-execution.json').read_text())
child=None;maximum=0;group=[]
with tempfile.TemporaryDirectory(prefix='hapa-execution-probe-') as temp:
    try:
        child=subprocess.Popen([config['electron'],str(root/'scripts/builder_execute.cjs'),'--probe',temp],cwd=root,
            env={'PATH':'/usr/bin:/bin','HOME':str(Path.home()),'UV_THREADPOOL_SIZE':'1','HAPA_DREAMER_ROLE':'card-owner-execution'},stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        end=time.monotonic()+15
        while child.poll() is None and time.monotonic()<end:
            rows=subprocess.run(['/bin/ps','-axo','pid=,ppid=,pgid=,comm='],capture_output=True,text=True,timeout=2,env={'PATH':'/usr/bin:/bin'}).stdout.splitlines()
            group=[r.strip() for r in rows if len(r.split())>3 and r.split()[2]==str(child.pid)]
            maximum=max(maximum,len(group));time.sleep(.02)
        out,err=child.communicate(timeout=1)
        assert child.returncode==0,err.decode()[:500]
        lines=[json.loads(line) for line in out.splitlines()];report=lines[-1];report['entry']=lines[0];assert report['probe'] and report['paidRequests']==0
        size=sum(p.stat().st_size for p in Path(temp).rglob('*') if p.is_file());assert size<24*1024*1024
        report.update(max_observed_group_processes=maximum,isolated_profile_bytes=size)
    finally:
        if child:
            try:os.killpg(child.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=2)
            try:os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            for stream in (child.stdout,child.stderr):stream.close()
    rows=subprocess.run(['/bin/ps','-axo','pid=,ppid=,pgid=,comm='],capture_output=True,text=True,timeout=2,env={'PATH':'/usr/bin:/bin'}).stdout.splitlines()
    remaining=[r for r in rows if len(r.split())>3 and r.split()[2]==str(child.pid)]
    assert not remaining,remaining
report['remaining_group_processes']=0;report['temporary_profile_removed']=not Path(temp).exists();print(json.dumps(report))
