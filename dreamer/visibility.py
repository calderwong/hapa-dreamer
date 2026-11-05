"""Explain exclusions without returning the withheld payload. GETs stay passive."""
import json
from pathlib import Path
from .library import policy, bounded
from .service import unpack
from .store import Refusal, digest, now

RULES=[
 {'id':'exact_flagged_fragment','owner':'Dreamer semantic reader','applies_to':'Exact copied native labels/summaries within semantic fields','behavior':'Replace only identifiable copies of the flagged text with a visible notice. Topics, Bodies and Libraries are not hidden because they link to a flag. Field notices retain exact source reference and reason; this is not a general secret scanner.','route':'dreamer/semantic.py:mask'},
 {'id':'native_interpretation_policy','owner':'Hapa Turns Ledger','applies_to':'Flagged first-pass summaries','behavior':'Owner-file flags with recorded reasons; originals remain with Ledger.','route':'dreamer/library.py:policy'},
 {'id':'volume_dependency_guard','owner':'Dreamer reader policy','applies_to':'Volume text citing a flagged interpretation','behavior':'The current reader withholds the entire derived Volume. This is conservative Dreamer behavior, not an additional human decision or proof that every sentence is sensitive.','route':'dreamer/library.py:read'},
 {'id':'explicit_evidence_restriction','owner':'Dreamer control store','applies_to':'Evidence marked restricted','behavior':'Content excluded; legacy boolean has no reason/actor/time fields. Missing attribution is reported, not invented.','route':'dreamer/service.py:check_evidence'},
 {'id':'inherited_record_guard','owner':'Dreamer reader policy','applies_to':'Authored record editions, Card sets and runs citing inaccessible evidence or members','behavior':'Derived body is withheld through pinned lineage. Source failure and actual restriction are reported separately.','route':'dreamer/service.py:permitted_record'},
 {'id':'current_snapshot_selection','owner':'Dreamer display selection','applies_to':'Older saved observations','behavior':'Search normally shows current snapshot members and pinned citations; historical observations remain ID-addressable. This is selection, not a privacy restriction.','route':'dreamer/service.py:evidence'},
 {'id':'bounded_delivery','owner':'Dreamer display selection','applies_to':'Pages, excerpts and context packets','behavior':'Filters, page boundaries, truncation and budget omissions must report their scope/cursor. They do not delete source content.','route':'docs/CONTEXT.md'},
 {'id':'source_integrity_guard','owner':'Dreamer reader policy','applies_to':'Changed, unavailable or oversized native sources','behavior':'A refused expansion is unavailable evidence, not a new privacy judgment. Saved originals and native custody are preserved.','route':'dreamer/reading.py:expand'}
]


def reason(error):
    code=error.code if isinstance(error,Refusal) else 'source_unavailable'
    return {'code':code,'category':'restriction' if code=='source_restricted' else 'unavailable',
            'reason':error.message if isinstance(error,Refusal) else 'The registered source or control could not be read; no unrestricted fallback was used.'}


def replay(app,key,payload):
    if not isinstance(key,str) or not 8<=len(key)<=200:raise Refusal('request_key_required','Use a stable request key of 8–200 characters.',400)
    with app.store.connect() as db:old=db.execute('SELECT input_digest,response FROM requests WHERE id=?',(key,)).fetchone()
    if old:
        if old['input_digest']!=digest(payload):raise Refusal('request_key_conflict','That request key belongs to different content.')
        return json.loads(old['response'])


