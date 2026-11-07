"""Resumable filesystem census. Metadata discovery, no project execution or source writes."""
import argparse
import fcntl
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import time
import zlib
from urllib.parse import urlsplit

MARKERS={'package.json','pyproject.toml','Cargo.toml','go.mod','Package.swift','CMakeLists.txt','project.godot','hapa-node.json','hapa.manifest.json','manifest.json','README.md','AGENTS.md'}
PROJECT_MARKERS=MARKERS-{'README.md','AGENTS.md','manifest.json'}
LIMIT=480*1024*1024

def now():return datetime.now(timezone.utc).isoformat()
def small(p,limit=128*1024):
    try:
        if not p.is_file():return ''
        with p.open('r',encoding='utf-8',errors='replace') as f:return f.read(limit)
    except OSError:return ''

def git_metadata(root,bare=False):
    git=root if bare else root/'.git'
    if git.is_file():
        pointer=small(git,4096).strip()
        if not pointer.startswith('gitdir:'):return {'error':'Unrecognized .git pointer'}
        git=(root/pointer[7:].strip()).resolve()
    common=small(git/'commondir',4096).strip();common=(git/common).resolve() if common else git
    head=small(git/'HEAD',4096).strip();revision=head
    if head.startswith('ref: '):
        ref=head[5:];revision=small(git/ref,4096).strip() or small(common/ref,4096).strip()
        if not revision:
            for line in small(common/'packed-refs',2*1024*1024).splitlines():
                if line.endswith(' '+ref):revision=line.split(' ')[0];break
    urls=[];remote_section=False
    for line in small(common/'config').splitlines():
        if line.strip().startswith('['):
            remote_section=bool(re.match(r'\s*\[remote\s+"[^"\n]+"\]\s*$',line))
        if not remote_section:continue
        m=re.match(r'\s*url\s*=\s*(.*)',line)
        if not m:continue
        value=m[1].strip();scp=re.match(r'(?:[^@/]+@)?([^/:]+):([^/].*)',value)
        if '://' in value:
            u=urlsplit(value);remote=(u.hostname or '')+'/'+u.path.strip('/')
        elif scp:remote=scp[1]+'/'+scp[2]
        else:remote=value
        # Never retain credentials, URL queries or fragment values.
        remote=remote.split('?')[0].split('#')[0].removesuffix('.git')
        if '@' not in remote:urls.append(remote)
    return {'remotes':sorted(set(urls)),'revision':revision if re.fullmatch('[a-fA-F0-9]{40,64}',revision or '') else None,'head':head if head.startswith('ref: ') else 'detached or unresolved','git_directory':str(git),'common_directory':str(common)}

