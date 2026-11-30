"""Read captured chat families from their existing Second Brain owner; no imports."""
import json
from pathlib import Path
from .sources import readonly,evidence
from .store import Refusal,digest,encoded
SOURCE='second-brain-chats'
FAMILIES={'notebooklm':'NotebookLM','antigravity':'Antigravity','gemini':'Gemini','chatgpt':'ChatGPT','codex':'Codex','grok':'Grok','hermes':'Hermes','windsurf':'Windsurf','claude':'Claude'}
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
        rows=[dict(r) for r in db.execute("SELECT platform,count(*) AS threads,sum(message_count) AS declared_messages,sum(turn_count) AS derived_turns,max(updated_at) AS imported_update FROM ai_chat_threads GROUP BY platform")]
    return {'families':rows,'scope':SCOPE,'counts':'Native thread declarations; not remote totals or independently recounted messages.'}

def threads(sources,platform='notebooklm',query='',after='',limit=30):
    if platform not in {'',*FAMILIES} or not isinstance(query,str) or len(query)>200 or not isinstance(after,str) or len(after)>200 or type(limit) is not int or not 1<=limit<=50:raise Refusal('query_limit','Choose a supported family and bounded title search.',400)
    _,p=configuration(sources)
    with readonly(p) as db:
        rows=[dict(r) for r in db.execute('SELECT thread_id,platform,substr(title,1,500) AS title,message_count,turn_count,created_at_source,updated_at_source,updated_at FROM ai_chat_threads WHERE (?="" OR platform=?) AND thread_id>? AND instr(lower(title),lower(?))>0 ORDER BY thread_id LIMIT ?',(platform,platform,after,query,limit+1))]
    return {'items':rows[:limit],'next_cursor':rows[limit-1]['thread_id'] if len(rows)>limit else None,'scope':SCOPE,'sort':'Native thread identity; title search, not content search or chronology.'}

def _thread(db,tid):
    r=db.execute('SELECT thread_id,platform,source_id,substr(title,1,500) AS title,model_display,created_at_source,updated_at_source,source_path,source_link,message_count,turn_count,substr(metadata_json,1,8193) AS metadata,length(metadata_json) AS metadata_chars,updated_at FROM ai_chat_threads WHERE thread_id=?',(tid,)).fetchone()
    if not r or r['platform'] not in FAMILIES:raise Refusal('not_found','This conversation is outside the registered source families.',404)
    t=dict(r)
    if (t.pop('metadata_chars') or 0)>8192:raise Refusal('source_limit','Thread provenance exceeds this bounded reader.',413)
    t['metadata']=json.loads(t['metadata'] or '{}')
    t['time_basis']='Notebook creation plus sequence seconds, not observed message times; last-viewed is notebook metadata.' if t['platform']=='notebooklm' else 'Artifact/native recorded times; not verified prompt or discussion event times.'
    return t

def conversation(sources,tid,after=-1,limit=30,view='all'):
    if not isinstance(tid,str) or len(tid)>200 or type(after) is not int or after< -1 or type(limit) is not int or not 1<=limit<=50:raise Refusal('query_limit','Invalid conversation page.',400)
    _,p=configuration(sources)
    with readonly(p) as db:
        db.execute('BEGIN');t=_thread(db,tid)
        # Row IDs are native ingestion order, not event chronology; expose original index/time separately.
        human=" AND role IN ('user','assistant') AND length(trim(content_text))>0" if view=='human' else ''
        technical=db.execute("SELECT count(*) FROM ai_chat_messages WHERE thread_id=? AND (role NOT IN ('user','assistant') OR COALESCE(length(trim(content_text)),0)=0)",(tid,)).fetchone()[0] if view=='human' else 0
        excerpt=4000 if view=='human' else 400
        rows=[dict(r) for r in db.execute('SELECT rowid AS cursor,message_id,role,author_name,content_type,message_index,created_at_source,substr(content_text,1,?) AS excerpt,length(content_text) AS characters FROM ai_chat_messages WHERE thread_id=? AND rowid>?'+human+' ORDER BY rowid LIMIT ?',(excerpt,tid,after,limit+1))]
    return {'thread':t,'items':rows[:limit],'technical_or_empty_messages':technical,'excerpt_limit':excerpt,'next_cursor':rows[limit-1]['cursor'] if len(rows)>limit else None,'order':'Native ingestion row order; original export position and time remain separate. Branches are not flattened into a new Turn.','scope':SCOPE}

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


