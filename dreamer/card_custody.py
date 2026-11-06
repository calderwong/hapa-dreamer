"""Exact native Card birth, staging and selected delivery; no artwork dispatch."""
import json,re,time
from datetime import datetime
from pathlib import Path
from . import card_owner
from .knowledge import sha
from .store import Refusal,digest,encoded,now

PUBLICATION_FILES={'server/avatar-overwind-origin.mjs','server/avatar-overwind-subscriber.mjs'}


def publication_configuration(app,action=None):
    p=app.store.root/'card-publication.json'
    if p.is_symlink() or not p.is_file() or p.stat().st_size>16384:raise Refusal('publication_unconfigured','Selected publication is not enabled: the native owner change boundary and delivery scope still need qualification.')
    c=json.loads(p.read_text());owner=card_owner.configuration(app)
    if set(c)!={'files','actions','reason'} or set(c['files'])!=PUBLICATION_FILES or not isinstance(c['actions'],list) or any(x not in {'stage','send'} for x in c['actions']) or not isinstance(c['reason'],str) or not c['reason'].strip():raise Refusal('publication_owner_changed','Publication registration is invalid.')
    for name,expected in c['files'].items():
        f=Path(owner['root'])/name
        if f.resolve()!=f or not f.is_file() or f.stat().st_size>1024*1024 or sha(f.read_bytes())!=expected:raise Refusal('publication_owner_changed','Native publication code changed; reconcile the selected route.')
    if action is not None and action not in c['actions']:raise Refusal('publication_held',c['reason'])
    return c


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
    if action in {'stage','send'}:argv.append(encoded(c['publication_selection']))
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


def publication_authorization(app,p,key):
    """An explicit one-attempt authorization; never renew the import or create work."""
    operation=p.get('action');source=p.get('source')
    if operation not in {'authorize_publication','revoke_publication'} or not isinstance(source,dict):
        raise Refusal('invalid_publication_authorization','Select one exact design and authorize or revoke publication.',400)
    actor=p.get('actor');reason=p.get('reason')
    if not isinstance(actor,str) or not actor.strip() or len(actor)>200 or not isinstance(reason,str) or not reason.strip() or len(reason)>2000:
        raise Refusal('invalid_publication_authorization','Name the authorizing actor and the current scope/reason.',400)
    def apply(db):
        r=card_owner.load(db,p.get('run_id'));m=r['manifest'];clock=time.time()
        card_owner.permission(app,db,m);card_owner.verify_files(m)
        if card_owner.configuration(app)!=m['owner_config']:raise Refusal('delivery_owner_changed','The frozen owner changed.')
        u=json.loads(db.execute('SELECT result FROM units WHERE run_id=?',(r['id'],)).fetchone()[0])
        entry=u.get('custody',{}).get(source.get('id'))
        if not entry or entry['source']!=source:raise Refusal('custody_source_changed','Select a previously observed exact design in this handoff.')
        if db.execute("SELECT 1 FROM units WHERE stage='owner_delivery' AND json_extract(result,'$.lease_until')>? LIMIT 1",(clock,)).fetchone():raise Refusal('delivery_in_flight','Reconcile the active owner action first.')
        history=entry.setdefault('publication_authorizations',[])
        latest=history[-1] if history else None
        if operation=='revoke_publication':
            if not latest or latest['id']!=p.get('authorization_id') or latest['state']!='authorized':raise Refusal('authorization_changed','Select the current authorization to revoke.')
            latest.update(state='revoked',revoked_at=now(),revoked_by=actor.strip(),revocation_reason=reason.strip())
            scope=latest
        else:
            from .queue_control import require_admission
            from .lineage import require_current
            require_admission(db,m['illustration_run'],source['id'])
            require_current(app,db,{'kind':'record',**source});require_current(app,db,{'kind':'record',**m['record']})
            if entry['owner_config']!=configuration(app) or entry['state']!='origin_verified':raise Refusal('origin_required','Reconcile the exact existing origin before authorizing publication.')
            action=p.get('publication_action')
            if action not in {'stage','send'}:raise Refusal('invalid_publication_authorization','Choose staging or exact sending.',400)
            pc=publication_configuration(app,action)
            try:
                dt=datetime.fromisoformat(p['deadline'].replace('Z','+00:00'))
                if dt.tzinfo is None:raise ValueError()
                deadline=dt.timestamp()
            except (KeyError,TypeError,ValueError,AttributeError):raise Refusal('invalid_publication_authorization','Supply a deadline with a timezone.',400)
            if not clock+90<=deadline<=clock+86400:raise Refusal('invalid_publication_authorization','Allow 90 seconds to 24 hours; the original handoff stays unchanged.',400)
            if latest and latest['state']=='authorized' and latest['deadline']>clock and not latest['consumed']:raise Refusal('authorization_active','Use or revoke the existing authorization first.')
            if len(history)>=8 or sum(x.get('action')==action for x in entry.get('publication_attempts',[]))>=3:raise Refusal('custody_budget_exhausted','Lifetime authorization or action limits are exhausted; no allowance is reset.')
            scope={'id':'publication-auth:'+sha(key.encode())[:24],'source':source,'action':action,'actor':actor.strip(),'reason':reason.strip(),'at':now(),'deadline':deadline,'parent_deadline':m['deadline'],'owner_config_digest':digest(pc),'state':'authorized','max_attempts':1,'consumed':0}
            history.append(scope)
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=?',(encoded(u),now(),r['id']))
        result={'ok':True,'run_id':r['id'],'source':source,'authorization':scope,'native_dispatch':False,'original_handoff_unchanged':True}
        app.store.event(db,'card_publication.'+operation,result,key);return result
    return app.store.mutation(key,p,apply)