def snapshot(app):
    policies=[];policy_errors=[];entries=[]
    for sid,cfg in app.sources.config.items():
        if cfg.get('kind')!='volume_campaign':continue
        try:
            flags,sha=policy(cfg)
            if len(flags)>1000:raise Refusal('source_limit','More than 1,000 policy entries; owner inspection required.')
            if any(not isinstance(k,str) or len(k)>300 or not isinstance(v,str) or len(v)>2000 for k,v in flags.items()):
                raise Refusal('source_schema_changed','Policy reasons exceed the declared audit contract.')
            p=Path(cfg['withholds_path']).resolve(strict=True)
            policies.append({'source_id':sid,'owner':cfg.get('owner','unknown'),'path':str(p),'sha256':sha,'entries':len(flags),
                'file_modified_at':p.stat().st_mtime,'timestamp_basis':'filesystem modification, not restriction decision time',
                'actor':'Not recorded in this policy file; reasons attribute claims to an author, without a verified identity.',
                'review_route':'Inspect the exact owner policy and original reference. A review does not automatically lift its rule.'})
            entries.extend({'id':sid+':'+ref,'source_id':sid,'native_ref':ref,'reason':text,'rule':'native_interpretation_policy',
                'authority':'existing native policy; not a new Dreamer restriction','decision_time':None,'actor':None} for ref,text in sorted(flags.items()))
        except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:policy_errors.append({'source_id':sid,**reason(exc)})
    affected=[];partial_displays=[];evstate={};recordstate={}
    with app.store.connect() as db:
        totals={t:db.execute('SELECT count(*) FROM '+t).fetchone()[0] for t in ['evidence','records','queue','runs']}
        evs=db.execute('SELECT * FROM evidence ORDER BY rowid LIMIT 4000').fetchall()
        for raw in evs:
            ev=unpack(raw);problem=None
            try:
                checked=app.check_evidence(ev)
                notices=(checked or {}).get('visibility',{}).get('masked_fragments',[])
                if notices:partial_displays.append({'id':ev['id'],'native_ref':ev['native_id'],'source_id':ev['source_id'],'kind':ev['kind'],'masked_fragments':notices,'whole_output_hidden':False})
            except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:problem=reason(exc)
            evstate[ev['id']]=problem
            if problem:affected.append({'id':ev['id'],'kind':'evidence','source_id':ev['source_id'],'native_ref':ev['native_id'],
                'rule':'explicit_evidence_restriction' if ev['restricted'] else 'volume_dependency_guard' if ev['kind']=='library_volume' else 'source_integrity_guard',
                'actor':None,'decision_time':None,'attribution_gap':'Legacy restriction metadata is absent.' if ev['restricted'] else 'Dreamer enforces the current native source/reader rule.',**problem})
        records=db.execute("SELECT r.id,r.revision,r.kind,r.source_refs,json_extract(r.body,'$.members') AS members,json_extract(r.body,'$.objectives') AS objectives,json_extract(r.body,'$.target_evidence') AS target_evidence,h.revision AS head FROM records r LEFT JOIN heads h ON h.id=r.id ORDER BY r.rowid LIMIT 1000").fetchall()
        bypair={(r['id'],r['revision']):r for r in records}
        def inspect(pair,seen=None):
            if pair in recordstate:return recordstate[pair]
            seen=set() if seen is None else seen
            if pair in seen or len(seen)>=1000:return [{'id':pair[0],'revision':pair[1],'category':'unavailable','code':'lineage_limit','reason':'Lineage could not be completely inspected.'}]
            seen.add(pair);row=bypair.get(pair)
            if row is None:return [{'id':pair[0],'revision':pair[1],'category':'unavailable','code':'outside_audit_scope','reason':'Referenced edition is outside this bounded audit.'}]
            causes=[]
            for ref in json.loads(row['source_refs'])+json.loads(row['target_evidence'] or '[]'):
                issue=evstate.get(ref) if ref in evstate else {'category':'unavailable','code':'outside_audit_scope','reason':'Evidence is absent or outside this bounded audit.'}
                if issue:causes.append({'id':ref,**issue})
            members=json.loads(row['members'] or '[]')+(json.loads(row['objectives'] or '[]') if row['kind'] in {'history_review','board_proposal'} else [])
            for member in members:causes.extend(inspect((member['id'],member['revision']),seen.copy()))
            unique={digest(c):c for c in causes};recordstate[pair]=list(unique.values());return recordstate[pair]
        for r in records:
            causes=inspect((r['id'],r['revision']))
            if causes:affected.append({'id':r['id'],'revision':r['revision'],'kind':r['kind'],'current_head':r['revision']==r['head'],'rule':'inherited_record_guard',
                'category':'restriction' if any(c['category']=='restriction' for c in causes) else 'unavailable','reason':'Pinned source or member cannot be displayed.','causes':causes[:32],'omitted_causes':max(0,len(causes)-32)})
        queues=db.execute('SELECT id,run_id,body FROM queue ORDER BY rowid LIMIT 1000').fetchall()
        for q in queues:
            body=json.loads(q['body']);causes=inspect((body['id'],body['revision']))
            if causes:affected.append({'id':q['id'],'run_id':q['run_id'],'kind':'queue_item','rule':'inherited_record_guard','category':'restriction' if any(c['category']=='restriction' for c in causes) else 'unavailable','reason':'Frozen design has an inaccessible source.','causes':causes[:32],'omitted_causes':max(0,len(causes)-32)})
        runs=db.execute('SELECT id,manifest FROM runs ORDER BY rowid LIMIT 1000').fetchall()
        for r in runs:
            m=json.loads(r['manifest']);causes=[]
            if m.get('kind')=='illustration':causes=inspect((m['set_id'],m['set_revision']))
            elif m.get('kind') in {'knowledge_delivery','board_delivery','card_owner_delivery'}:
                causes=inspect((m['record']['id'],m['record']['revision']))
                try:
                    if m['kind']=='card_owner_delivery':
                        from .card_owner import permission,configuration,verify_files
                    elif m['kind']=='board_delivery':
                        from .board_delivery import permission,configuration,verify_files
                    else:
                        from .knowledge import permission,configuration,verify_files
                    permission(app,db,m);verify_files(m)
                    if configuration(app)!=m['owner_config']:raise Refusal('knowledge_owner_changed','Owner configuration changed since preparation.')
                except (Refusal,OSError,ValueError) as exc:
                    causes.append({'id':r['id'],**reason(exc)})
            elif m.get('kind')=='research':
                causes=inspect((m['brief']['id'],m['brief']['revision']))
                for unit in db.execute('SELECT result FROM units WHERE run_id=?',(r['id'],)):
                    result=json.loads(unit['result'])
                    for out in [result.get('accepted'),*result.get('checkpoints',[])]:
                        if out:
                            for ref in out['source_refs']:
                                issue=evstate.get(ref) if ref in evstate else {'category':'unavailable','code':'outside_audit_scope','reason':'Evidence is absent or outside this bounded audit.'}
                                if issue:causes.append({'id':ref,**issue})
                for sid,sha in m.get('source_config',{}).items():
                    if digest(app.sources.config.get(sid))!=sha:causes.append({'id':sid,'category':'unavailable','code':'source_route_changed','reason':'Registered source configuration differs from the frozen research policy.'})
            elif m.get('kind')=='media_review':
                from .media_review import permission
                try:permission(app,m,db,r['id'])
                except Refusal as exc:causes.append({'id':r['id'],**reason(exc)})
            elif m.get('kind')=='media_ingest':
                from .media_ingest import permission
                try:permission(app,m)
                except Refusal as exc:causes.append({'id':r['id'],**reason(exc)})
            elif m.get('kind')=='dream_cycle':
                from .cycle import permission,units
                try:permission(app,db,m,units(db,r['id']))
                except Refusal as exc:causes.append({'id':r['id'],**reason(exc)})
            elif m.get('kind')=='saved_evidence_review':
                for source in m['sources']:
                    for ref in source['body'].get('record_ids',[]):
                        if evstate.get(ref):causes.append({'id':ref,**evstate[ref]})
            if causes:affected.append({'id':r['id'],'kind':'run','rule':'inherited_record_guard','category':'restriction' if any(c['category']=='restriction' for c in causes) else 'unavailable','reason':'Run contains an inaccessible frozen source or Card set.','causes':causes[:32],'omitted_causes':max(0,len(causes)-32)})
        old=db.execute("SELECT at,payload FROM events WHERE type='visibility.observed' ORDER BY seq DESC LIMIT 1").fetchone()
        library_audit=library_status(db,policies)
    scanned={'evidence':len(evs),'records':len(records),'queue':len(queues),'runs':len(runs)}
    coverage={'totals':totals,'inspected':scanned,'complete_for_dreamer_store':totals==scanned,
        'native_catalog_impact':'See the native Library audit below. Policy entries and affected Volumes are separate counts.',
        'native_semantic_reader':'Available through Library. Selected pages and pinned summaries expose exact field notices; this audit checks saved pins, not every native semantic field.',
        'unknowns':['Restriction decision timestamps and verified author identities are absent from the native policy.','No claim to enumerate hidden content in unregistered apps, providers or native views.']}
    counts={'native_policy_entries':len(entries),'policy_read_errors':len(policy_errors),'restricted_outputs':sum(a['category']=='restriction' for a in affected),'unavailable_outputs':sum(a['category']=='unavailable' for a in affected),'affected_outputs':len(affected),'native_withheld_volumes':library_audit.get('withheld_total'),'native_catalog_entries_inspected':library_audit.get('scanned_total'),'partially_masked_pinned_outputs':len(partial_displays)}
    state={'policies':policies,'policy_entries':entries,'policy_errors':policy_errors,'affected':affected,'partial_displays':partial_displays,'counts':counts,'coverage':coverage,'library_audit':library_audit}
    watermark=digest(state);previous=json.loads(old['payload']) if old else None
    return bounded({'schema':'hapa.dreamer.visibility.v1','observed_at':now(),'watermark':watermark,**state,'rules':RULES,
        'last_recorded':{'at':old['at'],'watermark':previous['watermark'],'counts':previous['counts'],'changed':previous['watermark']!=watermark} if old else None,
        'history_scope':'Only explicit observations create history. Earlier changes and exact decision times are unknown.'},240*1024)


