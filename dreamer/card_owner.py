"""Exact reviewed-design handoff to Builder; this boundary cannot buy artwork."""
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import threading
import time
from .store import Refusal, digest, encoded, now, MAX_LOCAL_BYTES, COMMIT_RESERVE
from .knowledge import sha, immutable, describe

EVENT_PREFIX = 'card_owner'
LEASE_SECONDS = 75


def configuration(app):
    path = app.store.root / 'card-owner.json'
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 16384:
        raise Refusal('card_owner_unconfigured', 'Builder’s exact reviewed-design route has not been configured.')
    c = json.loads(path.read_text())
    root, node, profile = (Path(c[k]) for k in ('root', 'node', 'profile'))
    for p in (root, node, profile):
        if not p.is_absolute() or p.resolve() != p or not p.exists():
            raise Refusal('card_owner_changed', 'Builder’s configured owner path is missing or redirected.')
    if profile != Path.home() / 'Library/Application Support/hapa-avatar-builder':
        raise Refusal('card_owner_changed', 'Only the existing local Builder profile is supported.')
    for p, ident in ((node,c['node_identity']), (profile,c['profile_identity'])):
        st=p.stat()
        if [st.st_dev,st.st_ino] != ident:raise Refusal('card_owner_changed','Builder executable or profile identity changed.')
    names = c['files']
    if 'cli/hell-week-designs.cjs' not in names or 'electron/hell-week-reviewed-designs.cjs' not in names:
        raise Refusal('card_owner_changed','Reviewed owner modules are missing from the configuration.')
    for name, expected in names.items():
        if not re.fullmatch(r'(?:cli/hell-week-designs|electron/hell-week-[a-z-]+)\.cjs', name):
            raise Refusal('card_owner_changed','An unreviewed module was supplied.')
        p=root/name
        if p.resolve()!=p or not p.is_file() or p.stat().st_size>1024*1024 or sha(p.read_bytes())!=expected:
            raise Refusal('card_owner_changed','Builder code changed; reconcile the route before another action.')
    p=profile/'hell-week-storage.json'
    if p.is_symlink() or not p.is_file() or p.stat().st_size>16384 or sha(p.read_bytes())!=c['storage_sha256']:
        raise Refusal('card_owner_changed','Registered external storage configuration changed.')
    return c


def load(db, rid):
    from .service import unpack
    r=unpack(db.execute('SELECT * FROM runs WHERE id=?',(rid,)).fetchone())
    if not r or r['manifest'].get('kind')!='card_owner_delivery':
        raise Refusal('delivery_not_found','Select an existing Builder handoff.',404)
    return r


def permission(app, db, m):
    app.permitted_record(db,m['record']['id'],m['record']['revision'])
    row=db.execute('SELECT manifest FROM runs WHERE id=?',(m['illustration_run'],)).fetchone()
    if not row or digest(json.loads(row[0]))!=m['illustration_digest']:
        raise Refusal('card_run_changed','The frozen illustration run changed.')


def prepare(app, p, key):
    from .service import unpack, required_text
    author=required_text(p,'author',200)
    quality=p.get('quality')
    if quality not in {'low','medium','high'}:raise Refusal('invalid_quality','Choose low, medium or high quality.',400)
    def save(db):
        c=configuration(app)
        art=unpack(db.execute('SELECT * FROM runs WHERE id=?',(p.get('illustration_run'),)).fetchone())
        if not art or art['manifest'].get('kind')!='illustration':raise Refusal('invalid_card_run','Select a saved illustration run.',400)
        a=art['manifest'];rid='card-owner:'+digest(art['id'])[:24]
        require_admission(app,db,{'illustration_run':art['id']})
        if db.execute('SELECT 1 FROM runs WHERE id=?',(rid,)).fetchone():raise Refusal('delivery_exists','Reuse the saved Builder handoff '+rid+'.')
        if not re.fullmatch(r'[a-zA-Z0-9_.:-]{1,120}',a['model']):raise Refusal('invalid_model','Prepare a comparison run with an explicit model identifier before handoff.',400)
        if a['settings']!={'width':1024,'height':1536}:raise Refusal('unsupported_settings','This Builder route requires exactly 1024 × 1536 and no seed or extra settings. Prepare a comparison run with those settings.',400)
        record=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',(a['set_id'],a['set_revision'])).fetchone())
        m={'kind':'card_owner_delivery','record':{k:record[k] for k in ('id','revision','digest')},'illustration_run':art['id'],
           'illustration_digest':digest(a),'owner':'hapa-avatar-builder','owner_config':c,'author':author,'source_refs':record['source_refs'],
           'max_apply_attempts':3,'max_checks':12,'deadline':time.time()+86400,'visibility':'local-private','canon':'not_promoted'}
        permission(app,db,m)
        from .lineage import require_current
        require_current(app,db,{'kind':'record',**m['record']})
        cards=[]
        for member in a['members']:
            r=unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?',(member['id'],member['revision'])).fetchone())
            if r['digest']!=member['design_digest'] or r['body']['image_prompt']!=member['prompt']:
                raise Refusal('design_changed','An exact design or prompt differs from its frozen run.')
            cards.append({'record':{k:r[k] for k in ('id','revision','digest')},'record_json':encoded({k:r[k] for k in ('kind','title','body','source_refs')}),'prompt_sha256':sha(member['prompt'].encode())})
        packet={'schema':'hapa.dreamer.builder-designs.v1','owner':'hapa-dreamer','request_id':art['id'],'name':record['title'],
                'set':m['record'],'model':a['model'],'settings':{'quality':quality,'size':'1024x1536'},'cards':cards}
        raw=encoded(packet).encode()
        if not 1<=len(cards)<=128 or len(raw)>512*1024:raise Refusal('card_packet_limit','Select 1–128 designs within the 512 KiB transfer bound; nothing is truncated.',413)
        if app.store.footprint()+COMMIT_RESERVE+2*1024*1024>MAX_LOCAL_BYTES:raise Refusal('storage_held','The handoff does not fit the shared local storage reservation.')
        folder=app.store.root/'card-owner'/rid.split(':')[1]
        if folder.is_symlink() or folder.parent.is_symlink():raise Refusal('storage_symlink','Handoff directory is redirected.')
        folder.mkdir(parents=True,exist_ok=True,mode=0o700);immutable(folder/'packet.json',raw)
        h=sha(art['id'].encode());native='hw-'+ '-'.join((h[:8],h[8:12],h[12:16],h[16:20],h[20:32]))
        m.update(folder=str(folder),packet_sha256=sha(raw),native_run=native,bytes=len(raw),cards=len(cards),quality=quality)
        at=now();db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(rid,'prepared','Builder handoff · '+record['title'],encoded(m),at,at,None))
        db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,'delivery','owner_delivery','prepared',encoded({'attempts':[],'checks':0,'lease_until':0,'receipt':None}),at))
        app.store.event(db,'card_owner.prepared',{'run_id':rid,'illustration_run':art['id'],'record':m['record'],'cards':len(cards),'native_dispatch':False},key)
        return {'ok':True,'run_id':rid,'state':'prepared','native_dispatch':False}
    return app.store.mutation(key,p,save)


