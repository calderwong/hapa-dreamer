"""Live read-only cross-board overview. Reuses native event projection, no mirror."""
import json
from collections import Counter, defaultdict
from pathlib import Path
from .sources import read_json
from .board_projection import replay, SUPPORTED
from .store import Refusal, now
from .metrics import day as pacific_day

MAX_BYTES = 64 * 1024 * 1024

def owner(app):
    roots={Path(c['path']).resolve().parents[2] for c in app.sources.config.values() if c.get('kind')=='board'}
    if len(roots)!=1:raise Refusal('board_owner_unresolved','The registered boards must identify one Overwatch owner.',503)
    root=roots.pop()
    if not (root/'config/projects').is_dir():raise Refusal('board_owner_unavailable','Overwatch project registry is unavailable.',503)
    return root

def portfolio(app,query='',project='',state='',after=0,limit=40):
    if len(query)>300 or len(project)>200 or state not in {'','open','done','in_progress','blocked','ready','backlog','review'} or after<0 or not 1<=limit<=100:raise Refusal('query_limit','Invalid portfolio query.',400)
    root=owner(app);registry=sorted((root/'config/projects').glob('*.json'))
    if len(registry)>512:raise Refusal('board_limit','The project registry exceeds 512 boards.',413)
    # Include existing live logs absent from the source registry (e.g. Avatar boards).
    ids={p.stem:p for p in registry}
    logs=sorted((root/'data').glob('*/events.ndjson'))
    if len(logs)>512:raise Refusal('board_limit','The live board inventory exceeds 512 boards.',413)
    for log in logs:ids.setdefault(log.parent.name,None)
    boards=[];tasks=[];daily=defaultdict(Counter);total_bytes=0;issues=[]
    for pid,config_path in sorted(ids.items()):
        cfg={}
        try:
            if config_path:cfg=read_json(config_path,256*1024)[0]
            elif (root/'data/avatar-boards'/(pid+'.json')).is_file():cfg=read_json(root/'data/avatar-boards'/(pid+'.json'),256*1024)[0]
            path=root/'data'/pid/'events.ndjson'
            if not path.is_file():
                boards.append({'id':pid,'name':cfg.get('name',pid),'summary':cfg.get('summary',''),'state':'no_live_log','registered':config_path is not None,'counts':{},'total':None});continue
            if path.is_symlink() or path.resolve().parent!=root/'data'/pid:raise Refusal('board_route','Unexpected board log route.')
            size=path.stat().st_size;total_bytes+=size
            if size>8*1024*1024 or total_bytes>MAX_BYTES:raise Refusal('board_limit','Board read byte allowance reached.')
            history=[];scanned=0
            with path.open('rb') as f:
                for line in f:
                    scanned+=len(line)
                    if len(line)>512*1024 or scanned>size+512*1024:raise Refusal('board_limit','Board log grew beyond the current read allowance.')
                    if not line.strip():continue
                    event=json.loads(line);history.append(event)
            rows=replay(history)
            for task in rows:
                if task['column']=='in-progress':task['column']='in_progress'
            counts=Counter(t['column'] for t in rows)
            for e in history:
                day=pacific_day(e.get('ts'));typ=e.get('type');p=e.get('payload') or {}
                if not day:continue
                if typ=='task_created':daily[day]['created']+=1
                if (typ=='task_moved' and (p.get('to') or p.get('column'))=='done') or (typ=='task_status_changed' and p.get('status') in {'done','completed','complete'}) or (typ=='task_proposal_applied' and p.get('changes',{}).get('column',{}).get('after')=='done'):daily[day]['completed_transitions']+=1
            board={'id':pid,'name':cfg.get('name',pid),'summary':cfg.get('summary',''),'state':'available','counts':dict(counts),'total':len(rows),'last_event':history[-1].get('ts') if history else None,'registered':config_path is not None}
            board['active']=cfg.get('active')
            board['open_priorities']=dict(Counter(t['priority'] for t in rows if t['column']!='done'))
            board['top_open']=[{'id':t['id'],'title':t['title'],'state':t['column'],'priority':t['priority'],'updated_at':t['updated_at']} for t in sorted((t for t in rows if t['column']!='done'),key=lambda t:({'P0':0,'P1':1,'P2':2,'P3':3}.get(t['priority'],4),t['id']))[:8]]
            boards.append(board)
            task_ids={t['id']:t for t in rows}
            for t in rows:
                if project and project!=pid:continue
                if state=='open' and t['column']=='done':continue
                if state and state!='open' and t['column']!=state:continue
                if query.casefold() not in (' '.join([t['title'],t['description'],pid,board['name']])).casefold():continue
                tasks.append({**t,'project_id':pid,'project_name':board['name'],'unmet_dependencies':[x for x in t['dependsOn'] if x not in task_ids or task_ids[x]['column']!='done']})
        except (OSError,ValueError,Refusal) as exc:issues.append({'project':pid,'reason':str(exc)});boards.append({'id':pid,'name':cfg.get('name',pid),'state':'unavailable','registered':config_path is not None,'counts':{},'total':None})
    tasks.sort(key=lambda t:({'P0':0,'P1':1,'P2':2,'P3':3}.get(t['priority'],4),t['column']=='done',t['project_id'],t['id']))
    counts=Counter()
    for b in boards:counts.update(b['counts'])
    return {'boards':boards,'counts':dict(counts),'items':tasks[after:after+limit],'matching':len(tasks),'next_cursor':after+limit if after+limit<len(tasks) else None,'history':[{'day':d,**c} for d,c in sorted(daily.items())],'issues':issues,'read_at':now(),'read_bytes':total_bytes,'scope':'All registered projects and existing live board logs under the registered Overwatch owner. Missing logs are listed; seeds are never substituted. Board status is the recorded work state.','history_meaning':'Pacific daily task creations and transitions to Done, including repeated completions; not unique delivered features or a productivity score.'}
