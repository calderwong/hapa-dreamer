"""Observed-change impact, not silent replacement or a live-source census."""
import json
from collections import Counter
from .store import Refusal,digest,encoded,now

VERSION='hapa.dreamer.lineage-impact.v1'
MAX_GRAPH_BYTES=4*1024*1024


def identity(kind,ident,revision=None):
    if kind not in {'evidence','record','run','queue'} or not isinstance(ident,str) or not 1<=len(ident)<=240:
        raise Refusal('invalid_lineage_target','Select an exact evidence, record, run or queue identity.',400)
    if kind=='record' and (type(revision) is not int or revision<1):
        raise Refusal('invalid_lineage_target','Record targets require an exact positive revision.',400)
    return kind+'|'+ident+('|' + str(revision) if revision is not None else '')


def target(kind,ident,revision=None):
    return {'kind':kind,'id':ident,**({'revision':revision} if revision is not None else {})}


def bounded_rows(db,sql,limit):
    rows=[];size=0
    for row in db.execute(sql+' LIMIT ?', (limit+1,)):
        item=dict(row);size+=len(encoded(item).encode())
        if size>MAX_GRAPH_BYTES:raise Refusal('lineage_scope_limit','Selected dependency metadata exceeds the 4 MiB allowance.',413)
        rows.append(item)
    return rows[:limit],len(rows)>limit