def observe(app,key):
    previous=replay(app,key,{'action':'observe_visibility'})
    if previous is not None:return previous
    view=snapshot(app)
    # No hidden source text/title/body is persisted in the visibility event.
    items={e['id']:digest(e) for e in view['policy_entries']}
    items.update({a['id']+':'+str(a.get('revision','')):digest(a) for a in view['affected']})
    items.update({'native-volume:'+a['edition_ref']:digest(a) for a in view['library_audit'].get('affected',[])})
    items.update({'partial:'+a['id']:digest(a) for a in view['partial_displays']})
    payload={'watermark':view['watermark'],'counts':view['counts'],'coverage':view['coverage'],'items':items,'policies':view['policies'],'policy_entries':view['policy_entries'],'affected':view['affected'],'partial_displays':view['partial_displays'],'policy_errors':view['policy_errors'],'library_audit':view['library_audit']}
    def save(db):
        old=db.execute("SELECT payload FROM events WHERE type='visibility.observed' ORDER BY seq DESC LIMIT 1").fetchone();prior=json.loads(old[0]) if old else None
        if prior and prior['watermark']==view['watermark']:return {'ok':True,'state':'unchanged','watermark':view['watermark'],'counts':view['counts']}
        before=prior['items'] if prior else {};payload['changes']={'baseline':prior is None,'added':sorted(set(items)-set(before)),'removed':sorted(set(before)-set(items)),'changed':sorted(k for k in set(items)&set(before) if items[k]!=before[k])}
        app.store.event(db,'visibility.observed',bounded(payload,240*1024),key)
        return {'ok':True,'state':'recorded','watermark':view['watermark'],'counts':view['counts'],'changes':payload['changes']}
    return app.store.mutation(key,{'action':'observe_visibility'},save)


