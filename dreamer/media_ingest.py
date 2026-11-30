"""Finite native acquisition requests through the registered Raw Library owner."""
import hashlib
import json
import os
from pathlib import Path
import selectors
import signal
import subprocess
import threading
import time
from . import media_delivery
from .sources import readonly
from .service import unpack,required_text
from .store import Refusal,digest,encoded,now,MAX_LOCAL_BYTES,COMMIT_RESERVE
from .knowledge import immutable

KIND='media_ingest'
ACTIONS={'prepare','dispatch','inspect','reconcile','stop','release'}
SCOPE='Finite new still-image/video additions and selected known-item revision checks through Raw Library. Existing jobs remain separate; saved evidence offers the revision-check action.'
STILL_SCOPE='Finite new still-image additions through Raw Library. Videos and revisions of known Photos IDs remain separate; existing jobs are not resumed.'
VIDEO_SCOPE='Finite new original videos through Raw Library: external backup, speech/audio, six-second visual sampling and searchable summaries. Known Photos ID revisions and Live Photo motion remain separate.'


REVISION_FILES={'dreamer_ingest/'+n for n in ('owner.py','launch.py','video.py','video_launch.py','revisions.py','revision_catalog.py','revision_photos.py','revision_launch.py','revision_stills.py','revision_video.py')}
DELTA_FILES=REVISION_FILES|{'dreamer_ingest/'+n for n in ('delta.py','delta_catalog.py','delta_photos.py','delta_launch.py','delta_stills.py','delta_video.py')}
DELTA_SCOPE='Inspect the next persistent known-Photos identity page for metadata changes. Older and backdated items remain in scope; original-byte verification and indexing are separate revision requests.'
REVISION_SCOPE='Recheck selected known Photos items, preserve original-resource and metadata editions, and reuse exact bytes/index results. Edited renditions, Live Photo motion and deletion propagation remain outside this action.'


def configuration(app,lane='stills',mode='new'):
    if lane not in {'stills','video'}:raise Refusal('media_ingest_lane','Choose still images or videos.',400)
    if mode not in {'new','revisions','discovery'}:raise Refusal('media_ingest_mode','Choose new items or known-item revisions.',400)
    path=app.store.root/((lane+'-'+mode+'-owner.json') if mode in {'revisions','discovery'} else ('media-ingest-owner.json' if lane=='stills' else 'video-ingest-owner.json'))
    if path.is_symlink() or not path.is_file() or path.stat().st_size>16384:raise Refusal('media_ingest_unconfigured','The finite native media request route is not configured.')
    c=json.loads(path.read_text());root=Path(c['root'])
    _,journal=media_delivery.configuration(app,lane)
    if root.resolve()!=root or root!=journal.parents[2]:raise Refusal('media_ingest_owner_changed','The native acquisition owner differs from the registered media journal.')
    files={'dreamer_ingest/owner.py','dreamer_ingest/launch.py'}
    if lane=='video':files.update({'dreamer_ingest/video.py','dreamer_ingest/video_launch.py'})
    entrypoint='dreamer_ingest/owner.py' if lane=='stills' else 'dreamer_ingest/video.py'
    if mode=='revisions':files=REVISION_FILES;entrypoint='dreamer_ingest/revision_'+lane+'.py'
    if mode=='discovery':files=DELTA_FILES;entrypoint='dreamer_ingest/delta_'+lane+'.py'
    if set(c['files'])!=files or c.get('entrypoint','dreamer_ingest/owner.py')!=entrypoint:raise Refusal('media_ingest_owner_changed','The reviewed native request modules changed.')
    for name,sha in c['files'].items():
        p=root/name
        if p.resolve()!=p or not p.is_file() or p.stat().st_size>128*1024 or hashlib.sha256(p.read_bytes()).hexdigest()!=sha:raise Refusal('media_ingest_owner_changed','Native request code changed; reconcile its registration before dispatch.')
    native=root/('data/get-current/config.json' if lane=='stills' else 'data/video-current/config.json')
    if native.resolve()!=native or native.stat().st_size>256*1024:raise Refusal('media_ingest_owner_changed','Native configuration is redirected or oversized.')
    config=json.loads(native.read_text())
    if c['python']!=config['index_python']:raise Refusal('media_ingest_owner_changed','The registered native interpreter changed.')
    return c


