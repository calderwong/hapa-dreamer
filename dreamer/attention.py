"""Task-bound attention; passive owner reads and cycle-owned immutable snapshots."""
import json
import hashlib
import zlib
from collections import Counter
from .store import Refusal, digest, encoded, now
from .board_projection import replay
from .ecosystem import owner
from .attention_notes import BRIEFS, TASK_EXPLANATIONS, REVIEWED

D='hapa-app-hapa-dreamer'
SPECS=[
 ('coverage','memory','Finish whole-source chat and media coverage',[(D,'DRM-57'),('hapa-app-hapa-turns-ledger','htl-s12'),('hapa-raw-library-intelligence','m4'),('hapa-raw-library-intelligence','rawlib-v05-20261027')],'Successful selected batches are retained. Full-source backfill, freshness and downstream cultivation remain separate work.'),
 ('release','memory','Finish the integrated Dreamer cycle and release',[(D,'DRM-29'),(D,'DRM-50'),(D,'DRM-30')],'A completed local action or selected cycle is not completion of the application.'),
 ('subscriber','apps','Resolve the Subscriber App implementation roadmap',[('hapa-app-hapa-subscriber-app','hapa-app-hapa-subscriber-app-source-roadmap-extract'),('hapa-app-hapa-subscriber-app','surface-build-hapa-subscriber-app-api-cli-v1')],'Use its owner backlog; do not infer a finished app from the static concept.'),
 ('phone','apps','Complete outstanding physical-phone fleet qualification',[('hapa-black-horizon-mvp','phase14-phone-physical-evidence-session-pack'),('hapa-black-horizon-mvp','phase8-physical-phone-camera-evidence-session')],'Earlier phone proofs remain valid for their recorded scope; these are the distinct outstanding sessions.'),
 ('music','media','Music Viz native audio, stems, overlays, photos, webcam, export and crossfade',[('hapa-app-hapa-music-viz',t) for t in ['mv-native-all-audio-engine','mv-native-all-stems-engine','mv-native-all-native-overlays','mv-native-all-photos-native','mv-native-all-webcam-native','mv-native-all-live-export','mv-unified-track-swap-crossfade']],'The earlier blanket “pending native runtime gaps” sentence is superseded by these task states. Board completion is not a new runtime probe.'),
 ('media-proof','media','Reconcile media runtime evidence and the unlinked video-node roadmap',[('hapa-app-hapa-music-viz','hapa-app-hapa-music-viz-runtime-test-audit'),(D,'DRM-59')],'Verify the remaining source/board discrepancy before reopening delivered implementation. Resolve Video Generation’s inventory-to-board link and retained owner evidence.'),
 ('cards','cards','Finish Dreamer native Card custody and acknowledgement',[(D,'DRM-08')],'A local design, native custody, subscriber acknowledgement and canon remain separate outcomes; this task owns Dreamer’s outstanding delivery.'),
 ('mapping','ops','Connect reviewed repositories to their owning work boards',[(D,'DRM-58')],'Origin findings and board mappings are separate: completed origin reviews do not close missing board links.'),
 ('trust','trust','Verify identity and telemetry runtime surfaces',[('hapa-app-hapa-agent-registry-node','hapa-app-hapa-agent-registry-node-runtime-test-audit'),('hapa-app-hapa-telemetry-node','hapa-app-hapa-telemetry-node-runtime-test-audit'),(D,'DRM-59')],'These owner tasks concern evidence and runtime qualification. Identity registration or source checklists alone do not certify security.'),
 ('roles','unplaced','Connect reviewed workspaces to their project families',[(D,'DRM-58')],'Retain source-reviewed roles and origins while resolving remaining project-family and board relationships.'),
]
POLICY=dict(id='restoration',area='support',title='Preserve archives; restoration remains deferred',state='scope_boundary',tasks=[],summary='Archives and generated copies remain discoverable. Restoration is explicitly deferred; this is a scope boundary, not a task to automatically execute.',note='No new restoration work is dispatched.')


def read_boards(app, board_ids):
    try:root=owner(app)
    except Refusal as e:return {b:{'error':str(e),'tasks':{}} for b in board_ids}
    result={};used=0
    for board in sorted(board_ids):
        path=root/'data'/board/'events.ndjson'
        try:
            if path.is_symlink() or path.resolve().parent != root/'data'/board:raise ValueError('Unexpected board route')
            size=path.stat().st_size;used+=size
            if size>8*1024*1024 or used>64*1024*1024:raise ValueError('Board reader byte allowance exceeded')
            with path.open('rb') as f:raw=f.read(size+1)
            if len(raw)!=size:raise ValueError('Board changed during read; retry next refresh')
            rows=replay([json.loads(line) for line in raw.splitlines() if line.strip()])
            result[board]={'watermark':hashlib.sha256(raw).hexdigest(),'tasks':{r['id']:r for r in rows}}
        except (OSError,ValueError,Refusal) as e:result[board]={'error':str(e),'tasks':{}}
    return result


