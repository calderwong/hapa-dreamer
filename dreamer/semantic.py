"""Bounded projection of native Ledger HTLS1 editions; no native mutation.

Adapted from turn_ledger.semantic identities and membership semantics. SQLite
projects selected fields; the entire edition never crosses into Python or disk.
"""
import json
import re
from .reading import ledger_config
from .library import policy, bounded, POINTER as READING_POINTER
from .sources import readonly
from .store import Refusal, encoded, digest

LEVELS=('chapters','topics','bodies','libraries')
CODES=('CH','TP','BD','LB')
POINTER=re.compile(r'HTLS1/(semantic:[0-9a-f]{32})/(CH|TP|BD|LB)([0-9]{7})\Z')
PARSE_LIMIT=64*1024*1024


def config(sources,source_id):
    cfg=ledger_config(sources,source_id)
    policies=[v for v in sources.config.values() if v.get('kind')=='volume_campaign' and v.get('ledger_source')==source_id]
    if len(policies)!=1:raise Refusal('source_unavailable','One exact native interpretation policy must accompany this Ledger reader.',503)
    flags,sha=policy(policies[0]);mapped={};other=[]
    if len(flags)>100:raise Refusal('source_limit','At most 100 native flags are admitted by this semantic reader.',413)
    for ref,reason in flags.items():
        if re.fullmatch(r'ornith/enrichment-result:[0-9a-f]+',ref):mapped[ref.split('/',1)[1]]={'native_ref':ref,'reason':reason}
        elif re.fullmatch(r'luna/[0-9]+',ref):other.append(ref)
        else:raise Refusal('source_schema_changed','Review the native flag namespace before displaying this hierarchy.',503)
    return cfg,mapped,sha,other


def controls(db,mapped):
    result={}
    for ref,flag in mapped.items():
        row=db.execute("SELECT substr(json_extract(output_json,'$.name','$.summary'),1,18001) FROM corpus_enrichment_results WHERE result_id=?",(ref,)).fetchone()
        if not row or not row[0]:raise Refusal('source_unavailable','A flagged native interpretation cannot be resolved; restriction visibility remains available.',503)
        if len(row[0])>18000:raise Refusal('source_limit','Flagged source text exceeds the qualified comparison budget.',413)
        name,summary=json.loads(row[0])
        if not isinstance(name,str) or not isinstance(summary,str) or not name or not summary:raise Refusal('source_schema_changed','Flagged interpretation text does not match the inspected owner contract.',503)
        result[ref]={**flag,'name':name,'summary':summary}
    return result


def mask(value,refs,control,field):
    notices=[]
    if isinstance(value,dict):
        result={}
        for k,v in value.items():result[k],found=mask(v,refs,control,field+'.'+k);notices.extend(found)
        return result,notices
    if isinstance(value,list):
        result=[]
        for i,v in enumerate(value):item,found=mask(v,refs,control,field+'.'+str(i));result.append(item);notices.extend(found)
        return result,notices
    if isinstance(value,str):
        for ref in refs:
            item=control[ref];needle=item['name'] if field=='name' else item['summary']
            if needle in value:
                value=value.replace(needle,'[Owner-withheld '+('label' if field=='name' else 'summary')+'; see visibility notice]')
                notices.append({'native_ref':item['native_ref'],'reason':item['reason'],'field':field,'rule':'exact_flagged_fragment','replacement':'exact copied text only'})
    return value,notices


def spec(db,edition):
    row=db.execute('SELECT seq,edition,recorded_at,length(CAST(document_json AS BLOB)) AS bytes FROM semantic_editions '+('ORDER BY seq DESC LIMIT 1' if edition=='latest' else 'WHERE edition=?'),() if edition=='latest' else (edition,)).fetchone()
    if not row:raise Refusal('not_found','Exact native semantic edition is unavailable.',404)
    if row['bytes']>PARSE_LIMIT:raise Refusal('source_limit','Edition exceeds the qualified 64 MiB SQLite projection budget; use its owner.',413)
    if not re.fullmatch(r'semantic:[0-9a-f]{32}',row['edition']):raise Refusal('source_integrity','Invalid native semantic identity.')
    return dict(row)