def verify_files(m):
    p=Path(m['folder'])/'packet.json'
    if p.resolve()!=p or not p.is_file() or p.stat().st_size>512*1024 or sha(p.read_bytes())!=m['packet_sha256']:
        raise Refusal('delivery_file_changed','Prepared design packet is missing or changed.')


def validate_report(m, report, apply):
    if report.get('ok') is not True or report.get('owner')!='hapa-avatar-builder' or report.get('id')!=m['native_run'] or report.get('nativeDispatch') is not False:
        raise Refusal('owner_receipt_mismatch','Builder returned an unexpected receipt.')
    if not apply:
        if report.get('packetHash')!=m['packet_sha256'] or type(report.get('fresh')) is not bool:
            raise Refusal('owner_receipt_mismatch','Builder did not verify the exact packet.')
        if report['fresh']:
            packet=json.loads((Path(m['folder'])/'packet.json').read_text());cards=report.get('cards',[])
            if len(cards)!=len(packet['cards']):raise Refusal('owner_receipt_mismatch','Incomplete owner Card readback.')
            for got, expected in zip(cards,packet['cards']):
                if got.get('source')!=expected['record'] or got.get('promptSha256')!=expected['prompt_sha256']:
                    raise Refusal('owner_receipt_mismatch','A returned Card differs from the reviewed design.')
    return report


def invoke(m, apply):
    c=m['owner_config']
    argv=[c['node'],str(Path(c['root'])/'cli/hell-week-designs.cjs'),'prepare' if apply else 'check',str(Path(m['folder'])/'packet.json')]
    return invoke_command(c,argv,lambda report:validate_report(m,report,apply))


def invoke_command(c,argv,validate,role='card-owner'):
    if os.environ.get('HAPA_DREAMER_ROLE'):raise Refusal('worker_recursion','A worker cannot dispatch an owner process.')
    child=None;prior=None;guard=threading.current_thread() is threading.main_thread()
    def interrupted(signum,frame):raise SystemExit(128+signum)
    try:
        if guard:prior=signal.signal(signal.SIGTERM,interrupted)
        child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=c['root'],
            env={'PATH':'/usr/bin:/bin','HOME':str(Path.home()),'HAPA_DREAMER_ROLE':role},start_new_session=True)
        out,err=child.communicate(timeout=60)
        if len(out)+len(err)>512*1024:raise Refusal('owner_receipt_limit','Builder receipt exceeded its bounded response size.')
        if child.returncode:raise Refusal('owner_delivery_failed','Builder could not complete this action: '+err.decode(errors='replace')[:2000])
        return validate(json.loads(out))
    except subprocess.TimeoutExpired:
        raise Refusal('owner_timeout','Builder exceeded this action’s window. Check saved progress before any further import.')
    finally:
        if child:
            # Own the whole group, including the native disk identity probe.
            try:os.killpg(child.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.wait(timeout=2)
            try:os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            for stream in (child.stdout,child.stderr):
                if stream:stream.close()
        if guard and prior is not None:signal.signal(signal.SIGTERM,prior)


def accept_report(app,db,m,report):
    for c in report['cards']:
        qid=m['illustration_run']+':'+c['source']['id']
        row=db.execute('SELECT body FROM queue WHERE id=?',(qid,)).fetchone()
        b=json.loads(row[0]);b['owner_receipt']={'owner':m['owner'],'run_id':m['native_run'],'handoff': 'card-owner:'+digest(m['illustration_run'])[:24],
            'observed_at':now(),**c}
        state='owner_registered_candidate' if c.get('registration') else ('owner_artwork_saved' if c.get('image') else 'owner_design_ready')
        db.execute('UPDATE queue SET body=?,state=?,version=version+1,updated_at=? WHERE id=?',(encoded(b),state,now(),qid))


def require_admission(app,db,m):
    from .queue_control import require_admission as check
    check(db,m['illustration_run'])


def advance(app,p,key):
    from .delivery import advance as execute
    return execute(app,p,key,sys.modules[__name__])