def classify(p,names,git_parent):
    git='.git' in names;bare={'HEAD','objects','refs','config'}<=names
    markers=sorted(names&MARKERS);project=bool(names&PROJECT_MARKERS)
    hapa_name='hapa' in p.name.casefold() or p.name=='.Overwatch'
    if not(git or bare or project or (hapa_name and names&{'README.md','AGENTS.md'})):return None
    # Non-Git dependency/package components are counted, not promoted to repositories.
    kind='bare repository' if bare else 'Git checkout / worktree' if git else 'project component' if git_parent else 'standalone source project'
    metadata=git_metadata(p,bare) if git or bare else {}
    if (git or bare) and not (metadata.get('revision') or metadata.get('head','').startswith('ref: ')):
        kind='Git metadata marker (unresolved)'
    manifest={}
    for name in ('hapa-node.json','hapa.manifest.json'):
        if name not in names:continue
        try:manifest=json.loads(small(p/name));break
        except (ValueError,OSError):pass
    package={}
    if 'package.json' in names:
        try:package=json.loads(small(p/'package.json'))
        except ValueError:pass
    if not isinstance(package,dict):package={}
    if not isinstance(manifest,dict):manifest={}
    reasons=[]
    if hapa_name:reasons.append('Hapa in directory name')
    if manifest:reasons.append('Native Hapa manifest')
    if any('hapa' in v.casefold() or re.search(r'calderwong/(overwatch|cymatica)$',v,re.I) for v in metadata.get('remotes',[])):reasons.append('Hapa Git remote')
    if str(package.get('name','')).startswith(('@hapa/','hapa-')):reasons.append('Hapa package name')
    # Read root prose only for repository/standalone boundaries, not every dependency.
    readme=small(p/'README.md',65536) if git or bare or not git_parent or hapa_name else ''
    if re.search(r'\bhapa\b',readme,re.I):reasons.append('Hapa in root README (association, not ownership)')
    components={v.casefold() for v in p.parts}
    if components&{'node_modules','site-packages','vendor','.npm','.pnpm-store','.cargo','.rustup','pods'}:context='Dependency / package store'
    elif components&{'backup','backups','archive','archives','snapshots','.snapshots','non-git-source-snapshots'} or any('backup' in v for v in components):context='Backup / archive path'
    elif components&{'build','dist','target','deriveddata','.build','graphify-out'} or any(v.startswith(('build-','cmake-build-')) for v in components):context='Build / generated path'
    elif str(p).startswith(('/System/','/usr/','/Library/','/Applications/','/private/')):context='System / installed software'
    elif git_parent and not git:context='Nested project component'
    else:context='Source / workspace'
    return {'id':str(p),'path':str(p),'name':str(manifest.get('name') or p.name),'kind':kind,'context':context,'markers':markers,'hapa_association':bool(reasons),'association_reasons':reasons,'manifest_id':manifest.get('id'),'purpose':str(manifest.get('role') or package.get('description') or '')[:1600],'parent_repository':git_parent,**metadata,'observed_at':now()}

