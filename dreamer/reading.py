"""Bounded owner evidence expansion. No writes, subprocesses or model calls."""
import hashlib
import json
from pathlib import Path
from .sources import readonly,read_json,replay_board,FILE_LIMIT,snapshot_schema
from .store import Refusal


def page(text,offset=0,limit=12000):
    if type(offset) is not int or type(limit) is not int or offset<0 or not 1<=limit<=12000:
        raise Refusal('query_limit','Use a nonnegative character offset and 1–12,000 characters.',400)
    if offset>len(text):raise Refusal('offset_outside_source','Offset is beyond the selected source.',400)
    return {'text':text[offset:offset+limit],'offset':offset,'limit':limit,'characters':len(text),
            'next_offset':offset+limit if offset+limit<len(text) else None,
            'previous_offset':max(0,offset-limit) if offset else None,'offset_unit':'unicode_codepoints'}


def ledger_config(sources,source_id):
    cfg=sources.config.get(source_id)
    if not cfg or cfg.get('kind')!='ledger':raise Refusal('source_unavailable','Select a registered native Ledger.',404)
    return cfg


def message(sources,source_id,message_id,offset=0,limit=12000,conversation='',edition=''):
    page('',0,limit)
    if type(offset) is not int or offset<0:raise Refusal('query_limit','Invalid character offset.',400)
    cfg=ledger_config(sources,source_id)
    with readonly(cfg['path']) as db:
        db.execute('BEGIN')
        row=db.execute('SELECT message_id,source,source_key,native_id,role,actor,attribution,model,source_time,title,substr(body,?,?) AS text,length(body) AS characters,evidence_json,recorded_at FROM corpus_messages WHERE message_id=?',(offset+1,limit,message_id)).fetchone()
        if not row:raise Refusal('not_found','Native message revision is unavailable.',404)
        result=dict(row)
        if offset>result['characters']:raise Refusal('offset_outside_source','Offset exceeds the message.',400)
        placements=[dict(r) for r in db.execute('SELECT * FROM corpus_placements WHERE message_id=? ORDER BY conversation_key,edition LIMIT 21',(message_id,))]
        if conversation or edition:
            selected=db.execute('SELECT * FROM corpus_placements WHERE message_id=? AND conversation_key=? AND edition=?',(message_id,conversation,edition)).fetchone()
            if not selected:raise Refusal('unknown_placement','Select an exact native conversation and edition.',404)
            selected=dict(selected)
        else:selected=placements[0] if placements else None
        context=[]
        if selected:
            query='SELECT m.message_id,m.role,m.source_time,substr(m.body,1,240) AS excerpt,p.ordinal,p.parent_native_id,p.current_path FROM corpus_placements p JOIN corpus_messages m ON m.message_id=p.message_id WHERE p.conversation_key=? AND p.edition=? AND '
            args=(selected['conversation_key'],selected['edition'],selected['ordinal'])
            before=[dict(r) for r in db.execute(query+'p.ordinal<=? ORDER BY p.ordinal DESC,m.row_id DESC LIMIT 6',args)]
            after=[dict(r) for r in db.execute(query+'p.ordinal>? ORDER BY p.ordinal,m.row_id LIMIT 5',args)]
            context=list(reversed(before))+after
    result['evidence']=json.loads(result.pop('evidence_json'))
    from .attribution import profile,ledger_commitment
    result={**result,'offset':offset,'limit':limit,'next_offset':offset+limit if offset+limit<result['characters'] else None,
            'previous_offset':max(0,offset-limit) if offset else None,'offset_unit':'unicode_codepoints',
            'owner':'hapa-turns-ledger','pointer':'HTLM1/'+message_id,'placements':placements[:20],'placements_truncated':len(placements)>20,
            'selected_placement':selected,'context':context,'context_basis':'native placement neighborhood; no new pairing or human-authorship inference'}
    result['attribution_profile']=profile(source=result['source'],role=result['role'],author=result['actor'],model=result['model'],basis=result['attribution'],owner='hapa-turns-ledger',event_time=result['source_time'])
    result['native_digest']=ledger_commitment(result)
    return result


