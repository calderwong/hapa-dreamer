"""Read-only Git/GitHub probe. Called in one owned, bounded worker per root."""
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
from urllib.parse import quote
from datetime import datetime, timezone

GIT='/usr/bin/git'
GH='/opt/homebrew/bin/gh'

def environment():
    return {'PATH':'/usr/bin:/bin','HOME':str(Path.home()),'LANG':'en_US.UTF-8',
            'GIT_CONFIG_NOSYSTEM':'1','GIT_CONFIG_GLOBAL':'/dev/null',
            'GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0',
            'GH_PROMPT_DISABLED':'1','GH_PAGER':'cat','HAPA_DREAMER_ROLE':'node-status-probe'}

def command(args):
    # Worker file-size limit bounds each stream, including abnormal command output.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        with subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=out,stderr=err,env=environment(),shell=False) as p:
            try:p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill();p.wait();raise RuntimeError('Read timed out; earlier successful status retained.')
            out.seek(0);raw=out.read(1024*1024+1)
            if len(raw)>1024*1024:raise RuntimeError('Read exceeded the bounded status output.')
            return p.returncode,raw.decode('utf-8',errors='replace').strip()

def github_repo(url):
    m=re.fullmatch(r'(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?',url)
    return m[1] if m else None

def comparison(ahead,behind):
    if ahead and behind:return 'diverged',f'{ahead} local-only · {behind} GitHub-only commits'
    if ahead:return 'behind',f'GitHub behind by {ahead} commits'
    if behind:return 'ahead',f'GitHub ahead by {behind} commits'
    return 'current','Same committed revision'

def probe(path):
    root=Path(path);value={'path':path,'checked_at':datetime.now(timezone.utc).isoformat(),
                         'github':'unknown','sync':'unknown','sync_label':'Not compared','remotes':[]}
    def git(*args):
        return command([GIT,'--no-optional-locks','-c','core.fsmonitor=false','-c','core.untrackedCache=false','-c','core.hooksPath=/dev/null','-c','maintenance.auto=false','-c','gc.auto=0','-C',path,*args])
    if not root.is_dir():return dict(value,error='Location unavailable; no repository check performed.')
    # Do not accidentally inspect a containing repository for a non-repository node.
    if not (root/'.git').exists():return dict(value,github='unlinked',sync='not_applicable',sync_label='No Git checkout at this root',git=False)
    value['git']=True
    code,head=git('rev-parse','--verify','HEAD')
    value['revision']=head if code==0 and re.fullmatch(r'[0-9a-f]{40,64}',head) else None
    code,branch=git('symbolic-ref','--quiet','--short','HEAD');value['branch']=branch if code==0 else None
    code,dirty=git('status','--porcelain=v1','--untracked-files=normal','--ignore-submodules=all')
    value['dirty']=bool(dirty) if code==0 else None
    value['changed_entries']=len(dirty.splitlines()) if code==0 else None
    code,config=git('config','--local','--get-regexp',r'^remote\..*\.url$')
    if code not in (0,1):return dict(value,error='Git remote configuration could not be read.')
    remotes=[]
    for line in config.splitlines():
        key,_,url=line.partition(' ');repo=github_repo(url)
        if repo:remotes.append({'name':key[len('remote.'):-len('.url')],'repo':repo,'url':'https://github.com/'+repo})
    value['remotes']=remotes
    if not remotes:return dict(value,github='unlinked',sync='not_applicable',sync_label='No GitHub remote configured')
    code,tracking=git('for-each-ref','--format=%(upstream:remotename)%09%(upstream:remoteref)','refs/heads/'+branch) if value['branch'] else (1,'')
    remote_name,_,remote_ref=tracking.partition('\t')
    chosen=next((r for r in remotes if r['name']==remote_name),None) or next((r for r in remotes if r['name']=='origin'),None)
    if not chosen and len(remotes)==1:chosen=remotes[0]
    if not chosen:return dict(value,github='configured',error='Several GitHub remotes; no tracked remote or origin selects one.')
    value['selected_remote']=chosen
    target=remote_ref.removeprefix('refs/heads/') if chosen['name']==remote_name and remote_ref.startswith('refs/heads/') else value['branch']
    value['remote_branch']=target
    if not Path(GH).exists():return dict(value,github='configured',error='GitHub reader unavailable on this machine.')
    def github(route,query):
        return command([GH,'api','--hostname','github.com','repos/'+chosen['repo']+route,'--jq',query])
    code,raw=github('/branches/'+quote(target,safe='') if target else '', '{sha:.commit.sha}' if target else '{name:.full_name,default_branch:.default_branch}')
    if code:
        code,raw=github('','{name:.full_name,default_branch:.default_branch}')
        if code:return dict(value,github='unverified',error='GitHub could not be read with the current account/network. Private, removed and inaccessible repositories are not distinguishable.')
        default=json.loads(raw).get('default_branch')
        value['github']='yes'
        if not default or default==target:return dict(value,sync_label='GitHub repository found; branch could not be read',error='Branch unavailable; its existence or sync state is not established.')
        value['comparison_basis']='Requested branch '+str(target)+' could not be read on GitHub. Comparing its default branch '+default+' instead.'
        target=default;value['remote_branch']=target
        code,raw=github('/branches/'+quote(target,safe=''),'{sha:.commit.sha}')
        if code:return dict(value,sync_label='GitHub repository found; default branch could not be read',error='GitHub branch read failed; no sync conclusion.')
    value['github']='yes'
    if not target:return dict(value,sync_label='Detached HEAD; choose a branch to compare')
    tip=json.loads(raw).get('sha');value['remote_revision']=tip
    if not re.fullmatch(r'[0-9a-f]{40,64}',tip or ''):return dict(value,error='GitHub returned no usable branch revision.')
    if not value['revision']:return dict(value,sync_label='No local commit to compare')
    if tip==value['revision']:ahead=behind=0
    else:
        code,counts=git('rev-list','--left-right','--count',tip+'...'+value['revision'])
        if code==0:
            behind,ahead=map(int,counts.split())
        else:
            # GitHub may know both commits even when its new tip is absent locally.
            code,raw=github('/compare/'+tip+'...'+value['revision'],'{ahead:.ahead_by,behind:.behind_by}')
            if code:return dict(value,sync_label='GitHub changed; commit relationship not yet available locally',error='No fetch was performed. Neither local history nor GitHub could compare both commits.')
            counts=json.loads(raw);ahead=counts['ahead'];behind=counts['behind']
    state,label=comparison(ahead,behind)
    if value.get('comparison_basis'):label+=' (GitHub '+target+')'
    return dict(value,sync=state,sync_label=label,local_only_commits=ahead,github_only_commits=behind)
