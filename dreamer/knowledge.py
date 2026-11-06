"""Finite, explicit delivery through Second Brain's scoped owner CLI."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import threading
import time
from .store import Refusal, digest, encoded, now, MAX_LOCAL_BYTES, COMMIT_RESERVE


def sha(data):
    return hashlib.sha256(data).hexdigest()


def configuration(app, filename='knowledge-owner.json'):
    path = app.store.root / filename
    if path.is_symlink() or not path.is_file() or path.stat().st_size > 8192:
        raise Refusal('knowledge_owner_unconfigured', 'The exact Second Brain owner route is not configured; no delivery was attempted.')
    config = json.loads(path.read_text())
    module, database = Path(config['module']), Path(config['database'])
    for p in (module, database):
        if not p.is_absolute() or p.is_symlink() or not p.is_file() or p.resolve() != p:
            raise Refusal('knowledge_owner_changed', 'Owner path is missing or redirected; reconcile the registered route.')
    st = database.stat()
    if module.stat().st_size > 65536 or sha(module.read_bytes()) != config['module_sha256'] or [st.st_dev, st.st_ino] != config['database_identity']:
        raise Refusal('knowledge_owner_changed', 'Owner code or database identity changed; inspect before admitting delivery.')
    return config


def permission(app, db, manifest):
    r = manifest['record']
    app.permitted_record(db, r['id'], r['revision'])
    from .research import load, permission as research_permission, units
    run = load(db, manifest['research_run'])
    research_permission(app, db, run['manifest'], units(db, run['id']))


def load(db, rid):
    from .service import unpack
    run = unpack(db.execute('SELECT * FROM runs WHERE id=?', (rid,)).fetchone())
    if not run or run['manifest'].get('kind') != 'knowledge_delivery':
        raise Refusal('delivery_not_found', 'Select an existing knowledge delivery.', 404)
    return run


def render(record, author, evidence):
    b = record['body']
    lines = ['# ' + record['title'], '', 'Private source-owned research; not canon or independent verification.',
             '', 'Delivery attribution: ' + author, 'Dreamer record: ' + record['id'] + ' / edition ' + str(record['revision']),
             'Record digest: ' + record['digest'], 'Research run: ' + b['run_id'], 'Disposition: ' + b['disposition']]
    for key in ['answer', 'confidence_basis', 'implications', 'alternatives_tradeoffs', 'stop_reason']:
        lines += ['', '## ' + key.replace('_', ' ').title(), b[key]]
    lines += ['', '## Findings']
    for c in b['claims']:
        lines += ['', '- [' + c['basis'] + '] ' + c['text'], '  Applies to: ' + c['applicability'], '  Evidence: ' + ', '.join(c['source_refs'])]
    lines += ['', '## Contrary evidence', json.dumps(b['challenge'], ensure_ascii=False, indent=2)]
    for key in ['competing_explanations', 'remaining_gaps', 'recommendations']:
        lines += ['', '## ' + key.replace('_', ' ').title(), *('- ' + s for s in b[key])]
    lines += ['', '## Exact source references', 'References preserve owner custody; raw source bodies are not exported.']
    for e in evidence:
        lines += ['', json.dumps({k:e[k] for k in ['id','source_id','native_id','revision','title','observed_at','source_time']}, ensure_ascii=False)]
        if e['kind']=='external_research':
            lines += [json.dumps(e['locator'],ensure_ascii=False)]
    return '\n'.join(lines) + '\n'


def immutable(path, data):
    # All three delivery adapters use this writer inside Store.mutation's
    # shared two-MiB reservation. Largest packet is 512 KiB; no media payloads.
    if not isinstance(data, bytes) or len(data) > 512 * 1024:
        raise Refusal('delivery_file_limit', 'A prepared control file exceeds its 512 KiB limit.', 413)
    if path.is_symlink():
        raise Refusal('delivery_file_changed', 'Prepared delivery file is redirected.')
    if path.exists():
        if path.stat().st_size != len(data) or path.read_bytes() != data:
            raise Refusal('delivery_file_changed', 'Prepared delivery bytes differ; retained evidence requires reconciliation.')
        return
    with os.fdopen(os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as f:
        f.write(data); f.flush(); os.fsync(f.fileno())
    fd = os.open(str(path.parent), os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)


def prepare(app, p, key):
    from .service import unpack, required_text
    author = required_text(p, 'author', 200)
    def save(db):
        config = configuration(app)
        r = unpack(db.execute('SELECT * FROM records WHERE id=? AND revision=?', (p.get('record_id'), p.get('revision'))).fetchone())
        if not r or r['body'].get('schema') != 'hapa.dreamer.research-dossier.v1':
            raise Refusal('qualified_dossier_required', 'Select an exact completed, cited research dossier.', 400)
        rid = 'knowledge:' + digest([r['id'], r['revision'], r['digest']])[:24]
        if db.execute('SELECT 1 FROM runs WHERE id=?', (rid,)).fetchone():
            raise Refusal('delivery_exists', 'This edition already has delivery ' + rid + '; reuse its retained attempts.')
        m = {'kind':'knowledge_delivery', 'record':{k:r[k] for k in ['id','revision','digest']}, 'research_run':r['body']['run_id'],
             'owner':'hapa-second-brain', 'owner_config':config, 'author':author, 'source_refs':r['source_refs'],
             'max_apply_attempts':3, 'max_checks':12, 'deadline':time.time()+86400, 'visibility':'local-private', 'canon':'not_promoted'}
        permission(app, db, m)
        from .lineage import require_current
        require_current(app,db,{'kind':'record',**m['record']})
        if db.execute('SELECT status FROM runs WHERE id=?', (m['research_run'],)).fetchone()[0] != 'completed':
            raise Refusal('research_incomplete', 'Research must be completed before knowledge delivery.')
        evidence = [unpack(db.execute('SELECT * FROM evidence WHERE id=?', (ref,)).fetchone()) for ref in r['source_refs']]
        body = render(r, author, evidence).encode()
        if len(body)>128*1024 or len(r['title'])>240:
            raise Refusal('knowledge_payload_limit', 'Owner delivery admits up to 128 KiB and a 240-character title.', 413)
        if app.store.footprint()+COMMIT_RESERVE+1024*1024>MAX_LOCAL_BYTES:
            raise Refusal('storage_held', 'Delivery and its journal do not fit the shared local reservation.')
        folder=app.store.root/'knowledge'/rid.split(':')[1]
        if folder.is_symlink() or folder.parent.is_symlink():raise Refusal('storage_symlink','Delivery directory redirected.')
        folder.mkdir(parents=True,exist_ok=True,mode=0o700)
        slug='hapa-dreamer-research-'+r['id'].split(':')[1]+'-r'+str(r['revision'])
        provenance={'record_owner':'hapa-dreamer','record_id':r['id'],'revision':r['revision'],'record_digest':r['digest'],
                    'run_id':m['research_run'],'author':author,'source_refs':r['source_refs'],'visibility':'local-private','truth_status':'authored_research_not_canon'}
        document={'slug':slug,'title':r['title'],'path':'dossier.md','article_type':'research','provenance':provenance}
        index={'contract':'hapa.protocol-index/v1','owner':'hapa-dreamer','documents':[document]}
        metadata={'manager':index['contract'],'owner':index['owner'],'source_root':str(folder),'source_path':'dossier.md',
                  'body_sha256':sha(body),'article_type':'research','provenance':provenance}
        revision=sha(json.dumps([slug,r['title'],body.decode(),metadata],sort_keys=True,ensure_ascii=False).encode())
        m.update(folder=str(folder),body_sha256=sha(body),manifest_sha256=sha(encoded(index).encode()),bytes=len(body),
                 article={'slug':slug,'article_id':'article:'+hashlib.sha1(slug.encode()).hexdigest()[:16],'article_type':'research','revision':revision,'body_sha256':sha(body)})
        immutable(folder/'dossier.md',body);immutable(folder/'manifest.json',encoded(index).encode())
        at=now();db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)',(rid,'prepared','Knowledge delivery · '+r['title'],encoded(m),at,at,None))
        db.execute('INSERT INTO units VALUES(?,?,?,?,?,?)',(rid,'delivery','owner_delivery','prepared',encoded({'attempts':[],'checks':0,'lease_until':0,'receipt':None}),at))
        app.store.event(db,'knowledge.prepared',{'run_id':rid,'record':m['record'],'article':m['article'],'bytes':len(body)},key)
        return {'ok':True,'run_id':rid,'state':'prepared','native_write':False}
    return app.store.mutation(key,p,save)


def verify_files(m):
    folder=Path(m['folder'])
    if folder.resolve()!=folder:raise Refusal('delivery_file_changed','Prepared directory is redirected.')
    for name, expected, maximum in [('dossier.md',m['body_sha256'],128*1024),('manifest.json',m['manifest_sha256'],65536)]:
        path=folder/name
        if path.is_symlink() or not path.is_file() or path.stat().st_size>maximum or sha(path.read_bytes())!=expected:
            raise Refusal('delivery_file_changed','Prepared '+name+' is missing or changed; no owner invocation.')


def invoke(m, apply):
    """One reviewed child, no shell/loaders, bounded lifetime and cleanup."""
    if os.environ.get('HAPA_DREAMER_ROLE'):raise Refusal('worker_recursion','Worker may not become an owner dispatcher.')
    c=m['owner_config'];argv=[sys.executable,'-E','-s','-B',c['module'],'--source-root',m['folder'],'--manifest',str(Path(m['folder'])/'manifest.json'),'--db',c['database'],'--apply' if apply else '--check']
    child=None;prior=None;guard=threading.current_thread() is threading.main_thread()
    def interrupted(signum, frame):raise SystemExit(128+signum)
    try:
        if guard:prior=signal.signal(signal.SIGTERM,interrupted)
        child=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={'PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1','HAPA_DREAMER_ROLE':'knowledge-owner'},cwd=str(Path(c['module']).parent))
        out,err=child.communicate(timeout=20)
        if len(out)+len(err)>65536:raise Refusal('owner_receipt_limit','Owner receipt exceeded the reviewed limit; reconcile without replay.')
        if child.returncode not in ({0} if apply else {0,2}):
            raise Refusal('owner_delivery_failed','Owner CLI failed: '+err.decode(errors='replace')[:2000])
        report=json.loads(out)
        docs=report.get('documents',[])
        if not report.get('ok') or len(docs)!=1 or any(docs[0].get(k)!=v for k,v in m['article'].items()):
            raise Refusal('owner_receipt_mismatch','Owner receipt does not match the exact prepared document.')
        if report.get('fresh') != (child.returncode==0):raise Refusal('owner_receipt_mismatch','Owner exit and freshness disagree.')
        return report
    except subprocess.TimeoutExpired:
        raise Refusal('owner_timeout','Owner exceeded its finite window; inspect/reconcile, never blindly replay.')
    finally:
        if child and child.poll() is None:
            child.terminate()
            try:child.wait(timeout=2)
            except subprocess.TimeoutExpired:child.kill();child.wait(timeout=2)
        if child:
            for stream in (child.stdout,child.stderr):
                if stream:stream.close()
        if guard and prior is not None:signal.signal(signal.SIGTERM,prior)


EVENT_PREFIX='knowledge'

def advance(app,p,key):
    from .delivery import advance as execute
    return execute(app,p,key,sys.modules[__name__])


def describe(run):
    u=run['units'][0]['result'];m=run['manifest']
    run['delivery_telemetry']={'apply_attempts':len(u['attempts']),'checks':u['checks'],'max_apply_attempts':m['max_apply_attempts'],'max_checks':m['max_checks'],'lease_until':u['lease_until'],'acknowledged':run['status']=='acknowledged','last_error':u.get('last_error'),'owner':m['owner'],'canon':'not_promoted','recovery':'Local durable records and owner immutable revision; independent-device protection not qualified.'}
    if run['status'] in {'checking','applying'} and time.time()>=u['lease_until']:run['effective_state']='needs_reconciliation'
    return run