def route(app,m):
    return configuration(app,m.get('lane','stills'),m.get('mode','new'))


def action_configuration(app,m,action):
    current=route(app,m);saved=m['owner_config']
    if current==saved:return current
    # Inspection, exact-job stop and terminal-job release remain available after an explicitly
    # registered code update. Never retarget the owner, interpreter or entrypoint,
    # renew the frozen execution permission, or rewrite the old request manifest.
    if (action in {'inspect','stop','release'} and set(current['files'])==set(saved['files'])
            and {k:v for k,v in current.items() if k!='files'}=={k:v for k,v in saved.items() if k!='files'}):
        return current
    raise Refusal('media_ingest_owner_changed','The request belongs to another registered owner revision.')


def permission(app,m):
    media_delivery.permission(app,m)


def invoke(c,args):
    """One CLI child, at most one launchctl grandchild; bounded control only.

    launchd owns any explicitly dispatched media job independently. Killing this
    transport never proves a dispatched job stopped; inspect its saved request.
    """
    if os.environ.get('HAPA_DREAMER_ROLE')=='media-ingest-control':raise Refusal('worker_recursion','A media control worker cannot dispatch another control worker.')
    child=None;chunks={};end=time.monotonic()+25;prior=None
    guard=threading.current_thread() is threading.main_thread()
    def interrupted(signum,frame):raise KeyboardInterrupt('Native control transport interrupted; inspect the saved request.')
    try:
        if guard:prior=signal.signal(signal.SIGTERM,interrupted)
        child=subprocess.Popen([c['python'],'-I','-B',str(Path(c['root'])/c.get('entrypoint','dreamer_ingest/owner.py')),*args],
            cwd=c['root'],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
            env={'PATH':'/usr/bin:/bin','HOME':str(Path.home()),'LANG':'C.UTF-8','PYTHONDONTWRITEBYTECODE':'1','HAPA_DREAMER_ROLE':'media-ingest-control'},start_new_session=True)
        chunks={child.stdout:bytearray(),child.stderr:bytearray()}
        with selectors.DefaultSelector() as poll:
            for stream in chunks:poll.register(stream,selectors.EVENT_READ)
            while poll.get_map():
                if time.monotonic()>=end:raise Refusal('media_ingest_transport_timeout','Native control response timed out. Inspect the same request before another start.')
                for item,_ in poll.select(.1):
                    block=os.read(item.fileobj.fileno(),8192)
                    if not block:poll.unregister(item.fileobj);continue
                    chunks[item.fileobj].extend(block)
                    if sum(len(x) for x in chunks.values())>512*1024:raise Refusal('media_ingest_receipt_limit','Native control output exceeded its bound. Inspect the existing request.')
        child.wait(timeout=max(.01,end-time.monotonic()))
        try:result=json.loads(chunks[child.stdout])
        except (ValueError,UnicodeError):raise Refusal('media_ingest_response','The native owner returned no valid receipt. Inspect the same request.')
        if not isinstance(result,dict) or result.get('ok') is not True:raise Refusal('media_ingest_held',str(result.get('error','Native request held.'))[:2000] if isinstance(result,dict) else 'Native request held.')
        return result
    finally:
        if child is not None:
            if child.poll() is None:
                child.terminate()
                try:child.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    os.killpg(child.pid,signal.SIGKILL);child.wait(timeout=2)
            for stream in chunks:stream.close()
        if guard and prior is not None:signal.signal(signal.SIGTERM,prior)


def row(db,rid):
    r=unpack(db.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone())
    if not r or r['manifest'].get('kind')!=KIND:raise Refusal('media_ingest_missing','Select a saved fresh-media request.',404)
    return r


def latest(app):
    with app.store.connect() as db:r=db.execute("SELECT id FROM runs WHERE json_extract(manifest,'$.kind')=? ORDER BY rowid DESC LIMIT 1",(KIND,)).fetchone()
    return {'run':app.run(r[0]) if r else None,'scope':SCOPE}


