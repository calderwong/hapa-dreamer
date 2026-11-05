"""Evidence-bound ecosystem projection; no native writes or name-only joins."""
import json
from datetime import datetime,timezone
from .store import Refusal,digest
from .service import unpack,required_text

DIMENSIONS=('declaration','source','documentation','fixture','deployment','runtime','work','acceptance')


def identity(ev):
    return 'entity:'+digest([ev['source_id'],ev['native_id']])[:32]


def observation(ev):
    body=json.loads(ev['excerpt'])
    def cell(dimension,state,value,meaning):
        return {'dimension':dimension,'state':state,'value':value,'meaning':meaning,'evidence_id':ev['id'],
                'source_observed_at':None if state=='unknown' else body.get('runtime_observed_at') if dimension=='runtime' else ev['source_time'],
                'read_by_dreamer_at':ev['observed_at'],'freshness':'historical observation; not revalidated by opening this view'}
    cells=[cell('declaration','declared' if body.get('intention') else 'unknown',body.get('intention'),
                'Selected native status declarations; not inferred goals or demonstrated capability.'),
           cell('source','source_observed' if body.get('exists') is True else 'unknown' if body.get('exists') is None else 'reported_missing',
                {k:body.get(k) for k in ['owner_root','exists','source_revision','git_state','root_kind']},'Dated root inspection; neither deployment nor an accepted outcome.'),
           cell('documentation','structural_observation' if body.get('documentation_score') is not None else 'unknown',
                {'score':body.get('documentation_score'),'definition':body.get('score_meaning')},'Structural coverage does not establish correctness or utility.'),
           cell('runtime','unknown' if body.get('runtime_observation') in (None,'not-probed','unknown') else 'reported_observation',
                body.get('runtime_observation'),'Native observation at its own time; no current process/reachability probe.')]
    for dimension in ('fixture','deployment','work','acceptance'):
        cells.append(cell(dimension,'unknown',None,'No qualified entity-specific '+dimension+' evidence in this selected adapter.'))
    return {'entity_id':identity(ev),'title':ev['title'],'owner_root':body.get('owner_root'),'evidence_id':ev['id'],
            'source_id':ev['source_id'],'native_id':ev['native_id'],'source_revision':ev['revision'],'cells':cells}


def selected(app):
    with app.store.connect() as db:
        sources=[unpack(r) for r in db.execute('SELECT * FROM sources ORDER BY id')]
        current={ref for s in sources for ref in s['body'].get('record_ids',[])}
        rows=db.execute("SELECT rowid,* FROM evidence WHERE kind='capability' AND restricted=0 ORDER BY rowid LIMIT 4001").fetchall()
        if len(rows)>4000:raise Refusal('truth_scope_limit','Select a smaller retained capability scope before this projection.')
        evidence=[unpack(r) for r in rows if r['id'] in current]
    return sources,evidence


def registry(app):
    with app.store.connect() as db:snapshots={r['id']:unpack(r) for r in db.execute('SELECT * FROM sources')}
    routes=[('repository-observatory','Repository Observatory','adapt','Dated exact-root observations; structural scores and runtime dimensions stay separate.'),
            ('productivity-metrics','Productivity Metrics','adapt','Historical aggregate counts with original definitions; not comparable to checkout counts or useful-completion percentages.'),
            ('honest-discovery','Honest Discovery','reuse_contract','Saved discovery contract/document, not a new live node census.'),
            ('turns-ledger','Hapa Turns Ledger','reuse','Captured source messages and reading editions retain separate counting rules.'),
            ('turns-library','Hapa Volume Library','reuse','Provisional synthesis with frozen packets and current native withholds.'),
            ('photos-stills','Raw Library stills','adapt','Owner receipt: committed index coverage, holds and protection retain separate meanings.'),
            ('photos-video','Raw Library videos','adapt','Owner receipt retains expired deadline and scope exclusions; no execution renewal.')]
    rows=[]
    for sid,label,action,meaning in routes:
        s=snapshots.get(sid);refs=s['body'].get('record_ids',[]) if s else []
        rows.append({'source_id':sid,'label':label,'adoption':action if s else 'unavailable','snapshot_status':s['status'] if s else 'unavailable',
                     'watermark':s['watermark'] if s else None,'read_by_dreamer_at':s['observed_at'] if s else None,
                     'meaning':meaning,'evidence_ids':refs[:3],'evidence_count':len(refs),
                     'source_time':(s['body'].get('observed_at') or s['body'].get('generated_at') or (s['body'].get('edition') or {}).get('created_at')) if s else None,
                     'freshness':'saved observation; inspect original time and method; no universal expiry rule'} )
    boards=[s for s in snapshots.values() if s['kind']=='board']
    rows.append({'source_id':'overwatch-selected-boards','label':'Overwatch work views','adoption':'adapt','snapshot_status':'partial' if boards else 'unavailable',
                 'meaning':'Selected exact project event prefixes. Work state is not runtime or user acceptance. No entity join by display name.',
                 'boards':[{'id':s['id'],'watermark':s['watermark'],'status':s['status'],'source_time':s['body'].get('last_event_at')} for s in boards]})
    rows.extend([{'source_id':'quest-keeper','label':'Quest Keeper fleet assessment','adoption':'unavailable','snapshot_status':'unavailable','meaning':'No qualified Dreamer reader for its fleet assessment; selected Overwatch logs do not replace it.'},
                 {'source_id':'graphify-graph','label':'Graphify graph','adoption':'unavailable','snapshot_status':'unavailable','meaning':'Its selected board is readable; its graph and live service have not been integrated or probed.'}])
    return {'items':rows,'authority':'Dreamer maintains this projection; native owners retain their records.',
            'comparison':'July registry app counts, October repository roots and September map rows use different scope and methods; they are not evidence of growth or contradiction by themselves.',
            'global_completion':None,'global_completion_reason':'No common stable denominator or comparable accepted units has been established.'}