def holds(db,edition,refs):
    """Direct evidence associations only. Linking never hides a parent node."""
    linked={}
    for level in LEVELS:
        rows=db.execute("SELECT n.key,json_group_array(e.value) AS refs FROM semantic_editions s,json_each(s.document_json,?) n,json_each(n.value,'$.evidence_results') e WHERE s.edition=? AND e.value IN (SELECT value FROM json_each(?)) GROUP BY n.key LIMIT 100001",('$.'+level,edition,encoded(list(refs)))).fetchall()
        if len(rows)>100000:raise Refusal('source_limit','Flag association exceeds the admitted node boundary.',413)
        linked[level]={int(r['key'])+1:json.loads(r['refs']) for r in rows}
    return linked


def metadata(db,row):
    paths=['$.name','$.reading_edition','$.parent_edition','$.actor_ref','$.agent_ref','$.model_ref','$.harness_ref','$.projection.policy','$.first_turn','$.last_turn']
    r=db.execute('SELECT substr(json_extract(document_json,'+','.join('?' for _ in paths)+'),1,12001),'+','.join("json_array_length(document_json,'$."+level+"')" for level in LEVELS)+' FROM semantic_editions WHERE edition=?',paths+[row['edition']]).fetchone()
    if len(r[0])>12000:raise Refusal('source_limit','Semantic metadata exceeds the reading budget.',413)
    data=json.loads(r[0]);keys=['name','reading_edition','parent_edition','actor_ref','agent_ref','model_ref','harness_ref','projection_policy','first_turn','last_turn']
    result={**row,**dict(zip(keys,data)),'counts':dict(zip(LEVELS,r[1:]))}
    return bounded(result,12000)


def editions(sources,source_id='turns-ledger',before=None,limit=5):
    if not 1<=limit<=5 or (before is not None and before<1):raise Refusal('query_limit','Use 1–5 editions and a positive cursor.',400)
    cfg,refs,sha,other=config(sources,source_id)
    with readonly(cfg['path']) as db:
        db.execute('BEGIN')
        ids=list(db.execute('SELECT seq,edition FROM semantic_editions WHERE (? IS NULL OR seq<?) ORDER BY seq DESC LIMIT ?',(before,before,limit+1)))
        items=[]
        for r in ids[:limit]:
            row=spec(db,r['edition']);items.append(metadata(db,row))
    return bounded({'items':items,'next_before':ids[limit-1]['seq'] if len(ids)>limit else None,'policy_sha256':sha,
        'scope':'native immutable semantic editions; unreviewed saved interpretation', 'policy_mapping':{'mapped_ornith_results':len(refs),'separate_luna_owner_refs':other}})


def header(db,edition,level,ordinal,held,control):
    path='$.'+level+'['+str(ordinal-1)+']'
    row=db.execute("SELECT json_type(document_json,?),json_extract(document_json,?,?),json_array_length(document_json,?),json_array_length(document_json,?) FROM semantic_editions WHERE edition=?",(path,path+'.first_turn',path+'.last_turn',path+'.members',path+'.evidence_results',edition)).fetchone()
    if not row or row[0]!='object':raise Refusal('not_found','Exact native semantic member is unavailable.',404)
    start,end=json.loads(row[1]);linked=held[level].get(ordinal,[])
    result={'pointer':f'HTLS1/{edition}/{CODES[LEVELS.index(level)]}{ordinal:07d}','kind':level,'ordinal':ordinal,'restricted':False,'first_turn':start,'last_turn':end,'member_count':end-start+1 if level=='chapters' else row[2],'evidence_count':row[3] or 0}
    text=db.execute('SELECT substr(json_extract(document_json,?,?,?),1,16001) FROM semantic_editions WHERE edition=?',(path+'.name',path+'.summary',path+'.analysis',edition)).fetchone()[0]
    if len(text.encode())>16000:raise Refusal('source_limit','Selected semantic text exceeds its admitted bound.',413)
    result.update(zip(['name','summary','analysis'],json.loads(text)));notices=[]
    for field in ['name','summary','analysis']:
        result[field],found=mask(result[field],linked,control,field);notices.extend(found)
    result['visibility']={'masked_fragments':notices,'linked_flags':list(linked),'scope':'Only exact copies of flagged native labels/summaries are replaced. Links and parent membership do not hide nodes.','audit_route':'/v1/dreamer/visibility'}

    return result