def reconcile(boards):
    items=[]
    for key,area,title,refs,note in SPECS:
        tasks=[]
        for board,tid in refs:
            b=boards.get(board,{}) ; t=b.get('tasks',{}).get(tid)
            tasks.append(dict(board=board,id=tid,title=t['title'] if t else tid,
                              state=t['column'].replace('-','_') if t else 'unavailable' if b.get('error') else 'missing_task',
                              description=t.get('description','') if t else '',priority=t.get('priority') if t else None,
                              explanation=dict(zip(['title','work','outcome'],TASK_EXPLANATIONS[tid])) if tid in TASK_EXPLANATIONS else None,
                              blockers=[x for x in t.get('blockers',[]) if not x.get('cleared')] if t else [],
                              latest_update=t.get('latest_comment') if t else None,
                              owner=t.get('owner') if t else None,updated_at=t.get('updated_at') if t else None,
                              acceptance=t.get('acceptance',[]) if t else [],links=t.get('links',[]) if t else [],
                              status_evidence=t.get('latest_status_event') if t else None,error=b.get('error')))
        counts=Counter(t['state'] for t in tasks)
        state='needs_mapping' if counts['missing_task'] or counts['unavailable'] else 'recorded_done' if counts['done']==len(tasks) else 'blocked' if counts['blocked'] else 'open'
        summary=title+': '+', '.join(str(v)+' '+k.replace('_',' ') for k,v in sorted(counts.items()))+'.'
        items.append(dict(id=key,area=area,title=title,state=state,tasks=tasks,summary=summary,note=note,explanation={**BRIEFS[key],'reviewed_on':REVIEWED} if key in BRIEFS else None))
    items.append({**POLICY,'explanation':{**BRIEFS['restoration'],'reviewed_on':REVIEWED}})
    watermarks={b:{k:v for k,v in d.items() if k!='tasks'} for b,d in boards.items()}
    return dict(items=items,watermarks=watermarks,fingerprint=digest([items,watermarks]),checked_at=now(),
                process='Every new Dreamer cycle reconciles attention at Truth stage 8, saves changes and remaining work, then carries the receipt into context. The live view also re-reads owner task states. No board mutations or native jobs are dispatched by reconciliation.')


def current(app):
    value=reconcile(read_boards(app,{b for s in SPECS for b,_ in s[3]}))
    from .repository_origins import breakdown
    nodes=None;observed=None;error=None
    with app.store.connect() as db:
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='metric_current'").fetchone():
            row=db.execute("SELECT data,good_at,error FROM metric_current WHERE name='nodes'").fetchone()
            if row:
                nodes=json.loads(zlib.decompress(row['data'])).get('directory') if row['data'] else None
                observed=row['good_at'];error=row['error']
    parts=breakdown(nodes);counts={r['key']:r['count'] for r in parts['rows']}
    inventory=dict(origins=parts,observed_at=observed,error=error,
                   unlinked_locations=sum(not n.get('board_ids') for n in nodes) if nodes is not None else None)
    if nodes is None:message='Current repository origin and board-link coverage has not been measured.'
    else:
        message=(f"Origin review: {counts.get('unresolved',0)} unresolved, "
                 f"{counts.get('conflicting',0)} conflicting and {counts.get('unassessed',0)} awaiting assessment "
                 f"across {len(nodes)} known locations. {inventory['unlinked_locations']} locations lack an explicit owning-board link. "
                 'Saved roles and review reasons are available in repository details; project-family consolidation remains separate.')
        if error:message+=' These are last-good measurements; the latest source check failed.'
    for item in value['items']:
        if item['id'] in {'mapping','roles'}:
            item['inventory']=inventory
            item['summary']=message+' Owning task: '+', '.join(t['state'] for t in item['tasks'])+'.'
            if item.get('explanation'):item['explanation']['today']=message
            for task in item['tasks']:
                if task['id']=='DRM-58':task['explanation']=dict(title='Finish project-family and board relationships',work=message,outcome='Keep every location understandable and connected to its owning work.')
    value['fingerprint']=digest([value['items'],value['watermarks']])
    return value


def latest(db):
    row=db.execute("SELECT run_id,updated_at,result FROM units WHERE stage='8' AND json_type(result,'$.attention')='object' ORDER BY updated_at DESC LIMIT 1").fetchone()
    if not row:return None
    a=json.loads(row['result'])['attention']
    return dict(run_id=row['run_id'],saved_at=row['updated_at'],fingerprint=a['fingerprint'],items=a['items'],changes=a.get('changes',[]))


def snapshot(app, db):
    a=current(app);previous=latest(db);old={i['id']:i for i in previous['items']} if previous else {}
    a['changes']=[dict(id=i['id'],before=old.get(i['id'],{}).get('summary'),after=i['summary']) for i in a['items'] if digest(i)!=digest(old.get(i['id']))]
    a['previous_cycle']=previous['run_id'] if previous else None
    if len(encoded(a).encode())>96*1024:raise Refusal('attention_limit','Attention receipt exceeds 96 KiB; reduce duplicated task evidence.')
    return a
