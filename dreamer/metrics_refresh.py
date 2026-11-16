"""Small durable timing receipts for the existing measurement service."""
import json
import os
import time
import zlib
from .store import now, encoded

PREFIX='metrics.refresh:'


def read(db, name):
    r=db.execute('SELECT value FROM meta WHERE key=?',(PREFIX+name,)).fetchone()
    value=json.loads(r[0]) if r else {'phases':{},'history':[]}
    if value.get('state')=='running' and value.get('pid')!=os.getpid():
        value={**value,'state':'interrupted','error':'The service ended before this measurement recorded a finish.'}
    return value


def start(app,name):
    with app.store.connect(write=True) as db:
        value=read(db,name)
        r=db.execute('SELECT data FROM metric_current WHERE name=?',(name,)).fetchone()
        old=json.loads(zlib.decompress(r[0])) if r and r[0] else {}
        phase=old.get('next_phase','inventory') if name=='lifecycle' else ('dreams' if old.get('dream_pending') else 'sources') if name=='coverage' else 'measurement'
        value.update(state='running',phase=phase,started_at=now(),finished_at=None,duration_seconds=None,error=None,pid=os.getpid())
        app.store.admit_storage(db)
        db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',(PREFIX+name,encoded(value)))
    return value,time.monotonic()


def finish(app,name,receipt,started,error=None):
    receipt.update(state='failed' if error else 'succeeded',finished_at=now(),duration_seconds=round(time.monotonic()-started,4),error=str(error)[:500] if error else None)
    phase=receipt['phase'];old=receipt['phases'].get(phase,{})
    unit={k:receipt[k] for k in ('phase','state','started_at','finished_at','duration_seconds','error')}
    unit.update(attempts=old.get('attempts',0)+1,last_success_at=old.get('last_success_at') if error else unit['finished_at'])
    receipt['phases'][phase]=unit
    receipt['history']=(receipt.get('history',[])+[unit])[-20:]
    with app.store.connect(write=True) as db:
        app.store.admit_storage(db)
        db.execute('INSERT OR REPLACE INTO meta VALUES(?,?)',(PREFIX+name,encoded(receipt)))