def labels(db,edition,level,ordinals,held,control):
    rows=db.execute("SELECT n.key,substr(json_extract(n.value,'$.name'),1,161) AS name FROM semantic_editions s,json_each(s.document_json,?) n WHERE s.edition=? AND n.key+1 IN (SELECT value FROM json_each(?))",('$.'+level,edition,encoded(ordinals))).fetchall()
    result={}
    for row in rows:
        ordinal=int(row['key'])+1
        if not isinstance(row['name'],str) or len(row['name'])>160:raise Refusal('source_limit','Native label exceeds its contract.',413)
        name,notices=mask(row['name'],held[level].get(ordinal,[]),control,'name')
        result[ordinal]={'pointer':f'HTLS1/{edition}/{CODES[LEVELS.index(level)]}{ordinal:07d}','ordinal':ordinal,'name':name,'restricted':False,'visibility':{'masked_fragments':notices}}
    return result


def nodes(sources,source_id='turns-ledger',edition='latest',level='libraries',query='',after=0,limit=20):
    if level not in LEVELS or len(query)>300 or after<0 or not 1<=limit<=20:raise Refusal('query_limit','Invalid semantic page selection.',400)
    cfg,refs,sha,other=config(sources,source_id)
    with readonly(cfg['path']) as db:
        db.execute('BEGIN');row=spec(db,edition);ed=row['edition'];meta=metadata(db,row);control=controls(db,refs);held=holds(db,ed,refs)
        total=meta['counts'][level];items=[];cursor=after;scanned=0
        if type(total) is not int or after>total:raise Refusal('query_limit','Cursor exceeds the selected native level.',400)
        # Exact ordinal pages: no title match can disclose a held interpretation.
        rows=db.execute("SELECT n.key,substr(json_extract(n.value,'$.name','$.summary'),1,17001) AS text FROM semantic_editions s,json_each(s.document_json,?) n WHERE s.edition=? AND n.key>=? AND instr(lower(json_extract(n.value,'$.name') || ' ' || json_extract(n.value,'$.summary')),lower(?))>0 ORDER BY n.key LIMIT 200",('$.'+level,ed,after,query)).fetchall();masked=[]
        for r in rows:
            ordinal=int(r['key'])+1;linked=held[level].get(ordinal,[])
            if r['text'] is not None and len(r['text'])>17000:raise Refusal('source_limit','Native summary exceeds its contract.',413)
            name,summary=json.loads(r['text']);name,n1=mask(name,linked,control,'name');summary,n2=mask(summary,linked,control,'summary');masked.extend(n1+n2)
            item={'pointer':f'HTLS1/{ed}/{CODES[LEVELS.index(level)]}{ordinal:07d}','ordinal':ordinal,'name':name,'summary':summary,'restricted':False,'visibility':{'masked_fragments':n1+n2,'linked_flag_count':len(linked)}};cursor=ordinal;scanned+=1
            if query and (query.casefold() not in (item['name']+' '+item['summary']).casefold()):continue
            item['summary']=item['summary'][:280];items.append(item)
            if len(items)>=limit:break
        if scanned==len(rows) and len(rows)<200:cursor=total
    return bounded({'items':items,'edition':meta,'next_after':cursor if cursor<total else None,'scanned':scanned,'policy_sha256':sha,
        'visibility':{'masked_fragments':masked,'nodes_linking_flagged_results':len(held[level]),'whole_nodes_hidden':0,'separate_luna_owner_refs':other},'scope':'selected immutable edition; literal name/summary search with SQLite ASCII case folding; at most 200 candidate matches checked against current text controls per page; unreviewed interpretation, not factual acceptance'})


