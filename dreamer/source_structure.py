"""Bounded native relationships and execution events; never invent Turn pairing."""
import json
from .sources import readonly
from .reading import ledger_config, page
from .store import Refusal, encoded

WRAPPERS=('<subagent_notification','<environment_context','# AGENTS.md','<skill>','<skills_instructions>',
          '<developer_instructions','<codex_internal_context','<permissions instructions')


def event_kind(role, attribution='', prefix='', delegated=False, proxy=False):
    if proxy:return 'task_artifact_proxy'
    if role in {'tool','function','toolResult'}:return 'tool_result'
    if role in {'system','developer'}:return 'harness_instruction'
    if role=='user':
        if attribution=='injected_context' or prefix.lstrip().startswith(WRAPPERS):return 'injected_context'
        if delegated:return 'delegated_input'
        if attribution=='operator_attested_human_side':return 'declared_human_input'
        return 'user_origin_unresolved'
    if role=='assistant':return 'assistant_message'
    return 'unknown_native_event'


def anchor(db,mid,conversation='',edition=''):
    m=db.execute('SELECT message_id,source,source_key,native_id,role,attribution,substr(body,1,200) AS prefix,length(body) AS characters,evidence_json FROM corpus_messages WHERE message_id=?',(mid,)).fetchone()
    if not m:raise Refusal('not_found','The exact native message is unavailable.',404)
    m=dict(m);m['evidence']=json.loads(m.pop('evidence_json'))
    if conversation or edition:
        p=db.execute('SELECT * FROM corpus_placements WHERE message_id=? AND conversation_key=? AND edition=?',(mid,conversation,edition)).fetchone()
        if not p:raise Refusal('unknown_placement','Select an exact native conversation and edition.',404)
    else:p=db.execute('SELECT * FROM corpus_placements WHERE message_id=? ORDER BY conversation_key,edition LIMIT 1',(mid,)).fetchone()
    return m,dict(p) if p else None


def codex_anchor(db,m):
    if m['evidence'].get('kind')!='codex_occurrence':return None
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='codex_occurrences'").fetchone():return None
    o=db.execute('SELECT occurrence_id,source_id,native_session_id,line_sha,first_line_number FROM codex_occurrences WHERE occurrence_id=?',(m['evidence'].get('occurrence_id'),)).fetchone()
    if not o:return None
    if o['source_id']!=m['source_key'] or o['line_sha']!=m['evidence'].get('record_sha'):
        raise Refusal('source_revision_changed','The captured occurrence no longer matches its message provenance.')
    return dict(o)