def graph(app,db):
    """Project dependency metadata only. Native evidence bodies stay owner-held."""
    # Board receipt changes need exact text equality, not the text itself in
    # every graph node. Hash each bounded excerpt inside SQLite's row projection
    # instead of retaining thousands of task bodies in the metadata inventory.
    # Keep the original <12,000-character eligibility rule: truncated task
    # excerpts still cannot establish unchanged whole-task meaning.
    db.create_function('dreamer_lineage_digest',1,digest,deterministic=True)
    from .attribution import recorded_origin
    db.create_function('dreamer_native_origin',2,recorded_origin,deterministic=True)
    evs,ev_more=bounded_rows(db,"SELECT id,source_id,native_id,revision,kind,title,restricted,observed_at,source_time,dreamer_native_origin(locator,source_time) AS origin_digest,json_extract(locator,'$.citation_scope') AS citation_scope,json_extract(locator,'$.native_digest') AS native_digest,CASE WHEN kind='task' AND length(excerpt)<12000 THEN dreamer_lineage_digest(excerpt) END AS task_digest FROM evidence ORDER BY rowid",4000)
    records,record_more=bounded_rows(db,"SELECT r.id,r.revision,r.kind,r.title,r.source_refs,r.digest,r.at,h.revision AS head,json_extract(r.body,'$.members') AS members,json_extract(r.body,'$.objectives') AS objectives,json_extract(r.body,'$.targets') AS targets FROM records r JOIN heads h ON h.id=r.id ORDER BY r.rowid",1000)
    runs,run_more=bounded_rows(db,"SELECT id,status,updated_at,json_extract(manifest,'$.kind') AS kind,json_extract(manifest,'$.brief') AS brief,json_extract(manifest,'$.record') AS record,json_extract(manifest,'$.set_id') AS set_id,json_extract(manifest,'$.set_revision') AS set_revision,json_extract(manifest,'$.research_run') AS research_run,json_extract(manifest,'$.source_refs') AS source_refs,json_extract(manifest,'$.sources') AS sources,json_extract(manifest,'$.goals') AS goals,json_extract(manifest,'$.stages') AS stages FROM runs ORDER BY rowid",1000)
    queues,queue_more=bounded_rows(db,"SELECT id,run_id,version,state,json_extract(body,'$.id') AS record_id,json_extract(body,'$.revision') AS revision FROM queue ORDER BY rowid",1000)
    sources,source_more=bounded_rows(db,"SELECT id,status,watermark,observed_at,json_extract(body,'$.record_ids') AS record_ids,json_extract(body,'$.last_error') AS error FROM sources ORDER BY id",128)
    metadata_bytes=len(encoded([evs,records,runs,queues,sources]).encode())
    if metadata_bytes>MAX_GRAPH_BYTES:
        raise Refusal('lineage_scope_limit','Dependency metadata exceeds the 4 MiB audit scope; narrow the owner selection before claiming coverage.',413)
    nodes={};byev={r['id']:r for r in evs};current={};source_map={s['id']:s for s in sources}
    omissions=[]
    for name,more in [('evidence',ev_more),('record editions',record_more),('runs',run_more),('queue items',queue_more),('sources',source_more)]:
        if more:omissions.append(name+' exceed the bounded graph selection')
    for s in sources:
        for ref in json.loads(s['record_ids'] or '[]'):
            if ref in byev:
                e=byev[ref];current.setdefault((e['source_id'],e['native_id']),[]).append(e)
    def add(kind,ident,revision,label,refs,metadata=None):
        key=identity(kind,ident,revision)
        nodes[key]={'key':key,'target':target(kind,ident,revision),'label':label,'dependencies':refs,'direct':[],**(metadata or {})}
        return nodes[key]
    def cause(node,code,reason,category='needs_review',replacement=None):
        c={'code':code,'category':category,'origin':node['target'],'reason':reason}
        if replacement is not None:c['replacement']=replacement
        node['direct'].append({**c,'id':digest(c)})
    native_current={};origin_current={}
    for e in evs:
        if e['origin_digest']:origin_current[(e['source_id'],e['native_id'])]=e
        if e['citation_scope'] and e['native_digest']:
            native_current[(e['source_id'],e['native_id'],e['citation_scope'])]=e
    for e in evs:
        node=add('evidence',e['id'],None,e['title'],[],{'source_id':e['source_id'],'native_id':e['native_id'],'source_revision':e['revision'],'source_time':e['source_time'],'observed_at':e['observed_at']})
        if e['restricted']:
            cause(node,'source_restricted','This evidence has an explicit withdrawal flag.','restricted')
        if e['source_id'] not in app.sources.config:
            cause(node,'source_unregistered','The original source is no longer registered.','unavailable')
        latest=native_current.get((e['source_id'],e['native_id'],e['citation_scope']))
        latest_origin=origin_current.get((e['source_id'],e['native_id']))
        if latest_origin and latest_origin['origin_digest']!=e['origin_digest']:
            cause(node,'corrected_native_origin','A later saved observation changed the native provenance fields retained by this citation. Existing derivatives require review; old pointers remain.',replacement=[target('evidence',latest_origin['id'])])
        elif latest and latest['native_digest']!=e['native_digest']:
            cause(node,'corrected_native_citation','A later explicitly saved observation changed this exact passage or its native provenance. Historical citations remain; current descendants require review.',replacement=[target('evidence',latest['id'])])
        s=source_map.get(e['source_id'])
        if s and s['status']!='available':
            cause(node,'source_observation_stale','Latest refresh failed; the last good source observation remains.','unavailable')
        replacements=current.get((e['source_id'],e['native_id']),[])
        if replacements and all(r['id']!=e['id'] for r in replacements):
            equivalent=e['kind']=='task' and e['task_digest'] is not None and all(r['task_digest']==e['task_digest'] for r in replacements)
            if not equivalent:
                cause(node,'newer_source_observation','The same native identity has a different current saved observation. Historical content is retained; review applicability, not assumed factual error.',replacement=[target('evidence',r['id']) for r in replacements])
            else:node['equivalent_current_refs']=[r['id'] for r in replacements]
        elif not replacements and s and e['kind'] not in {'turn_message','library_volume','semantic_node','native_card','media_observation','secondbrain_message'}:
            cause(node,'absent_from_current_selection','This identity is absent from the current bounded snapshot. That does not prove source deletion.','unknown')
        if e['kind'] in {'turn_message','library_volume','semantic_node','native_card','media_observation','secondbrain_message'}:
            node['native_revision_check']='Only explicitly saved same-scope citation changes are compared here; no continuous native polling. Exact expansion checks current native provenance. Legacy citations may lack a complete commitment.'
    for r in records:
        refs=[identity('evidence',x) for x in json.loads(r['source_refs'])]
        for member in json.loads(r['members'] or '[]')+json.loads(r['objectives'] or '[]'):
            refs.append(identity('record',member['id'],member['revision']))
        for t in json.loads(r['targets'] or '[]'):
            if t.get('kind') in {'record','run','evidence'}:refs.append(identity(t['kind'],t['id'],t.get('revision') if t['kind']=='record' else None))
        node=add('record',r['id'],r['revision'],r['title'],list(dict.fromkeys(refs)),{'record_kind':r['kind'],'digest':r['digest'],'at':r['at'],'current_head':r['revision']==r['head']})
        if r['revision']!=r['head']:
            cause(node,'newer_record_edition','A later authored edition exists. Descendants still pin this exact older edition; no automatic substitution.',replacement=[target('record',r['id'],r['head'])])
    unit_refs={}
    unit_rows=db.execute("SELECT u.run_id,e.value AS ref FROM units u,json_each(json_extract(u.result,'$.accepted.source_refs')) e WHERE u.stage='research_pass' UNION SELECT u.run_id,e.value AS ref FROM units u,json_each(json_extract(u.result,'$.checkpoints')) c,json_each(json_extract(c.value,'$.source_refs')) e WHERE u.stage='research_pass' UNION SELECT run_id,json_extract(result,'$.evidence_id') AS ref FROM units WHERE stage='media_review' AND json_extract(result,'$.evidence_id') IS NOT NULL LIMIT 64001").fetchall()
    if len(unit_rows)>64000:omissions.append('research source references exceed the 64,000-reference allowance')
    for row in unit_rows[:64000]:unit_refs.setdefault(row['run_id'],set()).add(row['ref'])
    cycle_refs={}
    for u in db.execute("SELECT u.run_id,u.result FROM units u JOIN runs r ON r.id=u.run_id WHERE json_extract(r.manifest,'$.kind')='dream_cycle' LIMIT 12001"):
        cycle_refs.setdefault(u['run_id'],[]).extend(json.loads(u['result']).get('outputs',[]))
    if sum(len(v) for v in cycle_refs.values())>12000:omissions.append('cycle output references exceed the bounded lineage scan')
    for r in runs:
        refs=[identity('evidence',x) for x in json.loads(r['source_refs'] or '[]')+sorted(unit_refs.get(r['id'],set()))]
        for field in ['brief','record']:
            if r[field]:
                member=json.loads(r[field]);refs.append(identity('record',member['id'],member['revision']))
        if r['set_id']:refs.append(identity('record',r['set_id'],r['set_revision']))
        if r['research_run']:refs.append(identity('run',r['research_run']))
        for ref in json.loads(r['goals'] or '[]')+cycle_refs.get(r['id'],[])+[o for p in json.loads(r['stages'] or '[]') for o in p.get('outputs',[])]:
            if ref.get('type')=='record':refs.append(identity('record',ref['id'],ref['revision']))
            elif ref.get('type')=='run':refs.append(identity('run',ref['id']))
        for p in json.loads(r['stages'] or '[]'):
            if p.get('set_id'):refs.append(identity('record',p['set_id'],p['set_revision']))
            if p.get('owner_run'):refs.append(identity('run',p['owner_run']['id']))
        for source in json.loads(r['sources'] or '[]'):
            refs.extend(identity('evidence',x) for x in source.get('body',{}).get('record_ids',[]))
        add('run',r['id'],None,r['id'],list(dict.fromkeys(refs)),{'run_kind':r['kind'],'execution_state':r['status'],'observed_at':r['updated_at'],'external_retraction':'not implemented' if r['kind']=='knowledge_delivery' else 'not applicable'})
    for q in queues:
        add('queue',q['id'],None,q['id'],[identity('run',q['run_id']),identity('record',q['record_id'],q['revision'])],{'queue_state':q['state'],'version':q['version']})
    graph_bytes=len(encoded(nodes).encode())
    if sum(len(n['dependencies']) for n in nodes.values())>100000 or graph_bytes>MAX_GRAPH_BYTES:
        raise Refusal('lineage_scope_limit','Expanded dependency graph exceeds its declared audit allowance.',413)
    return nodes,{'complete':not omissions,'omissions':omissions,'metadata_bytes':metadata_bytes,'expanded_graph_bytes':graph_bytes,
        'serialized_stage_ceiling_bytes':MAX_GRAPH_BYTES,'inspected':{'evidence':len(evs),'record_editions':len(records),'runs':len(runs),'queue_items':len(queues),'sources':len(sources)},'basis':'Saved observations and exact authored membership; no live corpus scan. Native permissions remain separately checked.'}