def resolve(sources,source_id,pointer,after=0,limit=20,parent_after=0):
    match=POINTER.fullmatch(pointer)
    if not match or after<0 or parent_after<0 or not 1<=limit<=20:raise Refusal('query_limit','Select an exact HTLS1 pointer and bounded page.',400)
    edition,code,num=match.groups();index=CODES.index(code);level=LEVELS[index];ordinal=int(num)
    cfg,refs,sha,other=config(sources,source_id)
    with readonly(cfg['path']) as db:
        db.execute('BEGIN');row=spec(db,edition);meta=metadata(db,row);control=controls(db,refs);held=holds(db,edition,refs);node=header(db,edition,level,ordinal,held,control)
        if after>node['member_count']:raise Refusal('query_limit','Member cursor exceeds this node.',400)
        path='$.'+level+'['+str(ordinal-1)+']';members=[]
        if index==0:
            for n in range(node['first_turn']+after,min(node['last_turn']+1,node['first_turn']+after+limit)):
                unit=db.execute("SELECT ordinal,source,title FROM reading_units WHERE edition=? AND kind='T' AND kind_ordinal=?",(meta['reading_edition'],n)).fetchone()
                members.append({'pointer':f"HTLN1/{meta['reading_edition']}/T{n:07d}",'name':unit['title'] if unit else 'Missing exact reading unit','edition':meta['reading_edition'],'ordinal':unit['ordinal'] if unit else None,'state':'resolved' if unit else 'missing_exact_unit'})
        else:
            rows=db.execute("SELECT value FROM semantic_editions s,json_each(s.document_json,?) m WHERE s.edition=? AND m.key>=? ORDER BY m.key LIMIT ?",(path+'.members',edition,after,limit)).fetchall()
            # One lower-level lookup for the selected keys, never one full scan per key.
            keys=[r[0] for r in rows];lookup={}
            for r in db.execute("SELECT n.key,json_extract(n.value,'$.key') AS node_key FROM semantic_editions s,json_each(s.document_json,?) n WHERE s.edition=? AND json_extract(n.value,'$.key') IN (SELECT value FROM json_each(?)) LIMIT 21",('$.'+LEVELS[index-1],edition,encoded(keys))):
                if r['node_key'] in lookup:raise Refusal('source_integrity','Duplicate native membership key.')
                lookup[r['node_key']]=int(r['key'])+1
            named=labels(db,edition,LEVELS[index-1],list(lookup.values()),held,control)
            for key in keys:
                if key in lookup:
                    members.append(named[lookup[key]])
                elif index==1 and READING_POINTER.fullmatch(key):
                    m=READING_POINTER.fullmatch(key);u=db.execute('SELECT ordinal,title FROM reading_units WHERE edition=? AND kind=? AND kind_ordinal=?',(m[1],m[2],int(m[3]))).fetchone()
                    members.append({'pointer':key,'name':u['title'] if u else 'Missing exact execution unit','edition':m[1],'ordinal':u['ordinal'] if u else None,'state':'resolved' if u else 'missing_exact_unit'})
                else:members.append({'pointer':None,'name':'Unresolved native member','state':'unresolved_key'})
        parents=[];more_parent=None
        if index<3:
            selected_key=db.execute('SELECT json_extract(document_json,?) FROM semantic_editions WHERE edition=?',(path+'.key',edition)).fetchone()[0]
            rows=db.execute("SELECT n.key FROM semantic_editions s,json_each(s.document_json,?) n WHERE s.edition=? AND n.key>=? AND EXISTS(SELECT 1 FROM json_each(n.value,'$.members') m WHERE m.value=?) ORDER BY n.key LIMIT 21",('$.'+LEVELS[index+1],edition,parent_after,selected_key)).fetchall()
            named=labels(db,edition,LEVELS[index+1],[int(r[0])+1 for r in rows[:20]],held,control)
            parents=[named[int(r[0])+1] for r in rows[:20]]
            if len(rows)>20:more_parent=int(rows[19][0])+1
        # Summary citation intentionally excludes unbounded evidence/member arrays.
        citation={**node,'edition':meta,'scope':'selected native summary, analysis and declared membership counts; not entire edition or independent verification'}
        # Controls are dated metadata, not original content. An unrelated new
        # linked flag must not invalidate an unchanged safe parent citation.
        content_digest=digest({k:v for k,v in citation.items() if k!='visibility'})
    return bounded({'node':node,'edition':meta,'members':members,'parents':parents,'next_after':after+limit if after+limit<node['member_count'] else None,
        'next_parent_after':more_parent,'policy_sha256':sha,'policy_mapping':{'mapped_ornith_results':len(refs),'separate_luna_owner_refs':other},'citation':citation,'citation_digest':content_digest,
        'scope':'CH → reading T; TP → CH or reading E; BD → TP; LB → BD. Native ordinals, not event-time sequence. Domain-lens source-category crosswalk remains with Ledger.'})