def catalog(app,query='',after=0,limit=24,watermark=None):
    if len(query)>300 or after<0 or not 1<=limit<=50:raise Refusal('query_limit','Invalid Truth page bounds.',400)
    sources,rows=selected(app);status={s['id']:s['status'] for s in sources};groups={}
    current=digest([[s['id'],s['watermark'],s['status']] for s in sources if s['kind']=='repository_audit'])
    if watermark is not None and watermark!=current:raise Refusal('truth_scope_changed','Truth sources changed while paging. Start a new search.')
    for e in rows:groups.setdefault(e['title'].casefold(),[]).append(e)
    matches=[e for e in rows if e['rowid']>after and query.casefold() in (e['title']+' '+json.loads(e['excerpt']).get('owner_root','')).casefold()]
    items=[]
    for e in matches[:limit]:
        item=observation(e);item['rowid']=e['rowid'];item['snapshot_status']=status[e['source_id']]
        item['same_name_observations']=[{'entity_id':identity(other),'owner_root':json.loads(other['excerpt']).get('owner_root')} for other in groups[e['title'].casefold()] if other['id']!=e['id']]
        item['identity_status']='unresolved_same_name' if item['same_name_observations'] else 'source_bound_observation'
        items.append(item)
    return {'items':items,'next_cursor':items[-1]['rowid'] if len(matches)>limit else None,'scope_count':len(rows),'watermark':current,
            'count_meaning':'selected source-bound root observations, not deduplicated capabilities',
            'identity_rule':'exact native source + native ID; equal names never merge records',
            'watermarks':{s['id']:s['watermark'] for s in sources if s['kind']=='repository_audit'}}



def maintenance(source):
    if not source:return {'status':'unavailable','watermark':None,'last_checked_at':None,'content_change_observed_at':None,'stale_age_seconds':None}
    body=source['body'];m=body.get('maintenance',{});since=m.get('stale_since') or body.get('failed_refresh_at');age=None
    if source['status']=='stale' and since:
        try:age=max(0,int((datetime.now(timezone.utc)-datetime.fromisoformat(since.replace('Z','+00:00'))).total_seconds()))
        except (ValueError,TypeError):pass
    return {'status':source['status'],'watermark':source['watermark'],'last_checked_at':m.get('last_checked_at') or source['observed_at'],
            'last_good_read_at':m.get('last_good_read_at'),'content_change_observed_at':m.get('content_change_observed_at'),
            'stale_since':since if source['status']=='stale' else None,'stale_age_seconds':age,'last_error':body.get('last_error'),
            'meaning':'Poll time is not content-change time. Legacy change times remain unknown; stale age starts at the recorded failed check, not the last known source edit.'}


