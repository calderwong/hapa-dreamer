"""Explicit design-only native Card birth; artwork/publication remain separate."""
import json,re,time
from pathlib import Path
from . import card_owner
from .knowledge import sha
from .store import Refusal,digest,encoded,now


def configuration(app):
    p=app.store.root/'card-custody.json'
    if p.is_symlink() or not p.is_file() or p.stat().st_size>16384:raise Refusal('custody_unconfigured','The exact native custody API has not been registered.')
    c=json.loads(p.read_text());owner=card_owner.configuration(app)
    if set(c)!={'api_base','files'} or not re.fullmatch(r'http://127\.0\.0\.1:[1-9][0-9]{0,4}',c['api_base']):raise Refusal('custody_owner_changed','Custody requires the registered literal loopback API.')
    if set(c['files'])!={'server/card-custody-service.mjs','src/domain/card-custody.js'}:raise Refusal('custody_owner_changed','Custody modules differ from the reviewed owner route.')
    for name,expected in c['files'].items():
        f=Path(owner['root'])/name
        if f.resolve()!=f or not f.is_file() or f.stat().st_size>1024*1024 or sha(f.read_bytes())!=expected:raise Refusal('custody_owner_changed','Native custody code changed; reconcile the registered route.')
    return c


def invoke(m,c,ordinal,action):
    owner=m['owner_config'];packet=json.loads((Path(m['folder'])/'packet.json').read_text());expected=packet['cards'][ordinal]
    argv=[owner['node'],str(Path(__file__).resolve().parents[1]/'scripts/builder_custody.cjs'),owner['root'],owner['profile'],str(Path(m['folder'])/'packet.json'),str(ordinal),action,c['api_base'],m['author']]
    def validate(r):
        if (r.get('ok') is not True or r.get('owner')!='hapa-avatar-builder' or r.get('id')!=m['native_run'] or r.get('packetHash')!=m['packet_sha256'] or r.get('action')!=action or r.get('source')!=expected['record'] or r.get('promptSha256')!=expected['prompt_sha256'] or r.get('nativeDispatch') is not False or type(r.get('exists')) is not bool or len(encoded(r).encode())>16384):raise Refusal('custody_receipt_mismatch','Native custody readback differs from the selected design.')
        native=m['native_run']+'-card-'+sha((expected['record']['id']+':'+str(expected['record']['revision'])).encode())[:20]
        if r.get('nativeCardId')!=native:raise Refusal('custody_receipt_mismatch','Native Card identity differs from the frozen design.')
        receipt=r.get('receipt')
        if r['exists']:
            if not isinstance(receipt,dict) or receipt.get('cardId')!=native or receipt.get('cardRevisionId')!='created-'+r.get('semanticSnapshotDigest','')[:16] or not re.fullmatch('[a-f0-9]{64}',r.get('semanticSnapshotDigest','')):raise Refusal('custody_receipt_mismatch','Native origin commitment is missing or changed.')
        elif receipt is not None or action=='create':raise Refusal('custody_receipt_mismatch','Native creation was not confirmed.')
        return r
    return card_owner.invoke_command(owner,argv,validate,'card-custody')