def analyze(app,db):
    nodes,coverage=graph(app,db);memo={}
    def walk(key,path=()):
        if key in memo:return memo[key]
        if key not in nodes:return [{'id':digest(['missing',key]),'code':'outside_audit_scope','category':'unknown','origin_key':key,'reason':'Referenced identity is missing or outside the bounded audit.'}]
        if key in path or len(path)>64:return [{'id':digest(['cycle',key]),'code':'lineage_cycle_or_depth','category':'unknown','origin':nodes[key]['target'],'reason':'Dependency cycle or depth limit requires review.'}]
        causes={c['id']:c for c in nodes[key]['direct']}
        for dependency in nodes[key]['dependencies']:
            for c in walk(dependency,path+(key,)):causes[c['id']]=c
            if len(causes)>256:
                c={'id':digest(['cause_limit',key]),'code':'cause_limit','category':'unknown','origin':nodes[key]['target'],'reason':'More than 256 distinct change causes; remaining causes omitted explicitly.'}
                causes={k:v for k,v in list(causes.items())[:255]};causes[c['id']]=c;break
        memo[key]=list(causes.values());return memo[key]
    reviews={}
    for row in db.execute("SELECT seq,at,payload FROM events WHERE type='lineage.reviewed' ORDER BY seq DESC LIMIT 1000"):
        p=json.loads(row['payload']);reviews.setdefault((p['target_key'],p['impact_digest']),{'seq':row['seq'],'at':row['at'],**p})
    for key,n in nodes.items():
        n['causes']=walk(key);n['impact_digest']=digest({'version':VERSION,'target':n['target'],'causes':sorted(n['causes'],key=lambda c:c['id'])})
        categories={c['category'] for c in n['causes']}
        n['state']=next((state for state in ['restricted','unavailable','unknown','needs_review'] if state in categories),'no_observed_change')
        n['review']=reviews.get((key,n['impact_digest']))
        if n['review'] and n['state']=='needs_review' and n['review']['decision']=='valid_for_frozen_scope':n['state']='reviewed_frozen_scope'
    return nodes,coverage