def prepare(app,p,key):
    purpose=required_text(p,'purpose',500);n=p.get('max_items');lane=p.get('lane','stills');duration=p.get('max_video_seconds',600);mode=p.get('mode','new');uuids=p.get('uuids')
    reuse=p.get('reuse_retained_originals',False)
    backup_only=p.get('backup_only',False)
    backup_first=p.get('backup_first',False)
    if type(backup_first) is not bool or (backup_first and (lane!='stills' or mode!='new')):raise Refusal('media_backup_scope','Backup-first applies to new still-image acquisition.',400)
    if type(backup_only) is not bool or (backup_only and (lane!='video' or mode not in {'new','revisions'})):raise Refusal('media_backup_scope','Backup-only applies to new or revised video originals.',400)
    if type(reuse) is not bool or (reuse and (mode!='revisions' or lane!='stills')):raise Refusal('media_repair_scope','Retained-original repair requires a selected still-image revision request.',400)
    if mode not in {'new','revisions','discovery'}:raise Refusal('media_ingest_mode','Choose new items or known-item revisions.',400)
    if mode=='revisions':
        import re
        if not isinstance(uuids,list) or not 1<=len(uuids)<=8 or any(not isinstance(x,str) or not re.fullmatch(r'[A-Za-z0-9-]{1,100}',x) for x in uuids) or len(set(uuids))!=len(uuids):raise Refusal('media_revision_selection','Choose 1–8 distinct known Photos items.',400)
        n=len(uuids)
    if lane not in {'stills','video'}:raise Refusal('media_ingest_lane','Choose still images or videos.',400)
    if type(n) is not int or not 1<=n<=(10000 if backup_only or backup_first else 512 if mode=='discovery' else 8):raise Refusal('media_ingest_limit','Choose up to 10,000 backup-first stills or backup-only videos, 512 metadata observations or eight analyzed originals.',400)
    pages=p.get('max_pages');round_id=p.get('round_id')
    if pages is not None:
        if mode!='discovery' or type(pages) is not int or not 1<=pages<=128:
            raise Refusal('media_delta_window','Choose 1–128 pages for metadata continuation.',400)
        round_id=required_text(p,'round_id',160)
    elif round_id is not None:raise Refusal('media_delta_window','A saved round needs a page budget.',400)
    if lane=='video' and (type(duration) is not int or not 1<=duration<=3600):raise Refusal('media_ingest_duration','Choose a maximum video length of 1–3600 seconds.',400)
    def save(db):
        c=configuration(app,lane,mode);rid='media-ingest:'+digest([key,p])[:24];native='dreamer-'+digest(rid)[:32]
        m={'kind':KIND,'schema':'hapa.dreamer.media-ingest.v1','owner_config':c,'native_request':native,'max_items':n,
           'lane':lane,'mode':mode,
           'source_config_digest':digest(app.sources.config.get(media_delivery.SOURCE)),
           'catalog_config_digest':digest(app.sources.config.get('photos-catalog')),'scope':VIDEO_SCOPE if lane=='video' else STILL_SCOPE}
        if mode=='revisions':m.update(uuids=uuids,scope=REVISION_SCOPE)
        if reuse:m.update(reuse_retained_originals=True,scope='Repair selected still-image indexing using verified retained originals and matching Photos metadata. No new PhotoKit byte export or historical attempt reset.')
        if mode=='discovery':m['scope']=DELTA_SCOPE
        if pages is not None:m.update(max_pages=pages,round_id=round_id,scope='Continue the saved known-Photos round across committed metadata pages. Backup, indexing and cultivation remain separate.')
        if p.get('discovered_in'):
            source=row(db,required_text(p,'discovered_in',200));permission(app,source['manifest'])
            unit=unpack(db.execute('SELECT * FROM units WHERE run_id=?',(source['id'],)).fetchone())['result']
            receipt=unit.get('receipt') or {}
            if mode!='revisions' or source['manifest'].get('mode')!='discovery' or source['manifest']['lane']!=lane or unit.get('error'):
                raise Refusal('media_delta_selection','Select a verified discovery page in the same media lane.')
            from .media_deltas import verify_page
            verify_page(app,source['manifest'],receipt)
            page=receipt.get('page') or {}
            if 'max_pages' in source['manifest']:
                from .media_deltas import window_page
                page=window_page(app,source['id'],p.get('discovered_page_index'))['page']
            candidates={x['uuid'] for x in page.get('items',[]) if x['state']=='metadata_changed'}
            if not set(uuids)<=candidates:raise Refusal('media_delta_selection','Selected items are not changed candidates on that page.')
            m['discovered_in']={'run_id':source['id'],'native_request':source['manifest']['native_request'],'page_digest':digest(page)}
            if 'max_pages' in source['manifest']:m['discovered_in']['page_index']=p['discovered_page_index']
        if app.store.footprint()+COMMIT_RESERVE+2*1024*1024>MAX_LOCAL_BYTES:raise Refusal('storage_held','The request does not fit the shared control reservation.')
        folder=app.store.root/'media-ingest'/native
        if folder.resolve()!=folder:raise Refusal('storage_symlink','The request folder is redirected.')
        folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        packet={'request_id':native,'purpose':purpose,'max_items':n,'new_additions_only':True}
        if lane=='video' and mode=='new':packet['max_video_seconds']=duration;m['max_video_seconds']=duration
        if backup_first:
            packet['backup_first']=True;m['backup_first']=True
            m['scope']='Back up all admitted new still originals before image analysis, reusing accepted originals and catalog results. Unadmitted and historical gaps remain visible.'
        if backup_only:
            packet['backup_only']=True;m['backup_only']=True
            m['scope']='Incremental original video backup and catalog import. Deep video analysis explicitly deferred by the user; frame-only identification is separate.'
        if mode=='revisions':
            packet={'request_id':native,'purpose':purpose,'uuids':uuids,**({'backup_only':True} if backup_only else {})}
            if backup_only:m['scope']='Preserve current original video resource editions and catalog identities. Earlier editions remain; deep analysis is explicitly deferred and frame identification is separate.'
        if reuse:packet['reuse_retained_originals']=True
        if mode=='discovery':packet={'request_id':native,'purpose':purpose,'page_size':n}
        if pages is not None:packet.update(max_pages=pages,round_id=round_id)
        raw=encoded(packet).encode();immutable(folder/'packet.json',raw);m.update(packet=str(folder/'packet.json'),packet_digest=hashlib.sha256(raw).hexdigest())
        at=now();db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,NULL)',(rid,'planned',purpose,encoded(m),at,at))
        db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,'request',KIND,'planned',encoded({'receipt':None,'pending':None,'error':None,'resources':[]}),at))
        app.store.event(db,'media_ingest.planned',{'run_id':rid,'native_request':native,'max_items':n},key)
        return {'ok':True,'run_id':rid,'state':'planned'}
    return app.store.mutation(key,p,save)


