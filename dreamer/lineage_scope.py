"""Bounded metadata selection shared by lineage overview and exact admission.

No database copies, temporary tables, payload reads or process dispatch. Target
selection visits exact dependencies plus every saved observation of their native
identities, so a newer correction outside the overview cannot be missed.
"""
import json
from .store import Refusal,encoded

MAX_TARGET_ROWS=1024
EVS_SQL="SELECT id,source_id,native_id,revision,kind,title,restricted,observed_at,source_time,dreamer_native_origin(locator,source_time) AS origin_digest,json_extract(locator,'$.citation_scope') AS citation_scope,json_extract(locator,'$.native_digest') AS native_digest,CASE WHEN kind='task' AND length(excerpt)<12000 THEN dreamer_lineage_digest(excerpt) END AS task_digest FROM evidence"
RECORDS_SQL="SELECT r.id,r.revision,r.kind,r.title,r.source_refs,r.digest,r.at,h.revision AS head,json_extract(r.body,'$.members') AS members,json_extract(r.body,'$.objectives') AS objectives,json_extract(r.body,'$.targets') AS targets FROM records r JOIN heads h ON h.id=r.id"
RUNS_SQL="SELECT id,status,updated_at,json_extract(manifest,'$.kind') AS kind,json_extract(manifest,'$.brief') AS brief,json_extract(manifest,'$.record') AS record,json_extract(manifest,'$.set_id') AS set_id,json_extract(manifest,'$.set_revision') AS set_revision,json_extract(manifest,'$.research_run') AS research_run,json_extract(manifest,'$.source_refs') AS source_refs,json_extract(manifest,'$.sources') AS sources,json_extract(manifest,'$.goals') AS goals,json_extract(manifest,'$.stages') AS stages FROM runs"
QUEUES_SQL="SELECT id,run_id,version,state,json_extract(body,'$.id') AS record_id,json_extract(body,'$.revision') AS revision FROM queue"
SOURCES_SQL="SELECT id,status,watermark,observed_at,json_extract(body,'$.record_ids') AS record_ids,json_extract(body,'$.last_error') AS error FROM sources"


def record_units(db,run_id=None):
    # Select only the reference-bearing fields, never checkpoint prose.
    from .lineage import MAX_GRAPH_BYTES
    # json_each projects checkpoint references without retaining their content.
    sql="SELECT u.run_id,u.stage,json_extract(u.result,'$.accepted.source_refs') AS accepted,(SELECT json_group_array(json_extract(c.value,'$.source_refs')) FROM json_each(json_extract(u.result,'$.checkpoints')) c) AS checkpoints,json_extract(u.result,'$.evidence_id') AS evidence_id,CASE WHEN json_extract(r.manifest,'$.kind')='dream_cycle' THEN json_extract(u.result,'$.outputs') END AS outputs FROM units u JOIN runs r ON r.id=u.run_id"
    params=()
    if run_id is not None:sql+=' WHERE u.run_id=?';params=(run_id,)
    refs={};cycles={};size=0;count=0
    for row in db.execute(sql+' LIMIT 12001',params):
        count+=1;size+=len(encoded(dict(row)).encode())
        if count>12000 or size>MAX_GRAPH_BYTES:raise Refusal('lineage_scope_limit','Selected run reference metadata exceeds the bounded allowance.',413)
        rid=row['run_id'];selected=refs.setdefault(rid,set())
        if row['stage']=='research_pass':
            selected.update(json.loads(row['accepted'] or '[]'))
            for checkpoint in json.loads(row['checkpoints'] or '[]'):
                selected.update(json.loads(checkpoint) if isinstance(checkpoint,str) else checkpoint or [])
        if row['stage']=='media_review' and row['evidence_id']:selected.add(row['evidence_id'])
        if row['outputs']:cycles.setdefault(rid,[]).extend(json.loads(row['outputs']))
    if sum(map(len,refs.values()))>64000 or sum(map(len,cycles.values()))>12000:
        raise Refusal('lineage_scope_limit','Selected run references exceed the bounded allowance.',413)
    return refs,cycles,size