def operate(app,p,key):
    action=p.get('action');source=p.get('source')
    if action in {'authorize_publication','revoke_publication'}:return publication_authorization(app,p,key)
    if action not in {'check','create','stage','send'} or not isinstance(source,dict):raise Refusal('invalid_custody_action','Choose an exact design and check, create, stage or send it.',400)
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
        if action!='check':
            from .queue_control import require_admission
            require_admission(db,m['illustration_run'],source['id'])
            from .lineage import require_current
            require_current(app,db,{'kind':'record',**source});require_current(app,db,{'kind':'record',**m['record']})
            required='ready' if action=='create' else 'origin_verified'
            if entry['state']!=required or clock-entry.get('checked_at',0)>60:raise Refusal('fresh_check_required','Check the exact native origin before writing; unresolved writes require readback.')
            attempts=entry['attempts'] if action=='create' else entry.setdefault('publication_attempts',[])
            scope=None
            if action in {'stage','send'} and entry.get('publication_authorizations'):
                scope=entry['publication_authorizations'][-1]
                if scope['state']!='authorized' or scope['action']!=action or scope['deadline']<=clock or scope['consumed']>=scope['max_attempts']:raise Refusal('publication_authorization_exhausted','The selected publication authorization is revoked, expired, consumed or for another action.')
                if scope['deadline']-clock<card_owner.LEASE_SECONDS:raise Refusal('publication_reserve_insufficient','The selected scope cannot fit the existing execution lease and readback reserve.')
            if sum(1 for x in attempts if x.get('action','create')==action)>=3 or (scope is None and clock>=m['deadline']):raise Refusal('custody_budget_exhausted','The saved action allowance or handoff deadline is exhausted.')
            if action in {'stage','send'}:
                pc=publication_configuration(app,action)
                if scope and (scope['source']!=source or scope['owner_config_digest']!=digest(pc)):raise Refusal('publication_owner_changed','The authorized design or publication route changed.')
                prior=entry.get('publication_config')
                if prior is not None and prior!=pc:raise Refusal('publication_owner_changed','The publication route changed since this design was admitted.')
                pub=(entry.get('receipt') or {}).get('publication',{})
                if action=='stage' and pub.get('state')!='not_staged':raise Refusal('publication_state_changed','Only a verified unstaged design can be staged; inspect its existing event.')
                if action=='send' and (pub.get('state')!='pending' or pub.get('precedingUnacknowledged')!=0 or not pub.get('eventId') or not pub.get('eventDigest')):raise Refusal('publication_order_held','Selected delivery requires its pending exact event and no earlier unacknowledged origin events.')
                entry['publication_config']=pc
                c={**c,'publication_selection':{k:pub.get(k) for k in ('eventId','eventDigest')}}
            if scope:scope['consumed']+=1
            attempts.append({'request_key':key,'action':action,'at':now(),'state':'intent_recorded',**({'authorization_id':scope['id']} if scope else {})})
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
        elif action!='check':entry['checked_at']=0
        if action=='create':entry['attempts'][-1].update(state='uncertain' if failure else state)
        elif action in {'stage','send'}:entry['publication_attempts'][-1].update(state='uncertain' if failure else report['publication']['state'])
        if report and report['exists']:
            qid=admitted['manifest']['illustration_run']+':'+source['id'];row=db.execute('SELECT body FROM queue WHERE id=?',(qid,)).fetchone()
            body=json.loads(row[0]);body['custody_receipt']={**report,'handoff':rid,'observed_at':entry['observed_at']}
            db.execute('UPDATE queue SET body=?,version=version+1,updated_at=? WHERE id=?',(encoded(body),now(),qid))
        db.execute('UPDATE units SET result=?,updated_at=? WHERE run_id=?',(encoded(u),now(),rid))
        result={'ok':failure is None,'run_id':rid,'source':source,'action':action,**{k:entry[k] for k in ('state','receipt','error','observed_at','elapsed_seconds')}}
        app.store.event(db,'card_custody.result',result,key);return result
    return app.store.mutation(key,p,finish)
