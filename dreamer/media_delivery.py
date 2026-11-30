"""Finite native media selections and dated outcome readback. Never dispatch owners."""
import json
import sqlite3
import time
from pathlib import Path
from .store import Refusal, digest, encoded, now
from .sources import readonly
from .service import unpack, required_text
from .media import config as catalog_config

SOURCE='photos-delivery'
SCHEMA='hapa.dreamer.media-delivery.v1'
INDEXED={'indexed','indexed_partial'}


def configuration(app,lane):
    c=app.sources.config.get(SOURCE)
    if lane not in {'stills','video'} or not c or c.get('kind')!='media_delivery':raise Refusal('media_owner_unavailable','Register the native still/video delivery journals.',404)
    b=c['journals'][lane];p=Path(b['path']).resolve(strict=True);st=p.stat()
    if b.get('identity')!=[st.st_dev,st.st_ino]:raise Refusal('source_replaced','Native delivery journal changed identity; review its binding.')
    return b,p


def controls(db,cycle_id=None):
    sql='SELECT id,state,created,deadline,config_sha,error,updated FROM cycles'
    # Known-item revision cycles own a separate item table. They must not
    # replace the latest acquisition census with an apparently empty library.
    has_slot=any(r[1]=='slot' for r in db.execute('PRAGMA table_info(cycles)'))
    latest=" WHERE slot IS NULL OR slot NOT LIKE 'dreamer-revision:%'" if has_slot else ''
    r=db.execute(sql+(' WHERE id=?' if cycle_id else latest+' ORDER BY created DESC LIMIT 1'),(cycle_id,) if cycle_id else ()).fetchone()
    if not r:raise Refusal('media_cycle_missing','No native media cycle is recorded.',404)
    value=dict(r);value['deadline_expired']=value['deadline']<=time.time();return value


def _item(db,uid):
    r=db.execute('SELECT uuid,cycle,state,substr(metadata,1,65537) AS metadata,length(metadata) AS metadata_chars,substr(backup,1,65537) AS backup,length(backup) AS backup_chars,substr(assets,1,8193) AS assets,length(assets) AS assets_chars,index_run,substr(error,1,2000) AS error,updated FROM items WHERE uuid=?',(uid,)).fetchone()
    if not r:raise Refusal('media_item_missing','The selected native Photos identity is unavailable.',404)
    x=dict(r)
    if any((x.pop(k) or 0)>n for k,n in [('metadata_chars',65536),('backup_chars',65536),('assets_chars',8192)]):raise Refusal('source_limit','Native media item exceeds the bounded read.',413)
    for field in ['metadata','backup','assets']:x[field]=json.loads(x[field]) if x[field] else None
    if not isinstance(x['metadata'],dict) or (x['assets'] is not None and (not isinstance(x['assets'],list) or len(x['assets'])>16 or any(not isinstance(a,str) for a in x['assets']))):raise Refusal('media_item_schema','Native item metadata/resource shape needs owner review.')
    x['metadata_digest']=digest(x['metadata']);x['digest']=digest(x);return x


def inventory(app,lane='stills',state='',after='',limit=30):
    if not isinstance(state,str) or len(state)>80 or not isinstance(after,str) or len(after)>200 or type(limit) is not int or not 1<=limit<=50:raise Refusal('query_limit','Invalid media item page.',400)
    _,p=configuration(app,lane)
    with readonly(p) as db:
        db.execute('BEGIN');c=controls(db);args=[c['id'],after];where='cycle=? AND uuid>?'
        if state:where+=' AND state=?';args.append(state)
        ids=[r[0] for r in db.execute('SELECT uuid FROM items WHERE '+where+' ORDER BY uuid LIMIT ?',args+[limit+1])]
        items=[]
        for uid in ids[:limit]:
            x=_item(db,uid);m=x['metadata'];items.append({k:x[k] for k in ['uuid','cycle','state','updated','error','digest','metadata_digest']}|{'title':m.get('original_filename') or m.get('filename') or uid,'capture_time':m.get('creation_date') or m.get('date'),'assets':x['assets'] or []})
        counts=dict(db.execute('SELECT state,count(*) FROM items WHERE cycle=? GROUP BY state',(c['id'],)))
        event=db.execute('SELECT COALESCE(MAX(id),0) FROM events').fetchone()[0]
    return {'lane':lane,'cycle':c,'counts':counts,'event_watermark':event,'items':items,'next_cursor':ids[limit-1] if len(ids)>limit else None,
            'scope':'Latest native acquisition cycle; selected known-item revision checks remain in their separate saved requests. Capture date is separate from discovery. Selection freezes exact UUID/resource metadata, not this changing page.',
            'dispatch':'No native start/resume or deadline renewal is available through this reader.'}