def safe(app,db,node):
    """Operational causes remain visible; titles and review prose follow access."""
    n={k:v for k,v in node.items() if k not in {'dependencies','direct'}}
    t=n['target'];error=None
    try:
        if t['kind']=='record':app.permitted_record(db,t['id'],t['revision'])
        elif t['kind']=='evidence':
            from .service import unpack
            app.check_evidence(unpack(db.execute('SELECT * FROM evidence WHERE id=?',(t['id'],)).fetchone()))
        elif t['kind']=='run':
            from .story import target as check_target
            check_target(app,db,t,[])
        elif t['kind']=='queue':
            row=db.execute('SELECT body FROM queue WHERE id=?',(t['id'],)).fetchone();b=json.loads(row[0]);app.permitted_record(db,b['id'],b['revision'])
    except (Refusal,OSError,ValueError,KeyError,TypeError) as exc:
        from .visibility import reason
        error=reason(exc)
    if error:
        n['label']='Content unavailable; operational identity retained';n['visibility']={**error,'audit_route':'/v1/dreamer/visibility'}
        if n['review']:n['review']={k:v for k,v in n['review'].items() if k not in {'reason','author'}}
    return n


def audit(app,after=0,limit=40,watermark=None,affected=True):
    if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=100:raise Refusal('query_limit','Invalid lineage page bounds.',400)
    with app.store.connect() as db:
        nodes,coverage=analyze(app,db)
        mark=digest([[k,n['impact_digest'],n['state'],(n['review'] or {}).get('seq')] for k,n in sorted(nodes.items())])
        if watermark and watermark!=mark:raise Refusal('lineage_changed','Source observations or reviews changed; start a new audit page instead of mixing scopes.')
        counts=Counter(n['state'] for n in nodes.values());eligible=[n for n in nodes.values() if not affected or n['causes']]
        current_counts=Counter(n['state'] for n in nodes.values() if n['target']['kind']!='evidence' and n.get('current_head',True))
        eligible.sort(key=lambda n:({'record':0 if n.get('current_head') else 4,'run':1,'queue':2,'evidence':3}[n['target']['kind']],n['key']))
        selected=eligible[after:after+limit];items=[safe(app,db,n) for n in selected]
    result={'schema':VERSION,'observed_at':now(),'watermark':mark,'counts':dict(counts),'current_output_counts':dict(current_counts),'coverage':coverage,'items':items,'total_eligible':len(eligible),'next_cursor':after+limit if after+limit<len(eligible) else None,'history_route':'/v1/dreamer/lineage/history','limits':'Native retraction and unregistered-source changes are not inferred; historical payloads remain at their exact owners.'}
    if len(encoded(result).encode())>240*1024:raise Refusal('lineage_response_limit','Selected causes exceed the response allowance; request fewer items.',413)
    return result


