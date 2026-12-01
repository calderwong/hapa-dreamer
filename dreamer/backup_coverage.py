"""Native source identities versus accepted backups. Reads never launch work."""
import hashlib
import json
import sqlite3
import time
from pathlib import Path

_cache={}
REFRESH_SECONDS=60


def db(path):
    return sqlite3.connect(Path(path).resolve().as_uri()+'?mode=ro',uri=True,timeout=1)


def document(path,limit=8*1024**2):
    raw=Path(path).read_bytes()
    if len(raw)>limit:raise ValueError('Native coverage report exceeds its declared bound')
    return json.loads(raw),hashlib.sha256(raw).hexdigest()


def protected(data,lane,required_ids=None):
    kind='image' if lane=='stills' else 'video'
    with db(data/'library.sqlite') as catalog:
        ids={r[0] for r in catalog.execute('SELECT f.uuid FROM photos_backup_files f JOIN assets a ON a.id=f.asset WHERE a.kind=?',(kind,))}
        if catalog.execute("SELECT 1 FROM sqlite_master WHERE name='photos_resource_editions'").fetchone():
            ids.update(r[0] for r in catalog.execute('SELECT DISTINCT e.uuid FROM photos_resource_editions e JOIN photos_edition_resources r ON r.edition=e.id JOIN assets a ON a.id=r.asset WHERE a.kind=?',(kind,)))
    # The completed census already establishes its original protected set.
    # If catalog receipts close every remaining ID, no idle native journal
    # needs to be opened merely to prove the same backups again.
    if required_ids is not None and required_ids <= ids:return ids
    folder='get-current' if lane=='stills' else 'video-current'
    with db(data/folder/'state.sqlite') as journal:
        ids.update(r[0] for r in journal.execute("SELECT uuid FROM items WHERE json_extract(backup,'$.verified_at') IS NOT NULL AND (json_array_length(backup,'$.files')>0 OR json_extract(backup,'$.existing.sha256') IS NOT NULL)"))
    return ids


def photo_source(data):
    state=data/'get-current'
    reports=sorted((state/'dreamer-source-inventory').glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    for path in reports:
        request=state/'dreamer-delta-requests'/path.stem
        if not (request/'execution.json').exists():continue
        execution,_=document(request/'execution.json')
        if execution.get('state')!='complete':continue
        receipt,_=document(request/'call/result.json')
        report,digest=document(path)
        if receipt.get('report')!=str(path) or receipt.get('report_sha256')!=digest:
            raise ValueError('Native photo coverage receipt does not match its report')
        values=report['media']['photos'];gaps={g['uuid'] for g in values['gaps']}
        if len(gaps)!=values['gap'] or values['backed_up']+len(gaps)!=values['known']:
            raise ValueError('Native photo coverage identities do not reconcile')
        remaining=gaps-protected(data,'stills',gaps)
        return {'id':'photos','name':'Apple Photos · photos','known':values['known'],
                'backed_up':values['known']-len(remaining),'backup_gap':len(remaining),
                'inventory_at':report['checked_at'],'report':str(path),
                'basis':'Full native photo census; prior protected identities plus subsequently accepted backups of its exact gap IDs.'}
    return {'id':'photos','name':'Apple Photos · photos','known':None,'backed_up':None,'backup_gap':None,
            'inventory_at':None,'basis':'No completed full photo receipt comparison is available.'}


def video_source(data):
    with db(data/'video-current/state.sqlite') as journal:
        row=journal.execute('SELECT id,inventory FROM cycles WHERE inventory IS NOT NULL ORDER BY created DESC LIMIT 1').fetchone()
        if row is None:raise ValueError('No completed native video census is available')
        inventory=json.loads(row[1])
        if 'visible_identifiers' not in inventory:
            call=journal.execute("SELECT result FROM calls WHERE id=? AND state='accepted'",(row[0]+'-inventory',)).fetchone()
            if call is None:raise ValueError('Native video census has no saved identity membership')
            inventory=json.loads(call[0])
    ids=set(inventory['visible_identifiers'])
    if len(ids)!=inventory['visible_videos']:raise ValueError('Native video census membership count differs')
    backed=ids&protected(data,'video')
    return {'id':'videos','name':'Apple Photos · videos','known':len(ids),'backed_up':len(backed),
            'backup_gap':len(ids-backed),'inventory_at':inventory['frozen_at'],
            'report':str(data/'video-current/state.sqlite'),
            'basis':'Exact saved native video census membership versus accepted catalog, occurrence-edition and native backup receipts. Shared-album copies retain their source fidelity.'}


def read(data,refresh=False):
    data=Path(data).resolve();key=str(data);prior=_cache.get(key)
    if not refresh and prior and time.monotonic()-prior[0]<REFRESH_SECONDS:return prior[1]
    rows=[]
    for name,reader in [('photos',photo_source),('videos',video_source)]:
        try:row={**reader(data),'state':'measured','checked_at':time.time()}
        except (OSError,sqlite3.Error,ValueError,KeyError,TypeError) as exc:
            old=next((r for r in prior[1] if r['id']==name),None) if prior else None
            row={**(old or {'id':name,'name':'Apple Photos · '+name,'known':None,'backed_up':None,'backup_gap':None,'inventory_at':None}),
                 'state':'stale' if old and old.get('known') is not None else 'unavailable','error':str(exc)[:500]}
        rows.append(row)
    _cache[key]=(time.monotonic(),rows)
    return rows