def operate(app,p,key):
    action=p.get('action');source=p.get('source')
    if action not in {'check','create'} or not isinstance(source,dict):raise Refusal('invalid_custody_action','Choose a design and check or create its native origin.',400)
    with app.store.connect() as db:
        old=db.execute('SELECT * FROM requests WHERE id=?',(key,)).fetchone()
        if old:
            if old['input_digest']!=digest(p):raise Refusal('request_key_conflict','Request key has different content.')
            return json.loads(old['response'])
        if db.execute('SELECT 1 FROM requests WHERE id=?',(key+':intent',)).fetchone():raise Refusal('custody_uncertain','This action has an unresolved intent; use a new check after its lease.')
    def admit(db):
        r=card_owner.load(db,p.get('run_id'));m=r['manifest'];card_owner.permission(app,db,m)
        if card_owner.configuration(app)!=m['owner_config']:raise Refusal('delivery_owner_changed','Configured owner differs from the frozen handoff.')
        card_owner.verify_files(m);c=configuration(app);packet=json.loads((Path(m['folder'])/'packet.json').read_text())
        ordinal=next((i for i,x in enumerate(packet['cards']) if x['record']==source),None)
        if ordinal is None:raise Refusal('custody_source_changed','Select an exact design revision in this handoff.')
        app.permitted_record(db,source['id'],source['revision']);clock=time.time()
        if db.execute("SELECT 1 FROM units WHERE stage='owner_delivery' AND json_extract(result,'$.lease_until')>? LIMIT 1",(clock,)).fetchone():raise Refusal('delivery_in_flight','An owner action is still within its saved lease.')
        u=json.loads(db.execute('SELECT result FROM units WHERE run_id=?',(r['id'],)).fetchone()[0])
        if not (u.get('receipt') or {}).get('fresh'):raise Refusal('design_import_required','Import and read back the exact native designs first.')
        entries=u.setdefault('custody',{});entry=entries.setdefault(source['id'],{'source':source,'owner_config':c,'attempts':[],'checks':0,'state':'unobserved'})
        if entry['source']!=source or entry['owner_config']!=c:raise Refusal('custody_owner_changed','The exact custody route or design changed.')
        if action=='create':
            from .queue_control import require_admission
            require_admission(db,m['illustration_run'],source['id'])
            from .lineage import require_current
            require_current(app,db,{'kind':'record',**source});require_current(app,db,{'kind':'record',**m['record']})
            if entry['state']!='ready' or clock-entry.get('checked_at',0)>60:raise Refusal('fresh_check_required','Check the exact native origin before creation; unresolved writes require readback.')
            if len(entry['attempts'])>=3 or clock>=m['deadline']:raise Refusal('custody_budget_exhausted','The saved creation allowance or handoff deadline is exhausted.')
            entry['attempts'].append({'request_key':key,'at':now(),'state':'intent_recorded'})
        else:
            if entry['checks']>=12:raise Refusal('custody_checks_exhausted','Twelve custody checks consumed; inspect the unresolved delivery.')
            entry['checks']+=1
        entry.update(state='awaiting_receipt',request_key=key,action=action,at=now());u['lease_until']=clock+card_owner.LEASE_SECONDS
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=?',(encoded(u),now(),r['id']))
        app.store.event(db,'card_custody.intent',{'run_id':r['id'],'source':source,'action':action,'lease_until':u['lease_until']},key+':intent')
        return {'run_id':r['id'],'manifest':m,'config':c,'ordinal':ordinal}
    admitted=app.store.mutation(key+':intent',p,admit);report=None;failure=None;started=time.monotonic()
    try:report=invoke(admitted['manifest'],admitted['config'],admitted['ordinal'],action)
    except (Refusal,OSError,ValueError) as e:failure={'code':getattr(e,'code',type(e).__name__),'reason':str(e)}
    def finish(db):
        rid=admitted['run_id'];u=json.loads(db.execute('SELECT result FROM units WHERE run_id=?',(rid,)).fetchone()[0]);entry=u['custody'][source['id']]
        if entry['request_key']!=key:raise Refusal('custody_action_changed','A later check superseded this action.')
        state='awaiting_receipt' if failure else ('origin_verified' if report['exists'] else 'ready')
        entry.update(state=state,receipt=report,error=failure,observed_at=now(),elapsed_seconds=round(time.monotonic()-started,6));u['lease_until']=0
        if action=='check' and not failure:entry['checked_at']=time.time()
        if action=='create':entry['attempts'][-1].update(state='uncertain' if failure else state)
        if report and report['exists']:
            qid=admitted['manifest']['illustration_run']+':'+source['id'];row=db.execute('SELECT body FROM queue WHERE id=?',(qid,)).fetchone()
            body=json.loads(row[0]);body['custody_receipt']={**report,'handoff':rid,'observed_at':entry['observed_at']}
            db.execute('UPDATE queue SET body=?,version=version+1,updated_at=? WHERE id=?',(encoded(body),now(),qid))
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=?',(encoded(u),now(),rid))
        result={'ok':failure is None,'run_id':rid,'source':source,'action':action,**{k:entry[k] for k in ('state','receipt','error','observed_at','elapsed_seconds')}}
        app.store.event(db,'card_custody.result',result,key);return result
    return app.store.mutation(key,p,finish)