def structure(sources,source,mid,conversation='',edition='',after='',watermark=None,limit=20):
    if type(limit) is not int or not 1<=limit<=40 or not isinstance(after,str) or len(after)>240:
        raise Refusal('query_limit','Use a bounded execution page.',400)
    try:
        line,occ=after.split(':',1) if after else ('-1','');line=int(line)
        if line< -1:raise ValueError()
    except ValueError:raise Refusal('query_limit','Invalid execution cursor.',400)
    with readonly(ledger_config(sources,source)['path']) as db:
        db.execute('BEGIN');m,p=anchor(db,mid,conversation,edition)
        refs='SELECT m.message_id,m.native_id,m.role,m.attribution,length(m.body) AS characters,p.* FROM corpus_placements p JOIN corpus_messages m USING(message_id) WHERE p.conversation_key=? AND p.edition=? AND '
        relations={}
        if p:
            for name,clause,arg in [('parent','m.native_id=?',p['parent_native_id']),('children','p.parent_native_id=?',m['native_id']),('siblings','p.parent_native_id=? AND m.native_id<>?',p['parent_native_id'])]:
                args=[p['conversation_key'],p['edition'],arg]+([m['native_id']] if name=='siblings' else [])
                rows=[dict(r) for r in db.execute(refs+clause+' ORDER BY p.ordinal,m.message_id LIMIT 21',args)]
                relations[name]={'items':rows[:20],'truncated':len(rows)>20}
        # Use the owner's conversation index; a source-wide scan can traverse
        # gigabytes of message pages merely to find one edited identity.
        revisions=[dict(r) for r in db.execute('SELECT DISTINCT m.message_id,m.native_id,m.role,m.attribution,m.source_time,m.recorded_at FROM corpus_placements p JOIN corpus_messages m USING(message_id) WHERE p.conversation_key=? AND m.source=? AND m.source_key=? AND m.native_id=? ORDER BY m.recorded_at,m.message_id LIMIT 21',(p['conversation_key'],m['source'],m['source_key'],m['native_id']))] if p else [{'message_id':mid,'native_id':m['native_id'],'role':m['role'],'attribution':m['attribution'],'source_time':None,'recorded_at':None}]
        native_status=None;end_turn=None;finish_reason=None
        if m['evidence'].get('kind')=='openai_node' and db.execute("SELECT 1 FROM sqlite_master WHERE name='node_revisions'").fetchone():
            e=m['evidence'];r=db.execute("SELECT json_extract(raw_json,'$.message.status'),json_extract(raw_json,'$.message.end_turn'),json_extract(raw_json,'$.message.metadata.finish_details.type') FROM node_revisions WHERE conversation_id=? AND conversation_revision=? AND native_node_id=?",(e.get('conversation_id'),e.get('conversation_revision'),e.get('native_node_id'))).fetchone()
            if r:native_status,end_turn,finish_reason=r
        delegated=bool(m['evidence'].get('parent_session_id'));declaration=None;o=codex_anchor(db,m)
        execution={'available':False,'reason':'This source has no registered captured Codex execution-event route. Message roles and native evidence remain available.'}
        if o:
            # Indexed exact session; never scan all captured headers or load raw payloads here.
            headers=[dict(r) for r in db.execute("SELECT occurrence_id,json_extract(CAST(raw_line AS TEXT),'$.payload.source') AS source_marker,json_extract(CAST(raw_line AS TEXT),'$.payload.parent_thread_id') AS parent_thread FROM codex_occurrences WHERE source_id=? AND native_session_id=? AND record_type='session_meta' ORDER BY first_line_number LIMIT 2",(o['source_id'],o['native_session_id']))]
            declaration=headers[0] if len(headers)==1 else None
            if declaration:
                marker=declaration['source_marker']
                marker=json.loads(marker) if isinstance(marker,str) and marker.startswith('{') else marker
                delegated=delegated or isinstance(marker,dict) and bool(marker.get('subagent'))
            maximum=db.execute('SELECT COALESCE(MAX(rowid),0) FROM codex_occurrences').fetchone()[0]
            if watermark is not None and (type(watermark) is not int or not 0<=watermark<=maximum):raise Refusal('query_limit','Invalid capture watermark.',400)
            mark=maximum if watermark is None else watermark
            rows=[dict(r) for r in db.execute('SELECT occurrence_id,first_line_number,record_type,payload_type,role,source_timestamp,line_sha,native_item_id,length(raw_line) AS bytes FROM codex_occurrences WHERE source_id=? AND native_session_id=? AND rowid<=? AND (first_line_number>? OR (first_line_number=? AND occurrence_id>?)) ORDER BY first_line_number,occurrence_id LIMIT ?',(o['source_id'],o['native_session_id'],mark,line,line,occ,limit+1))]
            for r in rows:
                t=r['payload_type'];r['event_type']='tool_call' if t in {'function_call','custom_tool_call','tool_call'} else 'tool_result' if t in {'function_call_output','custom_tool_call_output','tool_result'} else 'interruption_event' if t in {'turn_aborted','task_aborted'} else 'completion_event' if t in {'task_complete','task_completed','turn_complete'} else 'native_'+str(t or r['record_type'])
            execution={'available':True,'anchor_occurrence':o['occurrence_id'],'source_id':o['source_id'],'session_id':o['native_session_id'],'watermark':mark,'items':rows[:limit],'next_cursor':str(rows[limit-1]['first_line_number'])+':'+rows[limit-1]['occurrence_id'] if len(rows)>limit else None,'scope':'Captured session events in native line order, including mirrors and control events. These are not additional messages or paired Turns. Event completion does not establish human acceptance or completion of every preceding message.'}
        result={'schema':'hapa.dreamer.source-structure.v1','message_id':mid,'source':m['source'],'native_id':m['native_id'],'source_key':m['source_key'],'placement':p,
                'event_type':event_kind(m['role'],m['attribution'],m['prefix'],delegated),'native_role':m['role'],'native_attribution':m['attribution'],'delegated_session':delegated if declaration or m['evidence'].get('parent_session_id') else None,'session_declaration':declaration,
                'empty_text':m['characters']==0,'non_text_parts':m['evidence'].get('non_text_parts'),'native_status':native_status,'end_turn':end_turn,'finish_reason':finish_reason,
                'relations':relations,'revisions':{'items':revisions[:20],'truncated':len(revisions)>20,'scope':'Same source/native identity across captured editions of the selected conversation; without a placement only this exact message is known.'},'execution':execution,
                'meaning':'Source declarations and explicit wrapper markers classify events; they do not authenticate an author. Parent edges are native references; siblings are alternatives, not consecutive replies. Same native ID can have several revisions. Unknown completion remains unknown; empty or opaque content is not a fabricated prompt/response.'}
        if len(encoded(result).encode())>128*1024:raise Refusal('source_limit','Source structure exceeds its 128 KiB response allowance.',413)
        return result


def execution_event(sources,source,mid,occurrence,offset=0,limit=12000):
    page('',0,limit)
    if type(offset) is not int or offset<0:raise Refusal('query_limit','Invalid event offset.',400)
    with readonly(ledger_config(sources,source)['path']) as db:
        db.execute('BEGIN');m,_=anchor(db,mid);o=codex_anchor(db,m)
        if not o:raise Refusal('not_found','No captured execution route for this message.',404)
        row=db.execute('SELECT occurrence_id,source_id,native_session_id,line_sha,first_line_number,record_type,payload_type,role,source_timestamp,length(raw_line) AS bytes,length(CAST(raw_line AS TEXT)) AS characters,substr(CAST(raw_line AS TEXT),?,?) AS text FROM codex_occurrences WHERE occurrence_id=? AND source_id=? AND native_session_id=?',(offset+1,limit,occurrence,o['source_id'],o['native_session_id'])).fetchone()
        if not row:raise Refusal('not_found','The event is outside this exact captured session.',404)
        r=dict(row)
        if offset>r['characters']:raise Refusal('query_limit','Offset exceeds the captured event.',400)
        return {**r,'offset':offset,'limit':limit,'next_offset':offset+limit if offset+limit<r['characters'] else None,'previous_offset':max(0,offset-limit) if offset else None,'offset_unit':'unicode_codepoints','scope':'Exact stored JSON page, inert source evidence. Digest is the native capture declaration; this page does not rehash the full record. No Turn pairing or execution is performed.'}