def select(db,focus):
    from .lineage import bounded_rows,MAX_GRAPH_BYTES,identity,record_dependencies,run_dependencies
    if focus is None:
        groups=[];omissions=[]
        for name,sql,limit,order in [('evidence',EVS_SQL,4000,'rowid'),('record editions',RECORDS_SQL,1000,'r.rowid'),('runs',RUNS_SQL,1000,'rowid'),('queue items',QUEUES_SQL,1000,'rowid'),('sources',SOURCES_SQL,128,'id')]:
            rows,more=bounded_rows(db,sql+' ORDER BY '+order,limit);groups.append(rows)
            if more:omissions.append(name+' exceed the bounded graph selection')
        units,cycles,unit_bytes=record_units(db)
        size=len(encoded(groups).encode())+unit_bytes
    else:
        pending=[identity(focus.get('kind'),focus.get('id'),focus.get('revision') if focus.get('kind')=='record' else None)]
        rows={name:{} for name in ['evidence','record','run','queue','source']};seen=set();native=set();units={};cycles={};omissions=[];size=0
        def retain(kind,key,row):
            nonlocal size
            if key in rows[kind]:return
            size+=len(encoded(row).encode());rows[kind][key]=row
            if size>MAX_GRAPH_BYTES or sum(map(len,rows.values()))>MAX_TARGET_ROWS:
                raise Refusal('lineage_scope_limit','Exact dependency closure exceeds 1,024 metadata rows or 4 MiB; narrow the selected input.',413)
        while pending:
            key=pending.pop()
            if key in seen:continue
            seen.add(key)
            if len(seen)>MAX_TARGET_ROWS:raise Refusal('lineage_scope_limit','Exact dependency closure exceeds 1,024 references.',413)
            # Split only at the first separator; IDs may contain a separator.
            kind,ident=key.split('|',1);revision=None
            if kind=='record':ident,revision=ident.rsplit('|',1);revision=int(revision)
            sql={'evidence':EVS_SQL,'record':RECORDS_SQL,'run':RUNS_SQL,'queue':QUEUES_SQL}[kind]
            clause='r.id=? AND r.revision=?' if kind=='record' else 'id=?'
            params=(ident,revision) if kind=='record' else (ident,)
            row=db.execute(sql+' WHERE '+clause,params).fetchone()
            if row is None:
                omissions.append('Missing exact dependency '+key);continue
            r=dict(row);retain(kind,key,r)
            if kind=='evidence':
                native_key=(r['source_id'],r['native_id'])
                if native_key not in native:
                    native.add(native_key)
                    for other in db.execute(EVS_SQL+' WHERE source_id=? AND native_id=? ORDER BY rowid LIMIT ?',(*native_key,MAX_TARGET_ROWS+1)):
                        retain('evidence',identity('evidence',other['id']),dict(other))
                    source=db.execute(SOURCES_SQL+' WHERE id=?',(r['source_id'],)).fetchone()
                    if source:retain('source',source['id'],dict(source))
            elif kind=='record':pending.extend(record_dependencies(r))
            elif kind=='run':
                u,c,unit_size=record_units(db,ident);units.update(u);cycles.update(c);size+=unit_size
                pending.extend(run_dependencies(r,units,cycles))
            else:pending.extend([identity('run',r['run_id']),identity('record',r['record_id'],r['revision'])])
            if size>MAX_GRAPH_BYTES:raise Refusal('lineage_scope_limit','Exact dependency metadata exceeds 4 MiB.',413)
        # Comparisons use saved observation order even if closure traversal differed.
        # observed_at is not reliable order: equal timestamps and imported dates exist.
        ev_ids=[r['id'] for r in rows['evidence'].values()]
        ordered=[]
        if ev_ids:
            # At most 1,024 bounded IDs; batch below SQLite's historical variable limit.
            order={}
            for start in range(0,len(ev_ids),500):
                batch=ev_ids[start:start+500]
                for r in db.execute('SELECT id,rowid FROM evidence WHERE id IN ('+','.join('?' for _ in batch)+')',batch):order[r['id']]=r['rowid']
            ordered=sorted(rows['evidence'].values(),key=lambda r:order[r['id']])
        groups=[ordered]+[list(rows[k].values()) for k in ['record','run','queue','source']]
    if size>MAX_GRAPH_BYTES:raise Refusal('lineage_scope_limit','Dependency metadata exceeds the 4 MiB allowance.',413)
    return groups,units,cycles,omissions,size
