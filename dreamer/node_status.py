"""Shared node badges and resumable read-only status observer; source never mutated."""
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import zlib
from . import metrics
from .store import now, Refusal

SCHEMA='CREATE TABLE IF NOT EXISTS node_status(path TEXT PRIMARY KEY,checked_at TEXT,next_at REAL,body TEXT)'
INTERVAL=1800
MAX_BYTES=4*1024*1024

def inventory(app):
    with app.store.connect() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='metric_current'").fetchone():return []
        row=db.execute("SELECT data FROM metric_current WHERE name='nodes'").fetchone()
    return json.loads(zlib.decompress(row[0])).get('directory',[]) if row and row[0] else []

def saved(app):
    with app.store.connect() as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='node_status'").fetchone():return {}
        return {r['path']:dict(r,body=json.loads(r['body'])) for r in db.execute('SELECT * FROM node_status')}

def facets(n,probe):
    a=n.get('assessment') or {};sections=a.get('sections',{});docs=sections.get('Documentation',{})
    doclabel='Unknown'
    if docs:doclabel=f"{docs['found']}/{docs['total']} checks"
    elif n.get('readme') is True:doclabel='README present'
    elif n.get('readme') is False:doclabel='README missing'
    protocol='Unassessed'
    if a:protocol='Review needed' if a.get('protocol_state','').startswith('Source coverage present') else 'Evidence gaps'
    return {'github':{'label':{'yes':'On GitHub','unlinked':'Not linked','configured':'Unverified','unverified':'Unreachable'}.get(probe.get('github'),'Not checked'), 'state':probe.get('github','unknown')},
            'sync':{'label':probe.get('sync_label','Waiting for check'),'state':probe.get('sync','unknown')},
            'docs':{'label':doclabel,'state':'present' if docs and docs.get('found')==docs.get('total') else 'partial' if docs else 'unknown'},
            'protocol':{'label':protocol,'state':'unverified' if a else 'unknown'}}

def read(app,path=None):
    rows=inventory(app);cache=saved(app);items=[]
    for n in rows:
        if path and n.get('path')!=path:continue
        r=cache.get(n.get('path'),{});p=r.get('body',{})
        items.append({'id':n['id'],'path':n.get('path'),'name':n['name'], 'board_ids':n.get('board_ids',[]),
                      'aliases':list(dict.fromkeys([n['name'],Path(n['path']).name if n.get('path') else n['name']]+[d['name'] for d in n.get('declarations',[]) if d.get('name')])),
                      'facets':facets(n,p),'probe':p,'checked_at':r.get('checked_at'),
                      'stale':bool(r and r['next_at']<time.time()),'assessment':n.get('assessment'),
                      'documents':n.get('documents'),'documentation_words':n.get('words'),'readme':n.get('readme'),
                      'last_good':p.get('last_good')})
    if path and not items:raise Refusal('node_missing','This exact location is not in the current node inventory.',404)
    return {'items':items,'total':len(rows),'checked':sum(bool(x.get('checked_at')) for x in items),
            'enabled':metrics.enabled(app) and not metrics.config(app).get('node_status_paused',False),'paused_reason':metrics.config(app).get('node_status_pause_reason'),'read_at':now(),'refresh_seconds':15,'check_interval_seconds':INTERVAL,
            'basis':'GitHub is read directly with the existing account. Current/tracked branch only. Dirty working files are separate from commits. Documentation and protocol are source assessments, not a certified compliance pass.'}

def save(app,path,value):
    old=saved(app).get(path,{}).get('body',{})
    if value.get('error'):
        prior=old.get('last_good') or (old if not old.get('error') else None)
        if prior:value['last_good']={k:v for k,v in prior.items() if k!='last_good'}
    raw=json.dumps(value)
    with app.store.connect(write=True) as db:
        app.store.admit_storage(db);db.execute(SCHEMA)
        used=db.execute('SELECT coalesce(sum(length(body)),0) FROM node_status WHERE path<>?',(path,)).fetchone()[0]
        if used+len(raw.encode())>MAX_BYTES:raise Refusal('node_status_limit','Node status storage is full; previous results retained.')
        db.execute('INSERT OR REPLACE INTO node_status VALUES(?,?,?,?)',(path,now(),time.time()+INTERVAL,raw));db.commit()

