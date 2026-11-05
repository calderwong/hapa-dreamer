"""Read-only native Hell Week designs, explicit six-field adaptation and provenance."""
import os
from pathlib import Path
import re
from .store import Refusal, digest, encoded, now
from .sources import read_json, evidence
from .service import required_text

SOURCE='builder-cards'
ADAPTER='hapa.dreamer.thor-six-fields.v1'
CANDIDATE='hapa.dreamer.native-card-candidate.v1'
DESIGN='hapa.dreamer.native-card-design.v1'
RUN=re.compile(r'hw-[a-f0-9-]{36}')


def config(sources):
    c=sources.config.get(SOURCE,{})
    if c.get('kind')!='builder_cards':raise Refusal('native_cards_unconfigured','Builder’s native Card source is not registered.',503)
    root=Path(c['path'])
    if not root.is_absolute() or root.resolve()!=root or not root.is_dir():raise Refusal('native_source_changed','Registered Builder controls are unavailable or redirected.')
    return c,root


def read_file(path,limit=16*1024*1024):
    p=Path(path)
    if p.resolve()!=p:raise Refusal('native_source_redirected','The selected native record is redirected.')
    return read_json(p,limit)[:2]


def run(sources,rid):
    if not isinstance(rid,str) or not RUN.fullmatch(rid):raise Refusal('invalid_native_run','Select a native Builder run.',400)
    _,root=config(sources);r,sha=read_file(root/rid/'run.json')
    if r.get('id')!=rid or r.get('schema') not in {'hapa.builder-hell-week.v1','hapa.builder-hell-week.v2'}:raise Refusal('native_schema_changed','Unsupported native run; nothing was adapted.')
    return r,sha


def catalog(sources,after=''):
    _,root=config(sources);names=[]
    with os.scandir(root) as entries:
        for n,entry in enumerate(entries):
            if n>=1000:raise Refusal('native_catalog_limit','Native control directory exceeds this 1,000-entry catalog window; no runs were silently omitted.')
            if RUN.fullmatch(entry.name) and entry.name>after:names.append(entry.name)
    names.sort();items=[]
    for rid in names[:25]:
        try:
            r,_=run(sources,rid);items.append({'id':rid,'name':r.get('name',rid),'schema':r['schema'],'state':r.get('state'),'designs':r.get('totalCards',len(r.get('cards',[]))),'source_hash':r.get('sourceHash'),'updated_at':r.get('updatedAt'),'reviewed_import':bool(r.get('reviewedDesigns'))})
        except (Refusal,OSError,ValueError) as e:items.append({'id':rid,'name':rid,'state':'unavailable','error':str(e)})
    return {'items':items,'next_cursor':names[24] if len(names)>25 else None,'owner':'hapa-avatar-builder','scope':'Existing native controls; no worker or provider starts.'}


