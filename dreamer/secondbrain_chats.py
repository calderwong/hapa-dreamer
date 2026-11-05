"""Read captured chat families from their existing Second Brain owner; no imports."""
import json
from pathlib import Path
from .sources import readonly,evidence
from .store import Refusal,digest,encoded
SOURCE='second-brain-chats'
FAMILIES={'notebooklm':'NotebookLM','antigravity':'Antigravity','gemini':'Gemini'}
SCOPE='Saved native export/artifact evidence; no live-window capture, completeness, new pairing or inferred human intent.'

def configuration(sources):
    c=sources.config.get(SOURCE)
    if not c or c.get('kind')!='secondbrain_chats':raise Refusal('source_unavailable','Second Brain chat reader is not registered.',404)
    p=Path(c['path']).resolve(strict=True);st=p.stat()
    if c.get('identity')!=[st.st_dev,st.st_ino]:raise Refusal('source_replaced','The native chat database changed identity; review its registration.')
    return c,p

def summary(sources):
    _,p=configuration(sources)
    with readonly(p) as db:
        rows=[dict(r) for r in db.execute("SELECT platform,count(*) AS threads,sum(message_count) AS declared_messages,sum(turn_count) AS derived_turns,max(updated_at) AS imported_update FROM ai_chat_threads WHERE platform IN ('notebooklm','antigravity','gemini') GROUP BY platform")]
    return {'families':rows,'scope':SCOPE,'counts':'Native thread declarations; not remote totals or independently recounted messages.'}

def threads(sources,platform='notebooklm',query='',after='',limit=30):
    if platform not in {'',*FAMILIES} or not isinstance(query,str) or len(query)>200 or not isinstance(after,str) or len(after)>200 or type(limit) is not int or not 1<=limit<=50:raise Refusal('query_limit','Choose a supported family and bounded title search.',400)
    _,p=configuration(sources)
    with readonly(p) as db:
        rows=[dict(r) for r in db.execute('SELECT thread_id,platform,substr(title,1,500) AS title,message_count,turn_count,created_at_source,updated_at_source,updated_at FROM ai_chat_threads WHERE platform IN ("notebooklm","antigravity","gemini") AND (?="" OR platform=?) AND thread_id>? AND instr(lower(title),lower(?))>0 ORDER BY thread_id LIMIT ?',(platform,platform,after,query,limit+1))]
    return {'items':rows[:limit],'next_cursor':rows[limit-1]['thread_id'] if len(rows)>limit else None,'scope':SCOPE,'sort':'Native thread identity; title search, not content search or chronology.'}

def _thread(db,tid):
    r=db.execute('SELECT thread_id,platform,source_id,substr(title,1,500) AS title,model_display,created_at_source,updated_at_source,source_path,source_link,message_count,turn_count,substr(metadata_json,1,8193) AS metadata,length(metadata_json) AS metadata_chars,updated_at FROM ai_chat_threads WHERE thread_id=?',(tid,)).fetchone()
    if not r or r['platform'] not in FAMILIES:raise Refusal('not_found','This conversation is outside the registered source families.',404)
    t=dict(r)
    if (t.pop('metadata_chars') or 0)>8192:raise Refusal('source_limit','Thread provenance exceeds this bounded reader.',413)
    t['metadata']=json.loads(t['metadata'] or '{}')
    t['time_basis']='Notebook creation plus sequence seconds, not observed message times; last-viewed is notebook metadata.' if t['platform']=='notebooklm' else 'Artifact/native recorded times; not verified prompt or discussion event times.'
    return t

def conversation(sources,tid,after=-1,limit=30):
    if not isinstance(tid,str) or len(tid)>200 or type(after) is not int or after< -1 or type(limit) is not int or not 1<=limit<=50:raise Refusal('query_limit','Invalid conversation page.',400)
    _,p=configuration(sources)
    with readonly(p) as db:
        db.execute('BEGIN');t=_thread(db,tid)
        # Row IDs are native ingestion order, not event chronology; expose original index/time separately.
        rows=[dict(r) for r in db.execute('SELECT rowid AS cursor,message_id,role,author_name,content_type,message_index,created_at_source,substr(content_text,1,400) AS excerpt,length(content_text) AS characters FROM ai_chat_messages WHERE thread_id=? AND rowid>? ORDER BY rowid LIMIT ?',(tid,after,limit+1))]
    return {'thread':t,'items':rows[:limit],'next_cursor':rows[limit-1]['cursor'] if len(rows)>limit else None,'order':'Native ingestion row order; original export position and time remain separate. Branches are not flattened into a new Turn.','scope':SCOPE}