def expand(sources,ev,offset=0,limit=12000):
    if ev['kind']=='external_research':
        return {**page(ev['excerpt'],offset,limit),'evidence_id':ev['id'],'verification':'Exact retained collector observation only; original URL is not fetched.','native':ev['locator']}
    cfg=sources.config.get(ev['source_id'])
    if not cfg:raise Refusal('source_unregistered','This source is no longer registered.',403)
    loc=ev['locator'];kind=cfg['kind']
    if ev['kind']=='apple_note':
        from .apple_notes import read
        pinned=read(sources,ev['native_id'],loc['offset'],loc['limit'])
        if pinned['path']!=loc['path'] or pinned['native_digest']!=loc['native_digest']:
            raise Refusal('source_revision_changed','The original Note text changed; the saved passage remains available.')
        current=read(sources,ev['native_id'],offset,limit)
        return {**current,'evidence_id':ev['id'],'verification':'Current native plain text; no rich text or attachment analysis.'}
    if ev['kind']=='secondbrain_message':
        from .secondbrain_chats import message as native_message
        selector=loc['selector'];pinned=native_message(sources,ev['native_id'],selector['start'],selector['limit'])
        if pinned['path']!=loc['path'] or pinned['digest']!=loc['content_digest']:raise Refusal('source_revision_changed','Native chat text or attribution changed; the original citation is retained.')
        current=native_message(sources,ev['native_id'],offset,min(limit,10000))
        return {**page(current['body']['message']['text'],0,min(limit,10000)),'offset':offset,'characters':current['body']['message']['characters'],'next_offset':current['next_offset'],'evidence_id':ev['id'],'verification':current['body']['attribution'],'native':current['body']}
    if ev['kind']=='media_edition':
        from .media_edition import read
        native=read(sources,loc['edition'],loc['after'],loc['limit'],loc['watermark'])
        if native['path']!=loc['path'] or native['digest']!=loc['content_digest']:
            raise Refusal('source_revision_changed','Media reading or review history changed. The saved citation remains available.')
        return {**page(native['text'],offset,limit),'evidence_id':ev['id'],'verification':'Exact saved analysis reading; no original media fetch or new inference.',
                'continuation':{k:native['body'][k] for k in ('edition','next_cursor','watermark','total_observations')}}
    if ev['kind']=='media_observation':
        from .media import read
        from .store import encoded
        native=read(sources,loc['observation_id'])
        if native['path']!=loc['path'] or native['digest']!=loc['content_digest']:
            raise Refusal('source_revision_changed','Media observation, source revision or review history changed. The saved citation remains dated evidence; inspect the current owner record separately.')
        return {**page(encoded(native['body']),offset,limit),'evidence_id':ev['id'],'verification':'Exact native analysis/provenance/review snapshot; original media bytes are not fetched or freshly verified.'}
    if ev['kind']=='native_card':
        return {**page(json.dumps(loc['raw'],ensure_ascii=False,indent=2),offset,limit),'evidence_id':ev['id'],'verification':'Exact pinned structured native output; later owner changes are checked at explicit review, not rewritten into this edition.'}
    if ev['kind']=='semantic_node':
        from .semantic import resolve
        native=resolve(sources,ev['source_id'],loc['pointer'])
        if native['citation_digest']!=loc['content_digest']:raise Refusal('source_revision_changed','Pinned safe semantic projection differs from the current source/controls.')
        return {**page(json.dumps(native,ensure_ascii=False,indent=2),offset,limit),'evidence_id':ev['id'],'verification':'exact selected native summary projection; current field masking and source membership retained'}
    if ev['kind']=='library_volume':
        from .library import read
        record=read(sources,ev['source_id'],loc['edition_ref'])
        from .store import digest
        if digest(record['edition'])!=loc['content_digest']:raise Refusal('source_revision_changed','Pinned native Volume content changed.')
        return {**page(json.dumps(record,ensure_ascii=False,indent=2),offset,limit),'evidence_id':ev['id'],'verification':'exact native edition and publication digest; current owner withhold policy checked'}
    if kind=='volume_campaign':return {**page(ev['excerpt'],offset,limit),'evidence_id':ev['id'],'verification':'saved coverage observation; native Library reader carries exact edition content'}
    if ev['kind']=='turn_message':
        if loc.get('path') and str(Path(cfg['path']).resolve(strict=True))!=loc['path']:
            raise Refusal('source_route_changed','The registered Ledger differs from the exact pinned owner route.')
        placement=loc.get('placement') or {};selector=loc.get('selector',{})
        check=message(sources,ev['source_id'],ev['native_id'],selector.get('start',0),selector.get('limit',12000),placement.get('conversation_key',''),placement.get('edition',''))
        if loc.get('native_digest'):
            if check['native_digest']!=loc['native_digest']:raise Refusal('source_revision_changed','Native passage, attribution or occurrence changed. Preserve the saved citation and inspect/pin the corrected source explicitly.')
        else:
            if check['text'][:len(ev['excerpt'])]!=ev['excerpt'] or any(loc.get(k)!=check.get(k) for k in ['role','actor','model']) or ev['source_time']!=check['source_time'] or loc.get('native_evidence')!=check['evidence']:
                raise Refusal('source_revision_changed','The current source differs from the fields retained by this legacy citation.')
        native=check if offset==check['offset'] and limit==check['limit'] else message(sources,ev['source_id'],ev['native_id'],offset,limit,placement.get('conversation_key',''),placement.get('edition',''))
        return {**native,'evidence_id':ev['id'],'verification':'Exact pinned passage, native attribution and occurrence commitment; full message remains owner-held.' if loc.get('native_digest') else 'Legacy citation: retained passage and recorded fields match; unrecorded attribution cannot be retrospectively verified.'}
    p=Path(cfg['path']).resolve(strict=True)
    if str(p)!=loc.get('path'):raise Refusal('source_route_changed','Registered source route differs from the saved citation.')
    if kind=='document':
        if p.stat().st_size>1024*1024:raise Refusal('source_limit','Document exceeds the 1 MiB reading boundary.')
        with p.open('rb') as f:raw=f.read(1024*1024+1)
        if len(raw)>1024*1024:raise Refusal('source_limit','Document grew beyond its reading boundary.')
        sha=hashlib.sha256(raw).hexdigest();text=raw.decode('utf-8')
    elif kind=='board':
        length=loc.get('byte_length')
        if type(length) is not int or not 0<=length<=FILE_LIMIT:raise Refusal('invalid_locator','The saved board prefix is outside its boundary.')
        with p.open('rb') as f:raw=f.read(length)
        sha=hashlib.sha256(raw).hexdigest()
        if len(raw)!=length or (raw and not raw.endswith(b'\n')):raise Refusal('source_revision_changed','Saved board prefix is no longer available.')
        task=next((t for t in replay_board((json.loads(line) for line in raw.splitlines() if line.strip()),loc.get('projection_version')) if t['id']==loc['task_id']),None)
        if not task:raise Refusal('not_found','Task is absent from the saved event prefix.',404)
        text=json.dumps(task,ensure_ascii=False,indent=2)
    elif kind in {'repository_audit','metrics','media_status'}:
        data,sha,_=read_json(p,256*1024 if kind=='media_status' else FILE_LIMIT)
        if sha!=loc.get('sha256'):raise Refusal('source_revision_changed','The current source differs from the pinned revision. Saved evidence is retained; refresh creates a new observation.')
        snapshot_schema(kind,data)
        if kind=='repository_audit':
            row=next((r for r in data.get('repositories',[]) if str(r.get('id'))==ev['native_id']),None)
            if not row:raise Refusal('not_found','The selected audit record is unavailable.',404)
            git=row.get('git') or {};docs=row.get('docs') or {};runtime=row.get('runtime') or {}
            body={'name':row.get('name'),'owner_root':row.get('path'),'source_revision':git.get('head'),'git_state':git.get('state'),
                  'exists':row.get('exists'),'association':row.get('association'),'root_kind':row.get('root_kind'),
                  'documentation_score':docs.get('score'),'score_meaning':docs.get('score_kind'),'intention':docs.get('declared_status_evidence',[]),
                  'runtime_observation':runtime.get('state'),'source_observed_at':row.get('observed_at'),'runtime_observed_at':data.get('runtime_observed_at'),
                  'scope':'complete declared-status evidence in the selected dated audit; repository source files and runtime are not freshly probed'}
        elif kind=='metrics':
            snapshot=data.get('ecosystem_snapshot') or {};body={k:snapshot.get(k) for k in ['schema','snapshot_date','generated_at','metrics','definitions']}
        else:
            body={k:data[k] for k in ['schema','state','counts','coverage_note','error','source_coverage','last_durable_advance','observed_at','index_recovery','semantic_progress','video_progress','queue_metrics','exceptions'] if k in data}
            cycle=data.get('cycle') or {};body['cycle']={k:cycle[k] for k in ['id','state','deadline','created','updated'] if k in cycle}
        text=json.dumps(body,ensure_ascii=False,indent=2)
    elif kind=='ledger':
        return {**page(ev['excerpt'],offset,limit),'evidence_id':ev['id'],'verification':'saved coverage observation; native editions and messages have separate reader routes'}
    else:raise Refusal('unsupported_expansion','Exact expansion for this adapter is not available.',400)
    if sha!=loc.get('sha256'):raise Refusal('source_revision_changed','The current source differs from the pinned revision. Saved evidence is retained; refresh creates a new observation.')
    return {**page(text,offset,limit),'evidence_id':ev['id'],'source_id':ev['source_id'],'revision':ev['revision'],'source_sha256':sha,
            'verification':'exact saved event prefix' if kind=='board' else 'exact registered source digest; declared projection fields only' if kind!='document' else 'exact registered document digest'}