class Census:
    def __init__(self,root,roots=None):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.file=self.root/'census.sqlite'
        self.lock=(self.root/'run.lock').open('a')
        try:fcntl.flock(self.lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:self.lock.close();raise
        self.db=sqlite3.connect(self.file,timeout=5);self.db.execute('PRAGMA journal_mode=WAL');self.db.execute('PRAGMA synchronous=FULL');self.db.execute('PRAGMA wal_autocheckpoint=256');self.db.execute('PRAGMA cache_size=-8192');self.db.execute('PRAGMA max_page_count=122880')
        self.db.executescript('''CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY,v TEXT);CREATE TABLE IF NOT EXISTS queue(id INTEGER PRIMARY KEY,path TEXT,parent_repo TEXT);CREATE TABLE IF NOT EXISTS seen(dev INTEGER,ino INTEGER,PRIMARY KEY(dev,ino)) WITHOUT ROWID;CREATE TABLE IF NOT EXISTS findings(dev INTEGER,ino INTEGER,path TEXT UNIQUE,body TEXT,PRIMARY KEY(dev,ino)) WITHOUT ROWID;CREATE TABLE IF NOT EXISTS issues(path TEXT PRIMARY KEY,reason TEXT,kind TEXT);CREATE TABLE IF NOT EXISTS aliases(path TEXT PRIMARY KEY,target TEXT);''')
        if not self.get('started_at'):
            self.set('started_at',now());self.set('directories',0);self.set('files',0);self.set('git_internal_stores',0);self.set('state','running');self.set('roots',roots or ['/','/Volumes','/Users'])
            self.db.executemany('INSERT INTO queue(path,parent_repo) VALUES(?,NULL)',[(p,) for p in (roots or ['/','/Volumes','/Users'])]);self.db.commit()
    def close(self):
        self.db.close();fcntl.flock(self.lock,fcntl.LOCK_UN);self.lock.close()
    def begin_round(self):
        previous=self.report();self.set('previous_completed',previous)
        for table in ('queue','seen','issues'):self.db.execute('DELETE FROM '+table)
        for k,v in [('started_at',now()),('finished_at',None),('state','running'),('directories',0),('files',0),('git_internal_stores',0)]:self.set(k,v)
        self.db.executemany('INSERT INTO queue(path,parent_repo) VALUES(?,NULL)',[(p,) for p in self.get('roots')]);self.db.commit()
    def get(self,k):
        r=self.db.execute('SELECT v FROM meta WHERE k=?',(k,)).fetchone();return json.loads(r[0]) if r else None
    def set(self,k,v):self.db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',(k,json.dumps(v)))
    def issue(self,path,reason,kind='inaccessible'):self.db.execute('INSERT OR REPLACE INTO issues VALUES(?,?,?)',(str(path),str(reason),kind))
    def step(self,seconds=2):
        end=time.monotonic()+seconds;n=0;files=0;internals=0
        excluded_devices=set(self.get('repository_excluded_devices') or [])
        for excluded in self.get('repository_excluded_roots') or []:
            try:excluded_devices.add(Path(excluded).stat().st_dev)
            except OSError:pass
        self.db.execute('BEGIN IMMEDIATE')
        try:
            while time.monotonic()<end:
                row=self.db.execute('SELECT id,path,parent_repo FROM queue ORDER BY id DESC LIMIT 1').fetchone()
                if not row:break
                qid,raw,parent=row;raw=zlib.decompress(raw).decode() if isinstance(raw,bytes) else raw;parent=zlib.decompress(parent).decode() if isinstance(parent,bytes) else parent;p=Path(raw)
                try:
                    st=p.stat()
                    if st.st_dev in excluded_devices:
                        self.db.execute('DELETE FROM queue WHERE id=?',(qid,));continue
                    if not stat.S_ISDIR(st.st_mode):self.db.execute('DELETE FROM queue WHERE id=?',(qid,));continue
                    if self.db.execute('SELECT 1 FROM seen WHERE dev=? AND ino=?',(st.st_dev,st.st_ino)).fetchone():
                        existing=self.db.execute('SELECT path FROM findings WHERE dev=? AND ino=?',(st.st_dev,st.st_ino)).fetchone()
                        if existing and raw!=existing[0]:self.db.execute('INSERT OR IGNORE INTO aliases VALUES(?,?)',(raw,existing[0]))
                        self.db.execute('DELETE FROM queue WHERE id=?',(qid,));continue
                    if raw=='/dev' or raw.startswith('/dev/'):
                        self.issue(p,'Virtual device filesystem; not a source storage volume','virtual filesystem');self.db.execute('DELETE FROM queue WHERE id=?',(qid,));continue
                    # Directory entries only. File payloads/media are not opened.
                    children=[];names=set()
                    with os.scandir(p) as entries:
                        for e in entries:
                            names.add(e.name)
                            try:
                                if e.is_dir(follow_symlinks=True):children.append(e.name)
                                else:files+=1
                            except OSError as exc:self.issue(e.path,exc)
                    potential=bool(names&MARKERS) or '.git' in names or {'HEAD','objects','refs','config'}<=names
                    real=p.resolve() if potential else p;item=classify(real,names,parent) if potential else None
                    if item:
                        self.db.execute('INSERT OR REPLACE INTO findings VALUES(?,?,?,?)',(st.st_dev,st.st_ino,str(real),json.dumps(item)))
                        if raw!=str(real):self.db.execute('INSERT OR IGNORE INTO aliases VALUES(?,?)',(raw,str(real)))
                    next_parent=str(real) if item and item['kind'] in {'Git checkout / worktree','bare repository'} else parent
                    if item and item['kind']=='bare repository':
                        # Its files are Git storage; child workspaces aren't inside object databases.
                        internals+=1;children=[v for v in children if v not in {'objects','refs','logs','hooks','info','branches'}]
                    todo=[]
                    for name in children:
                        if name=='.git':internals+=1;continue
                        todo.append((zlib.compress(str(p/name).encode(),1),zlib.compress(next_parent.encode(),1) if next_parent else None))
                    self.db.executemany('INSERT INTO queue(path,parent_repo) VALUES(?,?)',todo)
                    self.db.execute('INSERT INTO seen VALUES(?,?)',(st.st_dev,st.st_ino));n+=1
                except (OSError,RuntimeError) as exc:self.issue(raw,exc)
                self.db.execute('DELETE FROM queue WHERE id=?',(qid,))
            self.set('directories',(self.get('directories') or 0)+n);self.set('files',(self.get('files') or 0)+files);self.set('git_internal_stores',(self.get('git_internal_stores') or 0)+internals);self.set('updated_at',now())
            if not self.db.execute('SELECT 1 FROM queue LIMIT 1').fetchone():self.set('state','enumerated');self.set('finished_at',now());self.db.execute("DELETE FROM findings WHERE json_extract(body,'$.observed_at')<?",(self.get('started_at'),))
            self.db.commit()
        except BaseException:self.db.rollback();raise
        self.db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        if sum(p.stat().st_size for p in self.root.glob('census.sqlite*'))>LIMIT:raise RuntimeError('Census metadata reached its declared 480 MiB allocation; completed results retained.')
        return self.report()
    def report(self):
        counts={}
        for kind,context,hapa,n in self.db.execute("SELECT json_extract(body,'$.kind'),json_extract(body,'$.context'),json_extract(body,'$.hapa_association'),count(*) FROM findings GROUP BY 1,2,3"):
            counts.setdefault(kind,{}).setdefault(context,{})['hapa_associated' if hapa else 'other']=n
        return {'state':self.get('state'),'started_at':self.get('started_at'),'updated_at':self.get('updated_at'),'finished_at':self.get('finished_at'),'directories':self.get('directories'),'file_entries':self.get('files'),'pending_directories':self.db.execute('SELECT count(*) FROM queue').fetchone()[0],'candidate_count':self.db.execute('SELECT count(*) FROM findings').fetchone()[0],'issues':self.db.execute('SELECT count(*) FROM issues').fetchone()[0],'counts':counts,'git_internal_stores':self.get('git_internal_stores'),'roots':self.get('roots'),'scope_note':self.get('scope_note'),'previous_completed':{k:v for k,v in (self.get('previous_completed') or {}).items() if k not in {'previous_completed'}}}
    def publish(self):
        report=self.report();report['issues_detail']=[{'path':p,'reason':r,'kind':k} for p,r,k in self.db.execute('SELECT * FROM issues ORDER BY path')];report['items']=[json.loads(r[0]) for r in self.db.execute("SELECT body FROM findings WHERE json_extract(body,'$.hapa_association')=1 OR json_extract(body,'$.kind') IN ('Git checkout / worktree','bare repository','Git metadata marker (unresolved)') ORDER BY path")];report['publication_scope']='All Git boundaries and Hapa-associated source/project candidates. Every other package/component remains in the census database and paged reader.';report['alias_count']=self.db.execute('SELECT count(*) FROM aliases').fetchone()[0]
        raw=json.dumps(report,ensure_ascii=False).encode()
        if len(raw)>12*1024*1024:raise RuntimeError('Census publication exceeds 12 MiB; SQLite census remains complete and readable.')
        p=self.root/'current.json.tmp';p.write_bytes(raw);p.replace(self.root/'current.json');return report

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--root',required=True);parser.add_argument('--seconds',type=float,default=45);parser.add_argument('--report',action='store_true');args=parser.parse_args();c=Census(args.root)
    if args.report:print(json.dumps(c.report()));return
    until=time.monotonic()+args.seconds;last_publish=0
    try:
        while time.monotonic()<until and c.get('state')!='enumerated':
            r=c.step(min(2,until-time.monotonic()))
            if time.monotonic()-last_publish>15:
                c.publish();last_publish=time.monotonic();print(json.dumps({k:r[k] for k in ('state','directories','pending_directories','candidate_count','issues')}),flush=True)
        c.publish();print(json.dumps(c.report()))
    finally:c.close()
if __name__=='__main__':main()

# App reader: exact configured owner path, no scanner launch or arbitrary filesystem input.
def read(app,query='',kind='',context='',association='',after=0,limit=50):
    from .metrics import config,dbread
    from .store import Refusal
    if len(query)>300 or after<0 or not 1<=limit<=100:raise Refusal('census_query','Invalid census page.',400)
    root=config(app).get('repository_census_root')
    if not root:raise Refusal('census_unconfigured','Filesystem census is not configured.',404)
    if kind=='coverage issues':
        with dbread(Path(root)/'census.sqlite') as db:
            where=' WHERE path LIKE ? OR reason LIKE ?' if query else '';args=['%'+query+'%']*2 if query else []
            count=db.execute('SELECT count(*) FROM issues'+where,args).fetchone()[0]
            items=[{'path':r[0],'kind':r[2],'context':'Coverage exception','association_reasons':[r[1]],'remotes':[]} for r in db.execute('SELECT path,reason,kind FROM issues'+where+' ORDER BY path LIMIT ? OFFSET ?',[*args,limit,after])]
        return {'items':items,'matching':count,'next_after':after+limit if after+limit<count else None,'kinds':['coverage issues'],'contexts':[],'meta':{},'basis':'Unreadable locations are not empty. Coverage exceptions are retained individually; this is not complete machine visibility.'}
    if kind=='directory aliases':
        with dbread(Path(root)/'census.sqlite') as db:
            where=' WHERE path LIKE ? OR target LIKE ?' if query else '';args=['%'+query+'%']*2 if query else []
            count=db.execute('SELECT count(*) FROM aliases'+where,args).fetchone()[0]
            items=[{'path':r[0],'kind':'directory alias','context':'Same physical source','association_reasons':['Canonical target: '+r[1]],'remotes':[]} for r in db.execute('SELECT path,target FROM aliases'+where+' ORDER BY path LIMIT ? OFFSET ?',[*args,limit,after])]
        return {'items':items,'matching':count,'next_after':after+limit if after+limit<count else None,'kinds':['directory aliases'],'contexts':[],'meta':{},'issues':[],'basis':'Aliases are retained for navigation, not counted as additional physical repositories.'}
    clauses=[];args=[]
    for value,expr in [(kind,"json_extract(body,'$.kind')"),(context,"json_extract(body,'$.context')")]:
        if value:clauses.append(expr+'=?');args.append(value)
    if association in ('hapa','other'):clauses.append("json_extract(body,'$.hapa_association')=?");args.append(int(association=='hapa'))
    if query:clauses.append('lower(body) LIKE ?');args.append('%'+query.lower()+'%')
    where=' WHERE '+' AND '.join(clauses) if clauses else ''
    with dbread(Path(root)/'census.sqlite') as db:
        meta={r[0]:json.loads(r[1]) for r in db.execute('SELECT * FROM meta')}
        count=db.execute('SELECT count(*) FROM findings'+where,args).fetchone()[0]
        items=[json.loads(r[0]) for r in db.execute('SELECT body FROM findings'+where+' ORDER BY path LIMIT ? OFFSET ?',[*args,limit,after])]
        kinds=[r[0] for r in db.execute("SELECT DISTINCT json_extract(body,'$.kind') FROM findings ORDER BY 1")]+['directory aliases','coverage issues']
        contexts=[r[0] for r in db.execute("SELECT DISTINCT json_extract(body,'$.context') FROM findings ORDER BY 1")]
        issue_count=db.execute('SELECT count(*) FROM issues').fetchone()[0]
    return {'items':items,'matching':count,'next_after':after+limit if after+limit<count else None,'kinds':kinds,'contexts':contexts,'meta':meta,'issue_count':issue_count,'basis':'Physical directory identities; symlink aliases deduplicated. Distinct copies and worktrees stay separate. Hapa association is source evidence, not a unique-app or ownership claim. Inaccessible subtrees and unmounted storage are not counted as empty.'}


def observer_step(app):
    """Continue authorized metadata discovery inside the existing observer, no child."""
    from .metrics import config
    cfg=config(app)
    if not cfg.get('repository_census_continuous') or not cfg.get('repository_census_root'):return False
    try:c=Census(cfg['repository_census_root'])
    except BlockingIOError:return False  # Explicit foreground census owns this unit.
    try:
        if c.get('state')=='enumerated':
            if time.time()-datetime.fromisoformat(c.get('finished_at')).timestamp()<21600:return False
            c.begin_round()
        c.step(.25);c.publish();return c.get('state')!='enumerated'
    finally:c.close()