def request(app,path):
    if metrics.config(app).get('node_status_paused',False):raise Refusal('node_checks_paused','Repository checker paused after desktop interruptions; diagnose before resuming.')
    if not metrics.enabled(app):raise Refusal('metrics_paused','Resume measurements before requesting a node check.')
    if not path or not any(n.get('path')==path for n in inventory(app)):raise Refusal('node_missing','Choose an exact inventoried node location.',404)
    with app.store.connect(write=True) as db:
        app.store.admit_storage(db);db.execute(SCHEMA)
        db.execute("INSERT INTO node_status VALUES(?,NULL,-1,'{}') ON CONFLICT(path) DO UPDATE SET next_at=-1",(path,))
    return {'queued':True,'path':path}

class Observer:
    def __init__(self,app):
        self.app=app;self.child=None;self.output=None;self.next_poll=0;self.last_error=None;self.path=None;self.cleanup_error=None
    def poll(self):
        if self.cleanup_error:return
        if self.child:
            if self.child.poll() is None and time.monotonic()<self.deadline:return
            timeout=self.child.poll() is None
            path=self.path
            try:
                if timeout:value={'path':path,'github':'unknown','sync':'unknown','error':'Repository status check timed out; other nodes continue.'}
                else:
                    self.output.seek(0);raw=self.output.read(65537)
                    if len(raw)>65536:raise ValueError('Node status response exceeded its allowance.')
                    value=json.loads(raw)
                if not self.close():return
                save(self.app,path,value);self.last_error=None
            except Exception as exc:
                if not self.close():return
                self.last_error=str(exc)[:500];self.next_poll=time.monotonic()+300
            return
        if time.monotonic()<self.next_poll:return
        self.next_poll=time.monotonic()+2
        if not metrics.enabled(self.app):return
        if metrics.config(self.app).get('node_status_paused',False):return
        nodes=inventory(self.app);cache=saved(self.app)
        due=[n for n in nodes if n.get('path') and cache.get(n['path'],{}).get('next_at',0)<=time.time()]
        due.sort(key=lambda n:(cache.get(n['path'],{}).get('next_at')!=-1,n['path'] in cache,not any(d.get('source')=='Current Node Map' for d in n.get('declarations',[])),cache.get(n['path'],{}).get('next_at',0),n['name']))
        if not due:self.next_poll=time.monotonic()+15;return
        self.path=due[0]['path'];self.output=tempfile.TemporaryFile()
        try:
            self.child=subprocess.Popen([sys.executable,'-E','-s','-B',str(Path(__file__).resolve().parents[1]/'scripts/node_status_probe.py'),self.path],stdin=subprocess.DEVNULL,stdout=self.output,stderr=subprocess.DEVNULL,start_new_session=True,env={'PATH':'/usr/bin:/bin','HOME':str(Path.home()),'HAPA_DREAMER_ROLE':'node-status-worker'})
            self.deadline=time.monotonic()+45
        except Exception:
            self.close();raise
    def close(self):
        if self.cleanup_error:return False
        child=self.child
        # The exact probe joins each synchronous Git/GitHub child before normal
        # exit. A successful, reaped worker needs no signal to its vanished group.
        # Abnormal exit/timeout still owns group cleanup; a denied cleanup holds
        # the handle and stops the poller instead of retrying or spawning again.
        if child and child.poll()!=0:
            try:
                try:os.killpg(child.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:child.wait(timeout=1)
                except subprocess.TimeoutExpired:pass
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.wait(timeout=2)
            except (OSError,subprocess.TimeoutExpired) as exc:
                self.cleanup_error='Node status cleanup needs attention; no new probe will launch: '+str(exc)[:400]
                self.last_error=self.cleanup_error
                return False
        if self.output:self.output.close()
        self.child=self.output=None
        return True