def content_search(sources,query='',after=0,limit=20,group='turns'):
    """Search owner indexes, or continue a full-text message scan without a mirror."""
    if group=='notes':
        from .apple_notes import search
        return search(sources,query,after,limit)
    if not isinstance(query,str) or len(query)>200 or type(after) is not int or after<0 or not 1<=limit<=40 or group not in {'turns','articles','documents','messages'}:raise Refusal('query_limit','Invalid content search.',400)
    _,p=configuration(sources)
    phrase='"'+query.replace('"','""')+'"'
    with readonly(p) as db:
        if group=='messages':
            # SQL evaluates full text, returning only a useful bounded passage.
            high=db.execute('SELECT max(rowid) FROM ai_chat_messages').fetchone()[0] or 0
            end=min(high,after+2000)
            rows=[dict(r) for r in db.execute('''SELECT m.rowid AS cursor,m.message_id AS id,m.platform,m.role,t.title,
                substr(m.content_text,max(1,instr(lower(m.content_text),lower(?))-160),1200) AS excerpt
                FROM ai_chat_messages m LEFT JOIN ai_chat_threads t ON t.thread_id=m.thread_id
                WHERE m.rowid>? AND m.rowid<=? AND instr(lower(m.content_text),lower(?))>0 ORDER BY m.rowid LIMIT ?''',(query,after,end,query,limit+1))]
            cursor=rows[limit-1]['cursor'] if len(rows)>limit else end
            return {'items':rows[:limit],'next_cursor':cursor if cursor<high else None,'scanned_through':cursor,'total_rows':high,'scope':'Full captured message text across every platform in Second Brain. Scans continue from the returned position; no new capture or index is created.','group':group}
        table,idcol,cols={'turns':('ai_turn_fts','turn_id','thread_title,user_text,response_summary'), 'articles':('article_fts','article_id','title,summary,body_md'), 'documents':('chunk_fts','chunk_id','title,text')}[group]
        fields=cols.split(',')
        if query:
            text_col=3 if group=='turns' else 3 if group=='articles' else 3
            rows=[dict(r) for r in db.execute(f'SELECT rowid,{idcol} AS id,{fields[0]} AS title,snippet({table},{text_col},"",""," … ",70) AS excerpt FROM {table} WHERE {table} MATCH ? ORDER BY rank LIMIT ? OFFSET ?',(phrase,limit+1,after))]
        else:
            rows=[dict(r) for r in db.execute(f'SELECT rowid,{idcol} AS id,{fields[0]} AS title,substr({fields[-1]},1,900) AS excerpt FROM {table} ORDER BY rowid DESC LIMIT ? OFFSET ?',(limit+1,after))]
        for row in rows:
            if group=='turns':
                link=db.execute('SELECT platform,user_message_id,assistant_message_id FROM ai_chat_turns WHERE turn_id=?',(row['id'],)).fetchone()
                row.update(dict(link) if link else {})
        return {'items':rows[:limit],'next_cursor':after+limit if len(rows)>limit else None,'group':group,'scope':{'turns':'Existing Second Brain turn index: user text and response summaries. Use Full messages for complete responses.','articles':'Full text of indexed Second Brain knowledge articles.','documents':'Full text of indexed document chunks.'}[group]}


def content_read(sources,group,identifier,offset=0):
    if group=='notes':
        from .apple_notes import read
        return read(sources,identifier,offset)
    if type(offset) is not int or offset<0:raise Refusal('query_limit','Use a nonnegative reading position.',400)
    if group not in {'articles','documents'} or not isinstance(identifier,str) or len(identifier)>500:raise Refusal('invalid_record','Choose a knowledge article or document result.',400)
    _,p=configuration(sources)
    with readonly(p) as db:
        if group=='articles':r=db.execute('SELECT title,summary,substr(body_md,?,60000) AS text,length(body_md) AS characters FROM wiki_articles WHERE article_id=?',(offset+1,identifier)).fetchone()
        else:r=db.execute('SELECT title,substr(text,?,60000) AS text,length(text) AS characters,item_id FROM chunk_fts WHERE chunk_id=?',(offset+1,identifier)).fetchone()
        if not r:raise Refusal('not_found','This source result is no longer available.',404)
    return {**dict(r),'id':identifier,'group':group,'offset':offset,'next_offset':offset+60000 if r['characters']>offset+60000 else None,'truncated':r['characters']>offset+60000}