def selected(sources,rid,ordinal,*,_run=None,_plan=None):
    if type(ordinal) is not int or ordinal<0:raise Refusal('invalid_ordinal','Select a nonnegative native design ordinal.',400)
    c,root=config(sources);r,run_sha=_run or run(sources,rid)
    if r['schema'].endswith('.v1'):
        cards=r.get('cards',[])
        if ordinal>=len(cards):raise Refusal('native_design_pending','This native design is not saved yet.',404)
        card=cards[ordinal];plan,plan_sha=_plan or read_file(root/rid/'source.json')
        chunk=next((x for x in plan.get('chunks',[]) if x.get('id')==card.get('chunkId')),None)
        spans=chunk.get('spans',[]) if chunk else []
        source={'source_hash':r.get('sourceHash'),'plan_file_sha256':plan_sha,'plan_hash':r.get('planHash'),'spans':spans,'span_status':'native spans' if chunk else 'native chunk unavailable'}
    else:
        if ordinal>=r.get('totalCards',0):raise Refusal('native_design_pending','This native design is not saved yet.',404)
        storage,_=read_file(Path(c['storage_config']),16384)
        mount=Path(storage['mount']);directory=storage.get('directory','Hapa-Avatar-Builder/HellWeek')
        external=mount/directory
        if not mount.is_absolute() or external.resolve()!=external or not external.is_dir():raise Refusal('native_store_unavailable','Registered external Card records are unavailable; no local fallback.')
        marker,_=read_file(external/'store.json',16384)
        if marker.get('volumeUUID')!=storage.get('volumeUUID') or marker.get('storeId')!=storage.get('storeId','hapa-avatar-builder-hell-week-v1'):raise Refusal('native_store_changed','Native store marker does not match its registered configuration.')
        card,_=read_file(external/'runs-v2'/rid/'cards'/(str(ordinal).zfill(12)+'.json'),256*1024)
        source={'source_hash':r.get('sourceHash'),'plan_hash':r.get('planHash'),'spans':card.get('sourceSpans',[]),'span_status':'native spans','related_source_count':card.get('relatedSourceCount',0),'occurrence_index':'hapa-builder-hell-week://'+rid+'/occurrences/'+str(card.get('id'))}
    if not isinstance(card.get('design'),dict) or not isinstance(card.get('id'),str):raise Refusal('native_schema_changed','Native design is incomplete or unsupported.')
    # Preserve the complete structured owner output, including unknown fields.
    # Image bytes, source documents and provider bodies remain with their owner.
    raw={'owner':'hapa-avatar-builder','native_schema':r['schema'],'run_id':rid,'card_id':card['id'],'chunk_id':card.get('chunkId'),'origin_call_id':card.get('originCallId'),'design':card['design'],'source':source,'models':r.get('config'), 'avatar_lineage':r.get('avatars',[])}
    if len(encoded(raw).encode())>128*1024:raise Refusal('native_design_limit','Selected design and evidence exceed 128 KiB; no field was truncated.')
    d=card['design'];abilities=[{'name':s.get('name',''),'purpose':s.get('purpose',''),'trigger':s.get('trigger',''),'effect':s.get('effect',s.get('description','')),'limits':s.get('limits',''),'implementation_status':s.get('implementation_status','')} for s in d.get('skills',[]) if isinstance(s,dict)]
    draft={'name':d.get('title',''),'description':d.get('summary',''),'flavor_text':d.get('flavor_text',''),'abilities':abilities,'parameters':d.get('parameters',[]),'no_parameters_reason':d.get('no_parameters_reason',''),'image_prompt':d.get('image_prompt','')}
    missing=[k for k in ('name','description','flavor_text','image_prompt') if not draft[k]]
    if not draft['parameters'] and not draft['no_parameters_reason']:missing.append('parameters or explicit no-parameters reason')
    for i,a in enumerate(abilities):missing.extend('ability '+str(i+1)+' / '+k for k,v in a.items() if not v)
    return {'owner':'hapa-avatar-builder','run_id':rid,'ordinal':ordinal,'card_id':card['id'],'revision':digest(raw),'raw':raw,'draft':draft,'missing_fields':missing,'existing_design':card.get('reviewedDesign',{}).get('source') if card.get('reviewedDesign',{}).get('sourceOwner')=='hapa-dreamer' else None,'state':'needs_design_review','native_state':card.get('state'),'native_registration':card.get('registration'),'artwork':card.get('image'),'artwork_revision':digest(card.get('image')), 'observation':{'at':now(),'control_file_sha256':run_sha,'basis':'Exact saved owner fields; not independent factual validation or a live process check.'}}


def designs(sources,rid,after=0,limit=12):
    if type(limit) is not int or not 1<=limit<=12:raise Refusal('invalid_limit','Use a design page of 1–12 items.',400)
    if type(after) is not int or after<0:raise Refusal('invalid_ordinal','Use a nonnegative page offset.',400)
    snapshot=run(sources,rid);r=snapshot[0];plan=None
    if r['schema'].endswith('.v1') and r.get('cards'):
        _,root=config(sources);plan=read_file(root/rid/'source.json')
    count=len(r.get('cards',[])) if r['schema'].endswith('.v1') else r.get('totalCards',0);items=[]
    for ordinal in range(after,min(after+limit,count)):
        try:
            d=selected(sources,rid,ordinal,_run=snapshot,_plan=plan);items.append({k:d[k] for k in ('ordinal','card_id','revision','state','native_state','missing_fields','existing_design','artwork','artwork_revision')}|{'title':d['draft']['name'],'models':d['raw']['models'],'native_registration':d['native_registration']})
        except (Refusal,OSError,ValueError) as e:items.append({'ordinal':ordinal,'title':'Unavailable native design','error':str(e)})
    return {'run_id':rid,'name':r.get('name',rid),'items':items,'saved_designs':count,'next_offset':after+limit if after+limit<count else None}