def history(app,before=None,limit=10):
    if not 1<=limit<=20 or (before is not None and before<1):raise Refusal('query_limit','Invalid visibility history page.',400)
    with app.store.connect() as db:
        rows=db.execute("SELECT seq,at,payload,digest FROM events WHERE type='visibility.observed' AND (? IS NULL OR seq<?) ORDER BY seq DESC LIMIT ?",(before,before,limit+1)).fetchall()
    items=[]
    for row in rows[:limit]:
        body=json.loads(row['payload']);items.append({'seq':row['seq'],'at':row['at'],'event_digest':row['digest'],**{k:body[k] for k in ['watermark','counts','changes']}})
    return {'items':items,'next_before':rows[limit-1]['seq'] if len(rows)>limit else None,'scope':'append-only observed changes; baseline is not the time restrictions began'}


def history_detail(app,seq):
    with app.store.connect() as db:row=db.execute("SELECT seq,at,payload,digest FROM events WHERE type='visibility.observed' AND seq=?",(seq,)).fetchone()
    if not row:raise Refusal('not_found','Visibility observation is unavailable.',404)
    return {'seq':row['seq'],'at':row['at'],'event_digest':row['digest'],'observation':json.loads(row['payload']),'scope':'historical observed metadata; not current enforcement or a restriction decision timestamp'}