def permission(app,manifest):
    c=app.sources.config.get(SOURCE)
    if digest(c)!=manifest['source_config_digest']:raise Refusal('media_route_changed','The registered native delivery route changed after selection.')
    if digest(app.sources.config.get('photos-catalog'))!=manifest['catalog_config_digest']:raise Refusal('media_route_changed','The registered catalog route changed after selection.')


def read_permission(app,manifest):
    """Read saved editions across an explicitly reviewed device-number change.

    Execution still uses permission(). History cannot authorize a new path,
    inode, owner, source kind or any other configuration change.
    """
    try:
        permission(app,manifest);return
    except Refusal as exc:
        if exc.code!='media_route_changed':raise
    history=app.store.root/'source-binding-history.json'
    if history.is_symlink() or not history.is_file() or history.stat().st_size>65536:
        raise Refusal('media_route_changed','Review the historical source binding before reading these editions.')
    entries=json.loads(history.read_text()).get('entries',[])
    if not isinstance(entries,list) or len(entries)>32:raise Refusal('media_route_changed','Invalid source binding history.')
    for sid,field in ((SOURCE,'source_config_digest'),('photos-catalog','catalog_config_digest')):
        current=app.sources.config.get(sid)
        if digest(current)==manifest[field]:continue
        match=next((x for x in entries if x.get('source')==sid and digest(x.get('before'))==manifest[field] and digest(x.get('after'))==digest(current)),None)
        if not match:raise Refusal('media_route_changed','The saved source is not covered by a reviewed binding transition.')
        before=json.loads(encoded(match['before']));after=match['after']
        pairs=[(before['journals'][lane],after['journals'][lane]) for lane in ('stills','video')] if sid==SOURCE else [(before,after)]
        for old,new in pairs:
            if old.get('path')!=new.get('path') or not isinstance(old.get('identity'),list) or len(old['identity'])!=2 or old['identity'][1]!=new['identity'][1]:
                raise Refusal('media_route_changed','Historical read cannot change paths or inode identity.')
            old['identity'][0]=new['identity'][0]
            path=Path(new['path'])
            if path.resolve()!=path or [path.stat().st_dev,path.stat().st_ino]!=new['identity']:
                raise Refusal('source_replaced','The registered source no longer matches the reviewed transition.')
        if before!=after:raise Refusal('media_route_changed','Historical read allows device-number changes only.')


def prepare(app,payload,key):
    purpose=required_text(payload,'purpose',500);lane=payload.get('lane');selected=payload.get('items')
    if not isinstance(selected,list) or not 1<=len(selected)<=16 or any(not isinstance(x,dict) or not isinstance(x.get('uuid'),str) or len(x['uuid'])>200 for x in selected) or len({x['uuid'] for x in selected})!=len(selected):raise Refusal('media_selection','Choose 1–16 exact native media items.',400)
    def save(db):
        _,p=configuration(app,lane);catalog_config(app.sources)
        with readonly(p) as native:
            native.execute('BEGIN');c=controls(native);items=[]
            if payload.get('cycle_id')!=c['id']:raise Refusal('media_cycle_changed','The native cycle differs from the inspected selection.')
            for s in selected:
                x=_item(native,s['uuid'])
                if x['cycle']!=c['id'] or x['digest']!=s.get('digest'):raise Refusal('media_selection_changed','A selected native item changed; inspect it before freezing.')
                items.append({'uuid':x['uuid'],'metadata_digest':x['metadata_digest'],'title':x['metadata'].get('original_filename') or x['uuid'],'initial_state':x['state'],'initial_digest':x['digest']})
        m={'schema':SCHEMA,'kind':'media_delivery','lane':lane,'native_cycle':c,'items':items,'source_config_digest':digest(app.sources.config[SOURCE]),'catalog_config_digest':digest(app.sources.config.get('photos-catalog')),'criterion':'native_indexed_with_catalog_evidence','dispatch':False}
        rid='media:'+digest([key,m])[:24];at=now()
        db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,NULL)',(rid,'prepared',purpose,encoded(m),at,at))
        for x in items:db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,x['uuid'],'media','pending',encoded({'checks':0}),at))
        app.store.event(db,'media.selection_frozen',{'run_id':rid,'lane':lane,'native_cycle':c['id'],'items':len(items),'manifest_digest':digest(m)},key)
        return {'ok':True,'run_id':rid,'items':len(items),'native_dispatch':False}
    return app.store.mutation(key,payload,save)