def resources(app,m,receipt):
    if m.get('mode')=='discovery':
        from .media_deltas import verify_page
        return verify_page(app,m,receipt)
    cycle=receipt.get('cycle')
    if not cycle:return []
    if m.get('mode')=='revisions':
        from .media_revisions import resources as revision_resources
        return revision_resources(app,m,receipt)
    _,path=media_delivery.configuration(app,m.get('lane','stills'));results=[]
    with readonly(path) as db:
        rows=db.execute('SELECT uuid FROM items WHERE cycle=? ORDER BY uuid LIMIT 9',(cycle['id'],)).fetchall()
        if len(rows)>m['max_items']:raise Refusal('media_ingest_scope_changed','The owner returned more items than the request admitted.')
        for row_ in rows:
            item=media_delivery._item(db,row_[0])
            if item['state'] in media_delivery.INDEXED:
                results.append({'uuid':item['uuid'],**media_delivery.catalog_receipt(app,item)})
            else:
                backup=item.get('backup') or {}
                results.append({'uuid':item['uuid'],'satisfied':False,'resources':[],
                    'state':item['state'],'reason':'Native item is '+item['state']+'.',
                    'error':item.get('error'),'index_run':item.get('index_run'),
                    'original_receipt':{'recorded':bool(backup),'bytes':backup.get('bytes'),
                        'verified_at':backup.get('verified_at')},
                    'scope':'Saved native original receipt; indexing and independent protection remain separate.'})
    return results