def library_status(db,policies):
    row=db.execute("SELECT seq,at,payload FROM events WHERE type='visibility.library_page' ORDER BY seq DESC LIMIT 1").fetchone()
    if not row:return {'state':'not_inspected','scope':'No native Library impact census has been recorded.'}
    p=json.loads(row['payload']);pages=db.execute("SELECT payload FROM events WHERE type='visibility.library_page' AND json_extract(payload,'$.audit_id')=? ORDER BY seq LIMIT 201",(p['audit_id'],)).fetchall()
    affected=[]
    for page in pages[:200]:affected.extend(json.loads(page[0])['excluded'])
    current=next((x['sha256'] for x in policies if x['source_id']==p['source_id']),None)
    return {**{k:p[k] for k in ['audit_id','source_id','watermark','policy_sha256','next_cursor','scanned_total','withheld_total']},'at':row['at'],
        'state':'policy_changed' if current!=p['policy_sha256'] else 'complete_for_frozen_catalog' if p['next_cursor'] is None else 'partial',
        'affected':affected,'affected_list_complete':len(pages)<=200,'scope':'Recorded bounded census of a frozen native catalog; later catalog growth requires a new audit. No native content or controls are changed.'}


def inspect_library(app,payload,key):
    from .library import catalog
    previous=replay(app,key,payload)
    if previous is not None:return previous
    source=payload.get('source_id','turns-library');restart=payload.get('restart',False)
    if not isinstance(source,str) or type(restart) is not bool:raise Refusal('invalid_input','Invalid Library audit selection.',400)
    with app.store.connect() as db:row=db.execute("SELECT seq,payload FROM events WHERE type='visibility.library_page' AND json_extract(payload,'$.source_id')=? ORDER BY seq DESC LIMIT 1",(source,)).fetchone()
    prior=json.loads(row['payload']) if row and not restart else None;expected=row['seq'] if row else None
    if prior and prior['next_cursor'] is None:raise Refusal('audit_complete','Frozen Library audit is complete. Start a new audit to inspect later changes.',409)
    after=prior['next_cursor'] if prior else 0
    page=catalog(app.sources,source,after=after,watermark=prior['watermark'] if prior else None,limit=200,audit=True)
    if prior and prior['policy_sha256']!=page['policy_sha256']:raise Refusal('policy_changed','Native policy changed. Preserve the earlier census and start a new audit.',409)
    audit_id=prior['audit_id'] if prior else 'visibility-library:'+digest([source,key,page['watermark'],page['policy_sha256']])[:24]
    item={'audit_id':audit_id,'source_id':source,'watermark':page['watermark'],'policy_sha256':page['policy_sha256'],'next_cursor':page['next_cursor'],
        'scanned_total':(prior['scanned_total'] if prior else 0)+page['scanned_entries'],'withheld_total':(prior['withheld_total'] if prior else 0)+page['visibility']['excluded_count'],
        'from_cursor':after,'excluded':page['visibility']['excluded'],'pages':(prior.get('pages',0) if prior else 0)+1}
    if item['pages']>200:raise Refusal('audit_limit','This census exceeds the admitted 200-page boundary; preserve progress and review scope.',413)
    def save(db):
        current=db.execute("SELECT seq FROM events WHERE type='visibility.library_page' AND json_extract(payload,'$.source_id')=? ORDER BY seq DESC LIMIT 1",(source,)).fetchone()
        if (current['seq'] if current else None)!=expected:raise Refusal('audit_advanced','Another observation advanced this audit. Reload its durable cursor.',409)
        app.store.event(db,'visibility.library_page',item,key)
        return {'ok':True,**item,'state':'complete_for_frozen_catalog' if item['next_cursor'] is None else 'partial'}
    return app.store.mutation(key,payload,save)
