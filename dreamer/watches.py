"""Finite watches over saved projections. No scheduler, source refresh or dispatch."""
import json
import time
from .store import Refusal, digest, encoded, now
from .review import parse_deadline


def number(p, name, low, high):
    n = p.get(name)
    if type(n) is not int or not low <= n <= high:
        raise Refusal('invalid_watch_limit', f'{name} must be an integer from {low} to {high}.', 400)
    return n


def observe(app, db, m):
    result = []
    for sid in m['source_ids']:
        row = db.execute('SELECT * FROM sources WHERE id=?', (sid,)).fetchone()
        state = 'available'
        if digest(app.sources.config.get(sid)) != m['routes'][sid]: state = 'route_changed'
        elif not row: state = 'unavailable'
        elif row['status'] != 'available': state = row['status']
        else:
            try:
                age = time.time() - parse_deadline(row['observed_at'])
                if age < -60 or age > m['freshness_seconds']: state = 'stale'
            except Refusal: state = 'unknown_freshness'
        item = {'source': sid, 'state': state, 'observed_at': row['observed_at'] if row else None}
        if state == 'available':
            rows = db.execute('''SELECT e.id,e.revision,e.restricted FROM sources s,
                json_each(s.body,'$.record_ids') j JOIN evidence e ON e.id=j.value
                WHERE s.id=? AND instr(lower(e.title||' '||e.excerpt),lower(?))>0
                ORDER BY e.id LIMIT 1001''', (sid, m['query'])).fetchall()
            if len(rows) > 1000: item['state'] = 'selection_too_large'
            else:
                # Commitments only: restricted material is never copied or opened.
                item.update(count=len(rows), restricted_count=sum(bool(r['restricted']) for r in rows),
                            content_digest=digest([list(r) for r in rows]))
        result.append(item)
    signature = digest([{k:v for k,v in r.items() if k != 'observed_at'} for r in result])
    return {'signature': signature, 'sources': result,
            'requires_attention': any(r['state'] != 'available' or r.get('restricted_count',0) for r in result)}


def prepare(app, p, key):
    sources = p.get('sources'); query = p.get('query', '')
    if not isinstance(sources,list) or not 1 <= len(sources) <= 8 or any(not isinstance(s,str) or s not in app.sources.config for s in sources) or len(set(sources)) != len(sources):
        raise Refusal('invalid_watch_sources','Select 1–8 distinct registered source views.',400)
    if not isinstance(query,str) or len(query)>300: raise Refusal('invalid_query','Use a literal query of at most 300 characters.',400)
    purpose = p.get('purpose')
    if not isinstance(purpose,str) or not purpose.strip() or len(purpose)>500: raise Refusal('invalid_purpose','Name the subject and decision this watch serves.',400)
    deadline = parse_deadline(p.get('deadline'))
    m = {'kind':'watch','source_ids':sources,'query':query,'deadline':p['deadline'],
         'max_checks':number(p,'max_checks',1,96),'interval_seconds':number(p,'interval_seconds',60,86400),
         'freshness_seconds':number(p,'freshness_seconds',60,604800),
         'routes':{s:digest(app.sources.config[s]) for s in sources},
         'predicate':'query membership/revision/restriction or source availability changes; check timestamps excluded',
         'destination':'local watch history','trigger':'explicit check or separately authorized existing scheduler',
         'native_dispatch':False,'spend_usd':0,'source_refs':[]}
    def save(db):
        if not 2 <= deadline-time.time() <= 604800: raise Refusal('deadline_window','Watch expiry must be 2 seconds to 7 days ahead.',400)
        rid='watch:'+digest([key,p])[:24]; at=now(); baseline=observe(app,db,m)
        data={'checks':0,'last_check':None,'next_check':0,'baseline':baseline,'last':baseline,'notifications':0}
        db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(rid,'prepared',purpose,encoded(m),at,at,'Disabled until explicitly enabled'))
        db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,'watch','watch','pending',encoded(data),at))
        app.store.event(db,'watch.prepared',{'run_id':rid,'baseline':baseline},key)
        return {'ok':True,'run_id':rid,'state':'prepared','scheduled':False}
    return app.store.mutation(key,p,save)


def load(db, rid):
    row=db.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone()
    if not row: raise Refusal('not_found','Watch not found.',404)
    m=json.loads(row['manifest'])
    if m.get('kind')!='watch': raise Refusal('wrong_run_kind','Choose a watch.',400)
    data=json.loads(db.execute("SELECT result FROM units WHERE run_id=? AND id='watch'",(rid,)).fetchone()[0])
    return row,m,data