def detail(app,t):
    key=identity(t.get('kind'),t.get('id'),t.get('revision') if t.get('kind')=='record' else None)
    with app.store.connect() as db:
        nodes,coverage=analyze(app,db)
        if key not in nodes:raise Refusal('lineage_target_unavailable','Target is missing or outside this bounded audit.',404)
        n=safe(app,db,nodes[key]);n['coverage']=coverage
        n['dependencies']=[{'key':dep,'target':nodes[dep]['target'] if dep in nodes else None} for dep in nodes[key]['dependencies']]
        reverse={}
        for x in nodes.values():
            for dep in x['dependencies']:reverse.setdefault(dep,[]).append(x['key'])
        seen={key};pending=[key];descendants=[]
        while pending:
            current=pending.pop()
            for dep in reverse.get(current,[]):
                if dep not in seen:seen.add(dep);pending.append(dep);descendants.append(nodes[dep])
        n['affected_descendants']=[{'target':x['target'],'state':x['state']} for x in descendants[:100]]
        n['descendant_scope']={'total':len(descendants),'returned':min(len(descendants),100),'omitted':max(0,len(descendants)-100)}
        if len(encoded(n).encode())>240*1024:raise Refusal('lineage_response_limit','Exact impact detail exceeds 240 KiB; inspect a narrower dependency.',413)
    return n


def review(app,p,key):
    from .service import required_text
    author=required_text(p,'author',200);reason=required_text(p,'reason',4000);decision=p.get('decision')
    if decision not in {'valid_for_frozen_scope','needs_revision','deferred'}:raise Refusal('invalid_lineage_review','Choose valid for frozen scope, needs revision or deferred.',400)
    t=p.get('target',{});tk=identity(t.get('kind'),t.get('id'),t.get('revision') if t.get('kind')=='record' else None)
    def save(db):
        nodes,coverage=analyze(app,db)
        if tk not in nodes:raise Refusal('lineage_target_unavailable','Exact review target is unavailable.',404)
        n=nodes[tk];s=safe(app,db,n)
        if s.get('visibility'):raise Refusal('lineage_review_unavailable','Source access must be reconciled before a content review; operational causes remain visible.')
        if n['impact_digest']!=p.get('impact_digest'):raise Refusal('lineage_changed','The target impact changed; inspect its current exact causes before reviewing.')
        if not n['causes']:raise Refusal('lineage_review_unneeded','No observed change requires a review.')
        if decision=='valid_for_frozen_scope' and (not coverage['complete'] or n['state'] in {'unknown','restricted','unavailable'}):raise Refusal('lineage_review_incomplete','Unknown or unavailable lineage cannot be cleared by an authored validity claim.')
        result={'target_key':tk,'target':n['target'],'impact_digest':n['impact_digest'],'decision':decision,'author':author,'reason':reason,'source_change_truth':'authored assessment; no source replacement or canon promotion'}
        app.store.event(db,'lineage.reviewed',result,key)
        return {'ok':True,**result}
    return app.store.mutation(key,p,save)


def history(app,before=None):
    with app.store.connect() as db:
        rows=db.execute("SELECT seq,at,type,payload FROM events WHERE type IN ('lineage.reviewed','lineage.observed') AND seq<? ORDER BY seq DESC LIMIT 21",(before or 2**62,)).fetchall()
        items=[]
        for row in rows[:20]:
            p=json.loads(row['payload']);meta={k:p[k] for k in ['target','decision','impact_digest']} if row['type']=='lineage.reviewed' else {'watermark':p['watermark'],'counts':p['counts'],'affected_outputs':len(p['affected'])}
            items.append({'seq':row['seq'],'at':row['at'],'type':row['type'],**meta})
    return {'items':items,'next_before':rows[19]['seq'] if len(rows)>20 else None,'scope':'Append-only observations and reviews. Exact event detail checks current source permissions before disclosing earlier review prose.'}