def advance(app,p,key):
    rid=required_text(p,'run_id',200);action=p.get('action')
    if action not in ACTIONS:raise Refusal('media_ingest_action','Choose prepare, dispatch, inspect, reconcile, stop or release.',400)
    if not isinstance(key,str) or not 8<=len(key)<=200:raise Refusal('request_key_required','Use a stable request key of 8–200 characters.',400)
    action_key='media-ingest-action:'+digest(key);done=action_key+':done'
    with app.store.connect() as db:
        old=db.execute('SELECT input_digest,response FROM requests WHERE id=?',(done,)).fetchone()
        if old:
            if old[0]!=digest(p):raise Refusal('request_key_conflict','That request key belongs to a different action.')
            return json.loads(old[1])
    def intent(db):
        r=row(db,rid);m=r['manifest'];permission(app,m)
        control=action_configuration(app,m,action)
        u=unpack(db.execute('SELECT * FROM units WHERE run_id=?',(rid,)).fetchone())['result']
        if u['pending'] and u['pending']['key']!=action_key and action not in {'inspect','reconcile','stop'}:raise Refusal('media_ingest_reconcile','Inspect the unfinished action before another start.')
        if action not in {'prepare','inspect','reconcile','stop'} and not u.get('receipt'):raise Refusal('media_ingest_prepare','Prepare or inspect the native request first.')
        u['pending']={'key':action_key,'action':action,'at':now()};u['error']=None
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=?',(encoded(u),now(),rid))
        app.store.event(db,'media_ingest.action_intent',{'run_id':rid,'action':action,'owner_revision':digest(control)},action_key)
        return {'manifest':m,'control_config':control}
    saved_intent=app.store.mutation(action_key,p,intent);m=saved_intent['manifest']
    control=saved_intent.get('control_config',m['owner_config']);failure=None;receipt=None;found=[]
    try:
        if action_configuration(app,m,action)!=control:raise Refusal('media_ingest_owner_changed','Owner changed before dispatch.')
        if action not in {'inspect','stop','release'}:
            packet=Path(m['packet'])
            if packet.resolve()!=packet or not packet.is_file() or packet.stat().st_size>8192 or hashlib.sha256(packet.read_bytes()).hexdigest()!=m['packet_digest']:raise Refusal('media_ingest_packet_changed','The frozen request packet changed.')
        args=['prepare',m['packet']] if action=='prepare' else [action,m['native_request']]
        if action=='dispatch':args+=['--key','dreamer-'+digest(action_key)[:32]]
        receipt=invoke(control,args)
        if receipt.get('request_id')!=m['native_request']:raise Refusal('media_ingest_wrong_receipt','Owner receipt names a different request.')
        found=resources(app,m,receipt)
    except (Refusal,OSError,ValueError) as exc:failure=str(exc)[:2000]
    def finish(db):
        r=row(db,rid);u=unpack(db.execute('SELECT * FROM units WHERE run_id=?',(rid,)).fetchone())['result']
        state='needs_attention' if failure else 'running' if receipt.get('launch',{}).get('running') else receipt.get('execution',{}).get('state','prepared')
        if receipt and not receipt.get('launch',{}).get('running') and receipt.get('last_launch_exit',{}):
            if receipt['last_launch_exit'].get('state')=='held' and receipt['last_launch_exit'].get('at',0)>=receipt.get('execution',{}).get('reconciled_at',0):state='held'
        if receipt and receipt.get('stop_requested'):state='stop_requested' if receipt.get('launch',{}).get('running') else 'stopped'
        if (u.get('pending') or {}).get('key')==action_key:
            u.update(pending=None,error=failure,checked_at=now())
            if receipt:u.update(receipt=receipt,resources=found)
            db.execute('UPDATE units SET status=?,result=?,updated_at=? WHERE run_id=?',(state,encoded(u),now(),rid))
            db.execute('UPDATE runs SET status=?,updated_at=? WHERE id=?',(state,now(),rid))
        app.store.event(db,'media_ingest.action_result',{'run_id':rid,'action':action,'state':state,'error':failure,'receipt':receipt},done)
        return {'ok':True,'run_id':rid,'state':state,'error':failure}
    return app.store.mutation(done,p,finish)


def describe(run):
    unit=run['units'][0]['result'];receipt=unit.get('receipt') or {}
    run['media_ingest']={**unit,'scope':run['manifest'].get('scope',STILL_SCOPE),'counts':receipt.get('counts',{}),
        'verified_indexed_items':sum(x['satisfied'] for x in unit.get('resources',[]))}