def editions(sources,source_id,after=0,limit=20):
    if not 1<=limit<=50 or after<0:raise Refusal('query_limit','Invalid edition-page bounds.',400)
    cfg=ledger_config(sources,source_id)
    with readonly(cfg['path']) as db:
        rows=[dict(r) for r in db.execute('SELECT rowid AS cursor,* FROM reading_editions WHERE rowid>? ORDER BY rowid LIMIT ?',(after,limit+1))]
    return {'items':rows[:limit],'next_cursor':rows[limit-1]['cursor'] if len(rows)>limit else None,'owner':'hapa-turns-ledger','mapping':'native reading editions contain provisional T candidates and E execution segments; Dreamer Chapters/Books/Volumes are separate authored collections'}


def units(sources,source_id,edition='latest',kind='',source='',query='',after=0,limit=30):
    if kind not in {'','T','E'} or not 1<=limit<=50 or after<0 or len(query)>300:raise Refusal('query_limit','Invalid unit filter or bounds.',400)
    cfg=ledger_config(sources,source_id)
    with readonly(cfg['path']) as db:
        ed=db.execute('SELECT * FROM reading_editions ORDER BY rowid DESC LIMIT 1').fetchone() if edition=='latest' else db.execute('SELECT * FROM reading_editions WHERE edition=?',(edition,)).fetchone()
        if not ed:raise Refusal('not_found','Native reading edition is unavailable.',404)
        where=['edition=?','ordinal>?'];args=[ed['edition'],after]
        if kind:where.append('kind=?');args.append(kind)
        if source:where.append('source=?');args.append(source)
        if query:
            where.append("title LIKE ? ESCAPE '\\'");args.append('%'+query.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%')
        rows=[dict(r) for r in db.execute('SELECT * FROM reading_units WHERE '+' AND '.join(where)+' ORDER BY ordinal LIMIT ?',args+[limit+1])]
    for row in rows:row['pointer']=f"HTLN1/{row['edition']}/{row['kind']}{row['kind_ordinal']:07d}"
    return {'items':rows[:limit],'next_cursor':rows[limit-1]['ordinal'] if len(rows)>limit else None,'edition':dict(ed),'scope':'native units and attribution; pairing remains provisional','sort':'frozen edition ordinal'}


def unit(sources,source_id,edition,ordinal,after=0,limit=32):
    if ordinal<1 or after<0 or not 1<=limit<=32:raise Refusal('query_limit','Invalid unit/member bounds.',400)
    cfg=ledger_config(sources,source_id)
    with readonly(cfg['path']) as db:
        row=db.execute('SELECT * FROM reading_units WHERE edition=? AND ordinal=?',(edition,ordinal)).fetchone()
        if not row:raise Refusal('not_found','Pinned native unit is unavailable.',404)
        members=[dict(r) for r in db.execute('SELECT r.position,r.source_ordinal,m.message_id,m.role,m.actor,m.attribution,m.model,m.source_time,substr(m.body,1,400) AS excerpt FROM reading_members r JOIN corpus_messages m ON m.message_id=r.message_id WHERE r.edition=? AND r.unit_ordinal=? AND r.position>? ORDER BY r.position LIMIT ?',(edition,ordinal,after,limit+1))]
    return {'unit':dict(row),'members':members[:limit],'next_cursor':members[limit-1]['position'] if len(members)>limit else None,'scope':'native pinned membership; expand selected messages for exact source text'}