def message(sources,mid,offset=0,limit=10000):
    if not isinstance(mid,str) or len(mid)>200 or type(offset) is not int or offset<0 or type(limit) is not int or not 1<=limit<=10000:raise Refusal('query_limit','Select at most 10,000 Unicode characters.',400)
    _,p=configuration(sources)
    with readonly(p) as db:
        db.execute('BEGIN')
        row=db.execute('SELECT message_id,thread_id,platform,external_message_id,parent_message_id,role,author_name,model_slug,message_index,created_at_source,updated_at_source,content_type,substr(content_text,?,?) AS text,length(content_text) AS characters,content_sha256,source_path,source_link,substr(metadata_json,1,8193) AS metadata,length(metadata_json) AS metadata_chars,created_at FROM ai_chat_messages WHERE message_id=?',(offset+1,limit,mid)).fetchone()
        if not row or row['platform'] not in FAMILIES:raise Refusal('not_found','This native message is unavailable in the registered families.',404)
        m=dict(row)
        if offset>m['characters']:raise Refusal('query_limit','The offset exceeds the source text.',400)
        if (m.pop('metadata_chars') or 0)>8192:raise Refusal('source_limit','Message provenance exceeds this bounded reader.',413)
        m['metadata']=json.loads(m['metadata'] or '{}');t=_thread(db,m['thread_id'])
        source=db.execute('SELECT source_id,platform,source_type,path,file_sha256,imported_at FROM ai_chat_sources WHERE source_id=?',(t['source_id'],)).fetchone()
    proxy=m['platform']=='antigravity'
    body={'message':m,'thread':t,'source':dict(source) if source else None,'evidence_class':'task_artifact_proxy' if proxy else 'exported_message',
          'attribution':'Native role/author declarations; task artifacts do not establish missing exact user prompts.' if proxy else 'Native export roles/author declarations; imported time is distinct from message time.',
          'time_basis':t['time_basis'],'scope':SCOPE,'selector':{'offset':offset,'limit':limit,'unit':'unicode_codepoints'}}
    if len(encoded(body).encode())>96000:raise Refusal('source_limit','Combined native message/provenance exceeds 96 KiB.',413)
    from .attribution import profile
    attribution=profile(source=m['platform'],role=m['role'],author=m['author_name'],model=m['model_slug'],basis=body['attribution'],owner='hapa_second_brain',time_basis=body['time_basis'])
    return {'attribution_profile':attribution,'body':body,'digest':digest(body),'path':str(p),'next_offset':offset+limit if offset+limit<m['characters'] else None,'previous_offset':max(0,offset-limit) if offset else None}

def pin(app,payload,key):
    def save(db):
        n=message(app.sources,payload.get('message_id'),payload.get('offset',0),payload.get('limit',10000));b=n['body'];m=b['message']
        if n['digest']!=payload.get('digest'):raise Refusal('source_revision_changed','Native text or attribution changed; inspect the source again.')
        if not m['text']:raise Refusal('empty_source','Select a nonempty source passage.',400)
        loc={'kind':'secondbrain_message','path':n['path'],'message_id':m['message_id'],'thread_id':m['thread_id'],'content_digest':n['digest'],'native_content_sha256':m['content_sha256'],'evidence_class':b['evidence_class'],'time_basis':b['time_basis'],'native_recorded_time':m['created_at_source'],'attribution':b['attribution'],'selector':{'start':b['selector']['offset'],'end':b['selector']['offset']+len(m['text']),'limit':b['selector']['limit'],'unit':'unicode_codepoints'},'source':b['source'],'platform':m['platform'],'role':m['role'],'author':m['author_name'],'model':m['model_slug'],'parent_message_id':m['parent_message_id']}
        from .attribution import citation_scope
        loc.update(attribution_profile=n['attribution_profile'],native_digest=n['digest'],citation_scope=citation_scope(SOURCE,m['message_id'],b['selector']['offset'],b['selector']['limit']))
        ev=evidence(SOURCE,m['message_id'],b['thread']['title']+' · '+m['role'],'secondbrain_message',m['text'],loc,None,b['evidence_class'])
        db.execute('INSERT OR IGNORE INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',tuple(encoded(ev[k]) if k=='locator' else ev[k] for k in ['id','source_id','native_id','revision','kind','title','excerpt','locator','observed_at','source_time','truth']))
        app.store.event(db,'evidence.pinned',{'id':ev['id'],'source_id':SOURCE,'native_id':m['message_id']},key)
        return {'ok':True,'id':ev['id'],'scope':SCOPE}
    return app.store.mutation(key,payload,save)