def catalog_receipt(app,item):
    """Check saved owner correspondence; never fetch/hash external originals."""
    b=item['backup'];ids=item['assets'] or []
    if not isinstance(b,dict) or b.get('uuid')!=item['uuid'] or not ids:return {'satisfied':False,'reason':'Original receipt or exact catalog resources are not yet recorded.','resources':[]}
    _,p=catalog_config(app.sources);resources=[]
    with readonly(p) as db:
        db.execute('BEGIN')
        for aid in ids:
            a=db.execute('SELECT id,revision,kind FROM assets WHERE id=?',(aid,)).fetchone()
            f=db.execute('SELECT uuid,expected_sha,expected_bytes FROM photos_backup_files WHERE asset=?',(aid,)).fetchone()
            if not a or not f or a['revision']!=f['expected_sha']:
                return {'satisfied':False,'reason':'An exact catalog resource revision or original mapping is unavailable.','resources':resources}
            occurrence=f['uuid']==item['uuid']
            if not occurrence and db.execute("SELECT 1 FROM sqlite_master WHERE name='video_original_occurrences'").fetchone():occurrence=bool(db.execute('SELECT 1 FROM video_original_occurrences WHERE uuid=? AND asset=?',(item['uuid'],aid)).fetchone())
            files=b.get('files',[])
            if not isinstance(files,list):return {'satisfied':False,'reason':'Native original receipt file list is malformed.','resources':resources}
            receipt_match=any(f['expected_sha']==r.get('sha256') and f['expected_bytes']==r.get('bytes') for r in files if isinstance(r,dict))
            if not receipt_match and b.get('version')=='hapa.video-existing-original.v1':
                proof=b.get('existing') or {};original=b.get('original') or {}
                if not isinstance(proof,dict) or not isinstance(original,dict):return {'satisfied':False,'reason':'Native existing-original receipt needs owner review.','resources':resources}
                receipt_match=(proof.get('asset')==aid and proof.get('sha256')==original.get('sha256')==f['expected_sha'] and proof.get('bytes')==original.get('bytes')==f['expected_bytes'])
            if not occurrence or not receipt_match:return {'satisfied':False,'reason':'Native original receipt and catalog mapping do not match this occurrence.','resources':resources}
            n=db.execute('SELECT id,recipe,created,substr(coverage,1,2000) AS coverage FROM analyses WHERE asset=? AND revision=? ORDER BY rowid DESC LIMIT 1',(aid,a['revision'])).fetchone()
            o=db.execute('SELECT id,kind,start_us,end_us FROM observations WHERE asset=? AND revision=? AND analysis=? ORDER BY rowid DESC LIMIT 1',(aid,a['revision'],n['id'])).fetchone() if n else None
            if not n or not o:return {'satisfied':False,'reason':'The exact revision has no saved native analysis/observation yet.','resources':resources}
            indexed=bool(db.execute('SELECT 1 FROM projections p JOIN observations o ON o.id=p.observation AND p.revision=o.revision WHERE o.asset=? AND o.revision=? LIMIT 1',(aid,a['revision'])).fetchone())
            if not indexed:return {'satisfied':False,'reason':'No native searchable projection is recorded for this revision.','resources':resources}
            resources.append({'asset':aid,'revision':a['revision'],'bytes':f['expected_bytes'],'analysis':dict(n),'observation':dict(o),'search_projection':True})
    return {'satisfied':True,'resources':resources,'reason':'Owner indexed state and exact original/catalog/search correspondence recorded; coverage may be partial.'}