def event_detail(app,seq):
    if type(seq) is not int or seq<1:raise Refusal('invalid_lineage_event','Select a positive event sequence.',400)
    with app.store.connect() as db:
        row=db.execute("SELECT seq,at,type,payload FROM events WHERE seq=? AND type IN ('lineage.reviewed','lineage.observed')",(seq,)).fetchone()
        if not row:raise Refusal('lineage_event_unavailable','No lineage event at this sequence.',404)
        p=json.loads(row['payload']);result={'seq':row['seq'],'at':row['at'],'type':row['type'],'payload':p}
        if row['type']=='lineage.reviewed':
            # Historical review prose is governed by the exact original target,
            # even after its source impact has changed or the graph has grown.
            checked=safe(app,db,{'target':p['target'],'label':'Historical review','review':p})
            result['payload']=checked['review']
            if checked.get('visibility'):result['visibility']=checked['visibility']
    return result


def require_current(app,db,t):
    """New dispatch uses observed impacts; this is not a fresh native census."""
    nodes,coverage=analyze(app,db);key=identity(t['kind'],t['id'],t.get('revision') if t['kind']=='record' else None)
    if key not in nodes or not coverage['complete']:raise Refusal('lineage_scope_incomplete','New work needs a complete bounded dependency view; inspect the lineage audit.')
    n=nodes[key]
    if n['state'] not in {'no_observed_change','reviewed_frozen_scope'}:
        raise Refusal('lineage_review_required','Observed source or member changes affect this frozen input. Inspect Changes & Lineage before new dispatch; historical records remain readable.')


def summary(node):
    return {'state':node['state'],'impact_digest':node['impact_digest'],'cause_count':len(node['causes']),
            'target':node['target'],'route':'/v1/dreamer/lineage/detail','basis':'Observed changes, not proof that the frozen historical record is wrong.'}


def attach(app,db,items,kind):
    try:
        nodes,coverage=analyze(app,db)
        for item in items:
            key=identity(kind,item['id'],item['revision'] if kind=='record' else None)
            item['lineage']=summary(nodes[key]) if key in nodes else {'state':'unknown','reason':'Outside the bounded dependency audit.'}
            if not coverage['complete']:item['lineage']['audit_omissions']=coverage['omissions']
    except (Refusal,ValueError,KeyError,TypeError) as exc:
        for item in items:item['lineage']={'state':'unknown','reason':str(exc),'route':'/v1/dreamer/lineage'}


def observe(app,key):
    def save(db):
        nodes,coverage=analyze(app,db)
        affected=[{'target':n['target'],'state':n['state'],'impact_digest':n['impact_digest']} for n in nodes.values() if n['causes'] and n['target']['kind']!='evidence']
        if len(affected)>1000:raise Refusal('lineage_observation_limit','More than 1000 affected outputs; use the paged audit before recording a larger observation.')
        state={'schema':VERSION,'coverage':coverage,'counts':dict(Counter(n['state'] for n in nodes.values())),'affected':affected}
        mark=digest(state);old=db.execute("SELECT payload FROM events WHERE type='lineage.observed' ORDER BY seq DESC LIMIT 1").fetchone()
        prior=json.loads(old[0]) if old else None
        if prior and prior['watermark']==mark:return {'ok':True,'state':'unchanged','watermark':mark,'counts':state['counts']}
        payload={**state,'watermark':mark,'previous_watermark':prior['watermark'] if prior else None}
        if len(encoded(payload).encode())>200*1024:raise Refusal('lineage_observation_limit','Observation exceeds 200 KiB; use the paged audit.')
        app.store.event(db,'lineage.observed',payload,key)
        return {'ok':True,'state':'recorded','watermark':mark,'counts':state['counts'],'affected_outputs':len(affected)}
    return app.store.mutation(key,{'action':'lineage.observe','schema':VERSION},save)