def check(app,p,key):
    def step(db):
        row,m,d=load(db,p.get('run_id'));rid=row['id'];at=now()
        if row['status']!='running': raise Refusal('watch_not_active','Watch is '+row['status']+'. No check was consumed.')
        terminal = 'deadline_expired' if time.time()>=parse_deadline(m['deadline']) else 'completed' if d['checks']>=m['max_checks'] else None
        if terminal:
            db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',(terminal,at,'Watch allowance ended',rid))
            app.store.event(db,'watch.ended',{'run_id':rid,'state':terminal},key)
            return {'ok':True,'run_id':rid,'state':terminal,'notify':True,'consumed':False}
        if time.time()<d['next_check']: return {'ok':True,'run_id':rid,'state':'not_due','notify':False,'consumed':False,'next_check':d['next_check']}
        current=observe(app,db,m);changed=current['signature']!=d['last']['signature']
        d.update(checks=d['checks']+1,last_check=at,next_check=time.time()+m['interval_seconds'],last=current)
        complete=d['checks']>=m['max_checks'];notify=changed or complete or (d['checks']==1 and current['requires_attention'])
        if notify:d['notifications']+=1
        state='completed' if complete else 'running'
        db.execute('UPDATE units SET result=?,status=?,updated_at=? WHERE run_id=? AND id=?',(encoded(d),'accepted' if complete else 'pending',at,rid,'watch'))
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',(state,at,'Watch check allowance exhausted' if complete else None,rid))
        receipt={'run_id':rid,'state':state,'check_number':d['checks'],'changed':changed,'notify':notify,
                 'reason':'allowance_completed' if complete else 'source_attention' if current['requires_attention'] and notify else 'meaningful_change' if changed else 'unchanged',
                 'observation':current,'consumed':True,'native_dispatch':False}
        # Quiet checks retain consumption and observation, but no notification event.
        app.store.event(db,'watch.notification' if notify else 'watch.checked',receipt,key)
        return {'ok':True,**receipt}
    return app.store.mutation(key,p,step)


def control(app,p,key):
    action=p.get('action')
    if action not in {'enable','pause','resume','cancel'}: raise Refusal('invalid_action','Choose enable, pause, resume or cancel.',400)
    def change(db):
        row,m,d=load(db,p.get('run_id'));old=row['status']
        if old in {'completed','deadline_expired','cancelled'}: raise Refusal('terminal_watch','Finished watches retain their consumed allowance.')
        expected={'enable':{'prepared'},'pause':{'running'},'resume':{'paused'},'cancel':{'prepared','running','paused'}}
        if old not in expected[action]: raise Refusal('invalid_watch_state','This control does not apply to '+old+'.')
        if action in {'enable','resume'} and time.time()>=parse_deadline(m['deadline']): raise Refusal('deadline_expired','Enabling cannot renew expiry.')
        state={'enable':'running','resume':'running','pause':'paused','cancel':'cancelled'}[action]
        db.execute('UPDATE runs SET status=?,updated_at=?,stop_reason=? WHERE id=?',(state,now(),'Explicit '+action,row['id']))
        app.store.event(db,'watch.'+action,{'run_id':row['id'],'from':old,'to':state},key)
        return {'ok':True,'run_id':row['id'],'state':state,'scheduled':False,'checks_retained':d['checks']}
    return app.store.mutation(key,p,change)


def describe(run):
    d=run['units'][0]['result'];m=run['manifest']
    run['watch']={**d,'remaining':max(0,m['max_checks']-d['checks']),
                  'effective_state':'deadline_expired' if run['status'] not in {'completed','cancelled'} and time.time()>=parse_deadline(m['deadline']) else run['status'],
                  'scope':'Saved source observations only; refresh sources separately. No scheduler installed.'}


def schedules(root=None):
    """Bounded local Codex inventory; prompts/credentials never leave this reader."""
    import os
    from pathlib import Path
    try: import tomllib
    except ImportError: return {'ok':False,'complete':False,'items':[],'reason':'Scheduler inventory requires the registered Python 3.12 runtime.'}
    root=Path(root) if root is not None else Path.home()/'.codex/automations'
    items=[];issues=[];total=0
    try:
        if root.is_symlink(): raise ValueError('Unexpected scheduler directory link')
        if not root.exists(): return {'ok':True,'complete':True,'items':[],'scope':'Local Codex automations only; other scheduler owners remain uninspected.'}
        with os.scandir(root) as entries:
            for index,entry in enumerate(entries):
                if index>=256: issues.append('Inventory exceeds 256 entries');break
                if not entry.is_dir(follow_symlinks=False):continue
                path=Path(entry.path)/'automation.toml'
                try:
                    if path.is_symlink(): raise ValueError('Linked schedule refused')
                    with path.open('rb') as f:raw=f.read(16385)
                    total+=len(raw)
                    if len(raw)>16384 or total>4*1024*1024: raise ValueError('Schedule inventory size limit')
                    data=tomllib.loads(raw.decode())
                    items.append({'id':entry.name[:200],'name':str(data.get('name','Unnamed'))[:200],
                                  'status':str(data.get('status','unknown'))[:40],
                                  'hapa_related':'hapa' in (str(data.get('name',''))+' '+str(data.get('prompt',''))).lower()})
                except (OSError,ValueError):issues.append(entry.name[:200]+': unreadable or unsupported')
    except (OSError,ValueError):issues.append('Local scheduler inventory unavailable')
    return {'ok':not issues,'complete':not issues,'items':items,'issues':issues,
            'scope':'Local Codex automations only; other scheduler owners remain uninspected.',
            'checked_at':now(),'creation':'Use the existing scheduler tool after current authorization and overlap review. This endpoint installs nothing.'}