def compare_observations(selected,current,reviews):
    current_cells={c['dimension']:c for c in current['cells']} if current else {}
    rows=[]
    for cell in selected['cells']:
        latest=current_cells.get(cell['dimension']);relevant=[r for r in reviews if r['body']['dimension']==cell['dimension']]
        applied=[r for r in relevant if current and r['body']['evidence_id']==current['evidence_id']]
        rows.append({'dimension':cell['dimension'],'as_observed':cell,'latest_observed':latest,
            'changed':None if latest is None else (cell['state'],cell['value'])!=(latest['state'],latest['value']),
            'current_overlays':[{**r['body'],'id':r['id'],'revision':r['revision'],'at':r['at']} for r in applied],
            'earlier_review_refs':[{'id':r['id'],'revision':r['revision']} for r in relevant if r not in applied],
            'resolution':'unresolved_owner_review' if any(r['body']['disposition'] in {'challenge','proposed_correction'} for r in relevant) else 'no_open_challenge_recorded'})
    return {'selected_evidence_id':selected['evidence_id'],'current_evidence_id':current['evidence_id'] if current else None,'cells':rows,
            'rule':'Current corrected view means latest published observation plus attributed correction proposals. No automatic winner, owner adoption, continuous monitoring or global progress score.'}


def detail(app,evidence_id):
    ev=app.evidence_detail(evidence_id)
    if ev['kind']!='capability':raise Refusal('invalid_truth_source','Choose an exact repository observation.',400)
    result=observation(ev)
    with app.store.connect() as db:
        source=unpack(db.execute('SELECT * FROM sources WHERE id=?',(ev['source_id'],)).fetchone())
        published=set(source['body'].get('record_ids',[])) if source else set()
        editions=[unpack(r) for r in db.execute('SELECT * FROM evidence WHERE source_id=? AND native_id=? AND kind=? ORDER BY rowid DESC LIMIT 51',(ev['source_id'],ev['native_id'],'capability'))]
        if len(editions)>50:raise Refusal('truth_scope_limit','Native observation history exceeds this bounded reader.')
        reviews=db.execute("SELECT r.* FROM records r JOIN heads h ON r.id=h.id AND r.revision=h.revision WHERE r.kind='truth_review' AND json_extract(r.body,'$.entity_id')=? ORDER BY r.at DESC LIMIT 51",(result['entity_id'],)).fetchall()
        if len(reviews)>50:raise Refusal('truth_scope_limit','Review history exceeds this bounded reader.')
        current_ev=next((e for e in editions if e['id'] in published),None)
        current=None
        if current_ev:
            try:app.check_evidence(current_ev);current=observation(current_ev)
            except (Refusal,OSError):pass
        overlays=[]
        for row in reviews:
            r=unpack(row)
            try:app.permitted_record(db,r['id'],r['revision'])
            except (Refusal,OSError):continue
            r['applicability']='selected_observation' if r['body']['evidence_id']==evidence_id else 'another_observation_requires_review'
            overlays.append(r)
        receipts=[]
        for e in db.execute("SELECT seq,at,type,payload FROM events WHERE type IN ('source.snapshot','source.refresh_failed') AND json_extract(payload,'$.source')=? ORDER BY seq DESC LIMIT 50",(ev['source_id'],)):
            receipts.append({'seq':e['seq'],'at':e['at'],'type':e['type'],**json.loads(e['payload'])})
    result.update(observations=[{'evidence_id':e['id'],'source_time':e['source_time'],'read_by_dreamer_at':e['observed_at'],'revision':e['revision']} for e in editions if not e['restricted']],
                  maintenance=maintenance(source),refresh_receipts=receipts,receipt_scope='Latest 50 source refresh receipts; not an exhaustive history.',
                  comparison=compare_observations(result,current,overlays),current_observation=current,
                  reviews=overlays,view='as observed, with separate attributed review overlays',
                  correction_rule='No overlay replaces native facts, implies owner adoption or silently becomes user acceptance.')
    return result


def validate_review(app,db,body,refs):
    for field in ['entity_id','evidence_id','dimension','disposition','text','reason','author']:
        required_text(body,field,12000 if field in ('text','reason') else 200)
    if body['dimension'] not in DIMENSIONS or body['disposition'] not in ('challenge','proposed_correction','context'):
        raise Refusal('invalid_truth_review','Use an explicit Truth dimension and review disposition.',400)
    if body['evidence_id'] not in refs:raise Refusal('evidence_required','Include the exact reviewed observation among the citations.',400)
    e=unpack(db.execute('SELECT * FROM evidence WHERE id=?',(body['evidence_id'],)).fetchone())
    if not e or e['kind']!='capability' or body['entity_id']!=identity(e):raise Refusal('identity_mismatch','Review must bind to the exact source entity, never a name.',400)
    body['authority']='authored Dreamer overlay; not owner adoption or human acceptance'
    body['attribution']='declared author label; not authenticated identity proof'