def coverage(sources,source_id,pointer):
    """Exact message-revision union, not a sum of overlapping semantic groups."""
    match=POINTER.fullmatch(pointer)
    if not match:raise Refusal('query_limit','Select an exact HTLS1 pointer.',400)
    edition,code,num=match.groups();index=CODES.index(code);ordinal=int(num)
    cfg,refs,sha,other=config(sources,source_id)
    with readonly(cfg['path']) as db:
        db.execute('BEGIN');row=spec(db,edition);meta=metadata(db,row)
        key=db.execute('SELECT json_extract(document_json,?) FROM semantic_editions WHERE edition=?',('$.'+LEVELS[index]+'['+str(ordinal-1)+'].key',edition)).fetchone()[0]
        if not isinstance(key,str):raise Refusal('not_found','Native semantic node is unavailable.',404)
        selected={key};turns=set();executions=set();visited={};missing=[]
        for depth in range(index,-1,-1):
            level=LEVELS[depth];selection=encoded(sorted(selected))
            if len(selection.encode())>2*1024*1024:raise Refusal('source_limit','Semantic coverage selection exceeds 2 MiB.',413)
            select="SELECT json_extract(n.value,'$.key') AS node_key,json_extract(n.value,'$.members') AS members,json_extract(n.value,'$.first_turn') AS first_turn,json_extract(n.value,'$.last_turn') AS last_turn FROM semantic_editions s,json_each(s.document_json,?) n WHERE s.edition=? AND json_extract(n.value,'$.key') IN (SELECT value FROM json_each(?))"
            args=('$.'+level,edition,selection)
            size=db.execute('SELECT count(*),sum(length(COALESCE(members,\'\'))+length(node_key)+64) FROM ('+select+')',args).fetchone()
            if size[0]>100000 or (size[1] or 0)>8*1024*1024:raise Refusal('source_limit','Native structural coverage exceeds its 100,000-node / 8 MiB projection bound.',413)
            rows=db.execute(select,args).fetchall();found={r['node_key'] for r in rows}
            if len(found)!=len(rows):raise Refusal('source_integrity','Duplicate native semantic keys prevent exact coverage.')
            missing.extend(sorted(selected-found));visited[level]=len(found);selected=set()
            for r in rows:
                if depth==0:
                    first,last=r['first_turn'],r['last_turn']
                    if type(first) is not int or type(last) is not int or not 1<=first<=last or last-first>=100000:raise Refusal('source_limit','Invalid or oversized native Chapter range.',413)
                    turns.update(range(first,last+1))
                else:
                    for member in json.loads(r['members']):
                        if depth==1 and READING_POINTER.fullmatch(member):
                            m=READING_POINTER.fullmatch(member)
                            if m[1]!=meta['reading_edition'] or m[2]!='E':raise Refusal('source_integrity','Execution membership is outside this exact native edition.')
                            executions.add(int(m[3]))
                        else:selected.add(member)
                if len(turns)+len(executions)>100000:raise Refusal('source_limit','Coverage exceeds 100,000 native reading units.',413)
        args=(meta['reading_edition'],encoded(sorted(turns)),encoded(sorted(executions)))
        selection="u.edition=? AND ((u.kind='T' AND u.kind_ordinal IN (SELECT value FROM json_each(?))) OR (u.kind='E' AND u.kind_ordinal IN (SELECT value FROM json_each(?))))"
        count=db.execute('SELECT count(*),COALESCE(sum(u.message_count),0) FROM reading_units u WHERE '+selection,args).fetchone()
        messages=db.execute('SELECT count(r.message_id),count(DISTINCT m.message_id),COALESCE(sum(r.message_id IS NOT NULL AND m.message_id IS NULL),0) FROM reading_units u LEFT JOIN reading_members r ON r.edition=u.edition AND r.unit_ordinal=u.ordinal LEFT JOIN corpus_messages m ON m.message_id=r.message_id WHERE '+selection,args).fetchone()
    complete=not missing and count[0]==len(turns)+len(executions) and count[1]==messages[0] and messages[2]==0
    return {'pointer':pointer,'reading_edition':meta['reading_edition'],'unique_message_revisions':messages[1],'distinct_reading_units':count[0],
        'declared_message_placements':count[1],'resolved_message_placements':messages[0],'missing_message_revisions':messages[2],
        'missing_reading_units':len(turns)+len(executions)-count[0],'unresolved_semantic_keys':len(missing),'visited_unique_nodes':visited,
        'complete_for_selected_membership':complete,'policy_sha256':sha,
        'basis':'Union of exact immutable message revision IDs across native membership. Overlapping semantic memberships and repeated placements count once; counts do not establish factual acceptance, authorship or source acquisition completeness.',
        'visibility':'Counts include source memberships behind flagged interpretations; no hidden text is returned by this structural query.'}