def row(db,rid):
    r=unpack(db.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone())
    if not r or r['manifest'].get('kind')!='media_delivery':raise Refusal('media_run_missing','Select a saved native media delivery selection.',404)
    return r


def advance(app,payload,key):
    rid=required_text(payload,'run_id',200)
    def save(db):
        r=row(db,rid);m=r['manifest'];permission(app,m)
        if payload.get('item_id') is not None:
            unit=unpack(db.execute('SELECT * FROM units WHERE run_id=? AND id=?',(rid,required_text(payload,'item_id',200))).fetchone())
            if not unit:raise Refusal('media_item_missing','The item is not part of this frozen selection.',404)
        else:unit=unpack(db.execute("SELECT * FROM units WHERE run_id=? AND status!='accepted' ORDER BY CASE status WHEN 'pending' THEN 0 ELSE 1 END,updated_at,id LIMIT 1",(rid,)).fetchone())
        if not unit:return {'ok':True,'run_id':rid,'state':'observed','native_dispatch':False}
        spec=next(x for x in m['items'] if x['uuid']==unit['id']);_,p=configuration(app,m['lane'])
        read_error=None;c={'id':m['native_cycle']['id'],'state':'unavailable','deadline_expired':None};mark=None
        try:
            with readonly(p) as native:
                native.execute('BEGIN');c=controls(native,m['native_cycle']['id']);x=_item(native,spec['uuid'])
                mark=native.execute('SELECT COALESCE(MAX(id),0) FROM events').fetchone()[0]
        except (Refusal,OSError,sqlite3.DatabaseError) as exc:
            read_error=str(exc);x={'state':'unavailable','digest':None,'updated':None,'error':read_error}
        result={'checks':unit['result']['checks']+1,'checked_at':now(),'native_cycle':c,'event_watermark':mark,'item_state':x['state'],'item_digest':x['digest'],'item_updated':x['updated'],'native_error':x['error'],'satisfied':False,'resources':[],'dispatch':False,
                'protection':'Saved original receipt only; no fresh external readback or independent recovery claim.'}
        if read_error:result['reason']='Native item readback unavailable: '+read_error
        elif x['cycle']!=m['native_cycle']['id'] or x['metadata_digest']!=spec['metadata_digest']:result['reason']='The native occurrence/resource metadata changed after selection; prepare a new exact selection.'
        elif x['state'] not in INDEXED:result['reason']='Native item is '+x['state']+'. Existing holds, attempts and absolute deadline remain unchanged.'
        else:
            try:result.update(catalog_receipt(app,x))
            except (Refusal,OSError,sqlite3.DatabaseError) as exc:result['reason']='Native catalog readback unavailable: '+str(exc)
        status='accepted' if result['satisfied'] else 'held'
        db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=? AND id=?',(status,encoded(result),now(),rid,unit['id']))
        remaining=db.execute("SELECT count(*) FROM units WHERE run_id=? AND status!='accepted'",(rid,)).fetchone()[0]
        state='observed' if not remaining else 'needs_review' if status=='held' else 'checking'
        db.execute('UPDATE runs SET status=?,updated_at=? WHERE id=?',(state,now(),rid))
        app.store.event(db,'media.owner_readback',{'run_id':rid,'uuid':unit['id'],'state':status,'receipt':result},key)
        return {'ok':True,'run_id':rid,'state':state,'item':unit['id'],'receipt':result,'remaining':remaining,'native_dispatch':False}
    return app.store.mutation(key,payload,save)


def describe(run):
    accepted=sum(u['status']=='accepted' for u in run['units'])
    run['media_progress']={'selected':len(run['units']),'accepted':accepted,'held':sum(u['status']=='held' for u in run['units']),
      'criterion':'native_indexed_with_catalog_evidence','native_dispatch':False,'scope':'Exact selected native outcome readback; not full Photos capture, complete scene understanding or independent recovery.'}