def pin(app,p,key):
    d=selected(app.sources,p.get('run_id'),p.get('ordinal'))
    if d['existing_design']:raise Refusal('already_reviewed_design','This native import already references an exact Dreamer design. Reuse that edition instead of creating a duplicate candidate.')
    author=required_text(p,'author',200)
    if d['revision']!=p.get('revision'):raise Refusal('native_design_changed','The native output changed. Inspect its new revision before pinning.')
    c,_=config(app.sources)
    ev=evidence(SOURCE,d['run_id']+':'+d['card_id'],d['draft']['name'],'native_card',{'title':d['draft']['name'],'models':d['raw']['models'],'native_registration':d['native_registration'],'summary':d['draft']['description'],'scope':'Unreviewed native model output, not verified source facts.'},
        {'kind':'native_card','path':c['path'],'run_id':d['run_id'],'ordinal':d['ordinal'],'native_revision':d['revision'],'raw':d['raw'],'adapter':ADAPTER},truth='native_model_output')
    rid='record:'+digest([ADAPTER,d['run_id'],d['card_id'],d['revision']])[:24]
    def save(db):
        if db.execute('SELECT 1 FROM records WHERE id=?',(rid,)).fetchone():return {'ok':True,'id':rid,'revision':1,'reused':True}
        db.execute('INSERT OR IGNORE INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(encoded(ev[k]) if k=='locator' else ev[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']))
        body={'schema':CANDIDATE,'adapter':ADAPTER,'author':author,'native_revision':d['revision'],'run_id':d['run_id'],'ordinal':d['ordinal'],'card_id':d['card_id'],'draft':d['draft'],'missing_fields':d['missing_fields'],'state':'needs_design_review'}
        return app.save_record({'id':rid,'kind':'card_candidate','title':d['draft']['name'],'models':d['raw']['models'],'native_registration':d['native_registration'] or 'Native Card candidate','body':body,'source_refs':[ev['id']]},key+':candidate',_db=db)
    return app.store.mutation(key,p,save)


def review(app,p,key):
    author=required_text(p,'author',200);reason=required_text(p,'reason',4000)
    candidate=app.record(p.get('candidate_id'),p.get('candidate_revision'))
    if candidate['kind']!='card_candidate' or candidate['body'].get('schema')!=CANDIDATE:raise Refusal('candidate_required','Select an exact native Card candidate.',400)
    b=candidate['body'];current=selected(app.sources,b['run_id'],b['ordinal'])
    if current['revision']!=b['native_revision']:raise Refusal('native_design_changed','The native design changed. Pin a new candidate; this historical candidate remains readable.')
    body=p.get('design')
    if not isinstance(body,dict):raise Refusal('design_required','Complete the six-field design.',400)
    if current['raw']['design'].get('skills') and not body.get('abilities') and not p.get('omitted_skills_reason'):raise Refusal('omitted_skills_reason','Explain why the native skills were omitted.',400)
    rid='record:'+digest([ADAPTER,b['run_id'],b['card_id']])[:24]
    def save(db):
        app.permitted_record(db,candidate['id'],candidate['revision'])
        projection={'adapter':ADAPTER,'owner':'hapa-avatar-builder','candidate':{k:candidate[k] for k in ('id','revision','digest')},'source_revision':b['native_revision'],'evidence_id':candidate['source_refs'][0],'review_reason':reason,'omitted_skills_reason':p.get('omitted_skills_reason')}
        out=app.save_record({'id':rid,'expected_revision':p.get('expected_revision',0),'kind':'card_design','title':body.get('name'),'body':{**body,'schema':DESIGN,'actor':author,'concept_id':'native.'+digest([b['run_id'],b['card_id']])[:32],'native_projection':projection},'source_refs':candidate['source_refs']},key+':design',_db=db)
        app.store.event(db,'native_card.reviewed',{'candidate_id':candidate['id'],'design':out,'author':author,'reason':reason},key)
        return out
    return app.store.mutation(key,p,save)


def candidate_detail(app,r):
    if r['kind']!='card_candidate':return r
    ev=app.evidence_detail(r['source_refs'][0]);r['native_output']=ev['locator']['raw']
    rid='record:'+digest([ADAPTER,r['body']['run_id'],r['body']['card_id']])[:24]
    with app.store.connect() as db:
        row=db.execute('SELECT revision FROM heads WHERE id=?',(rid,)).fetchone()
    r['reviewed_design']={'id':rid,'revision':row[0]} if row else None
    return r


def inspect(app,rid,ordinal):
    """Read native output and reconnect any exact, already-completed local review."""
    d=selected(app.sources,rid,ordinal)
    reviewed='record:'+digest([ADAPTER,d['run_id'],d['card_id']])[:24]
    with app.store.connect() as db:
        row=db.execute('SELECT r.id,r.revision,r.digest,r.body FROM records r JOIN heads h ON h.id=r.id AND h.revision=r.revision WHERE r.id=?',(reviewed,)).fetchone()
        if row:
            import json
            body=json.loads(row['body'])
            if body.get('native_projection',{}).get('source_revision')==d['revision']:
                app.permitted_record(db,row['id'],row['revision'])
                d['existing_design']={k:row[k] for k in ('id','revision','digest')}
    return d
