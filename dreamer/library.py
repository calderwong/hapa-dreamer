"""Read the existing Ledger Volume campaign. No inference or native writes.

Adapted from the owner's volume_campaign_library, volumes and source-links
contracts. Exact native editions, packet hashes and current withholds govern.
"""
import hashlib
import json
from pathlib import Path
import re
import time
from .sources import readonly,read_json
from .store import Refusal,digest,encoded

POINTER=re.compile(r'HTLN1/(reading:[0-9a-f]{32})/([TE])([0-9]{7})\Z')


def config(sources,source_id):
    cfg=sources.config.get(source_id)
    if not cfg or cfg.get('kind')!='volume_campaign':raise Refusal('source_unavailable','Register the existing native Volume campaign.',404)
    return cfg


def bounded(value,limit=128*1024):
    if len(encoded(value).encode())>limit:raise Refusal('source_limit','Selected whole Library record exceeds the reading budget. Use its native owner.',413)
    return value


def policy(cfg):
    # This registered native policy is required. Missing is not equivalent to no holds.
    data,sha,_=read_json(cfg['withholds_path'],256*1024)
    flags=data.get('interpretation_refs')
    if not isinstance(flags,dict):raise Refusal('source_schema_changed','Native Library withhold policy is invalid.',503)
    return flags,sha


def packet(cfg,entry):
    p=Path(entry['packet_path'])
    if p.is_symlink():raise Refusal('source_route_changed','Native packet symlinks are not admitted.')
    resolved=p.resolve(strict=True)
    if resolved.parent not in {Path(root).resolve(strict=True) for root in cfg['packet_roots']}:
        raise Refusal('source_route_changed','Packet is outside the registered exact native directories.')
    budget=entry.get('packet_budget',100000)
    if budget not in (100000,120000):raise Refusal('source_limit','Unqualified native packet budget.')
    data,sha,_=read_json(resolved,budget)
    if sha!=entry['sha256']:raise Refusal('source_revision_changed','Native frozen packet hash no longer matches.')
    if len(data['chapters'])!=entry['chapter_count'] or len({c['chapter_ref'] for c in data['chapters']})!=len(data['chapters']):
        raise Refusal('source_integrity','Native Chapter membership does not match the frozen packet.')
    return data


def batch(db,cfg,batch_id=None,ordinal=None):
    field='batch_id' if batch_id is not None else 'ordinal';value=batch_id if batch_id is not None else ordinal
    rows=db.execute(f"SELECT batch_id,ordinal,status,entry,claim_entry,result,saved_at FROM batches WHERE {field}=? AND length(CAST(COALESCE(entry,'') AS BLOB))<=131072 AND length(CAST(COALESCE(claim_entry,'') AS BLOB))<=131072 AND length(CAST(COALESCE(result,'') AS BLOB))<=131072 LIMIT 2",(value,)).fetchall()
    if len(rows)!=1:raise Refusal('source_integrity','An exact unique native batch is required.',404)
    row=dict(rows[0])
    for field in ['entry','claim_entry','result']:
        if len((row[field] or '').encode())>128*1024:raise Refusal('source_limit','Native batch exceeds its admitted reading budget.')
    if row['status']!='saved' or not row['result']:raise Refusal('source_unavailable','The native batch has no saved publication.',404)
    result=json.loads(row['result']);entry=json.loads(row['claim_entry'] or row['entry'])
    if result.get('packet_sha256')!=entry['sha256']:raise Refusal('source_integrity','Publication/packet commitment differs.')
    # The owner hashes the result before adding result_ref.
    check={k:v for k,v in result.items() if k!='result_ref'}
    if result.get('result_ref')!='campaign-result:'+digest(check):raise Refusal('source_integrity','Native publication digest does not verify.')
    return row,result,packet(cfg,entry)


def held_chapters(body,flags):
    return {c['chapter_ref'] for c in body['chapters'] if any(i['chapter_ref'] in flags for i in c['interpretations'])}


def inventory(sources,source_id):
    cfg=config(sources,source_id);flags,policy_sha=policy(cfg)
    with readonly(cfg['path']) as db:
        counts={r['status']:r['n'] for r in db.execute('SELECT status,count(*) AS n FROM batches GROUP BY status')}
        row=db.execute('SELECT count(*) AS entries,COALESCE(max(rowid),0) AS watermark FROM catalog').fetchone()
        scope=db.execute("SELECT value FROM meta WHERE key='scope'").fetchone();control=db.execute("SELECT value FROM meta WHERE key='control'").fetchone()
    return {'catalog_entries':row['entries'],'catalog_watermark':row['watermark'],'batches':counts,
        'scope':json.loads(scope[0]) if scope else None,'recorded_control':control[0] if control else 'unknown',
        'withheld_interpretation_references':len(flags),'policy_sha256':policy_sha,
        'trust':'saved provisional synthesis; format validity and author declarations are not factual acceptance',
        'mapping':'native Volume → chapter-level enriched T/E inputs → exact captured reading units; separate from semantic Chapters and Dreamer Narrative Books/Volumes',
        'dispatch':'none; reading does not resume a campaign, model or capture worker'}


def catalog(sources,source_id='turns-library',query='',after=0,watermark=None,limit=12,audit=False):
    if len(query)>300 or after<0 or not 1<=limit<=(200 if audit else 20) or (audit and query):raise Refusal('query_limit','Invalid Library page bounds.',400)
    cfg=config(sources,source_id);flags,policy_sha=policy(cfg);cache={};items=[];scanned=0;cursor=after;deadline=time.monotonic()+2;excluded=[]
    with readonly(cfg['path']) as db:
        high=db.execute('SELECT COALESCE(max(rowid),0) FROM catalog').fetchone()[0]
        watermark=high if watermark is None else watermark
        if type(watermark) is not int or not 0<=watermark<=high or after>watermark:raise Refusal('invalid_watermark','Select an existing native catalog watermark.',400)
        rows=db.execute('SELECT rowid,edition_ref,ordinal FROM catalog WHERE rowid>? AND rowid<=? ORDER BY rowid LIMIT 200',(after,watermark))
        for r in rows:
            if scanned and time.monotonic()>=deadline:break
            cursor=r['rowid'];scanned+=1
            if r['ordinal'] not in cache:cache[r['ordinal']]=batch(db,cfg,ordinal=r['ordinal'])
            row,result,body=cache[r['ordinal']];volume=next((v for v in result['volumes'] if v['edition_ref']==r['edition_ref']),None)
            if not volume:raise Refusal('source_integrity','Catalog points to an absent published edition.')
            held=bool(set(volume['chapter_refs'])&held_chapters(body,flags))
            if held:
                affected_refs=sorted({i['chapter_ref'] for c in body['chapters'] if c['chapter_ref'] in volume['chapter_refs'] for i in c['interpretations'] if i['chapter_ref'] in flags})
                excluded.append({'edition_ref':volume['edition_ref'],'interpretation_refs':affected_refs,'rule':'volume_dependency_guard','reason':'Dreamer conservatively withholds this Volume because it cites an owner-flagged interpretation. This does not establish that the entire Volume is sensitive.'})
                # Do not search sensitive titles/text or disclose them through a hit.
                if query:continue
                item={'edition_ref':volume['edition_ref'],'title':'Source-restricted Volume','restricted':True,'scope':'Native withhold policy affects a cited interpretation.','visibility':excluded[-1]}
            else:
                fields=[volume['title'],volume['scope'],volume['summary']['text'],volume['why_read']['text']]+volume['tags']+volume['categories']+volume['questions']+[c['text'] for c in volume['claims']]+[i.get('summary','') for c in body['chapters'] if c['chapter_ref'] in volume['chapter_refs'] for i in c['interpretations']]
                if query.casefold() not in ' '.join(fields).casefold():continue
                item={k:volume[k] for k in ['edition_ref','title','scope','summary','tags','categories']}
                item.update(chapter_count=len(volume['chapter_refs']),recorded_at=row['saved_at'],batch_id=row['batch_id'],restricted=False)
            items.append({'edition_ref':volume['edition_ref'],'restricted':held} if audit else item)
            if len(items)>=limit:break
    return bounded({'items':items,'watermark':watermark,'next_cursor':cursor if cursor<watermark else None,'scanned_entries':scanned,
        'policy_sha256':policy_sha,'visibility':{'excluded':excluded,'excluded_count':len(excluded),'audit_route':'/v1/dreamer/visibility','scope':'this scanned catalog page only; native policy count is not an affected-Volume count'},'sort':'stable native catalog row order within a frozen watermark',
        'search_scope':'literal full saved Volume and associated Chapter text search; at most 200 entries per request; continue pages for the remaining frozen scope',
        'trust':'unreviewed native synthesis; no source or model execution'})


def read(sources,source_id,ref):
    cfg=config(sources,source_id);flags,policy_sha=policy(cfg)
    with readonly(cfg['path']) as db:
        found=db.execute('SELECT ordinal FROM catalog WHERE edition_ref=?',(ref,)).fetchone()
        if not found:raise Refusal('not_found','Volume is not in this registered campaign; retain its original owner reference.',404)
        row,result,body=batch(db,cfg,ordinal=found[0])
    volume=next((v for v in result['volumes'] if v['edition_ref']==ref),None)
    if not volume:raise Refusal('source_integrity','Published edition is absent.')
    if set(volume['chapter_refs'])&held_chapters(body,flags):raise Refusal('source_restricted','A cited native interpretation is withheld. Original owner records remain preserved.',403)
    return bounded({'edition':volume,'batch_id':row['batch_id'],'recorded_at':row['saved_at'],'provenance':result['provenance'],
        'omissions':result['omissions'],'result_ref':result['result_ref'],'packet_sha256':result['packet_sha256'],
        'policy_sha256':policy_sha,'trust':'unreviewed synthesis of saved enrichments; original-source review is separate'})


def chapter(sources,source_id,batch_id,ref):
    cfg=config(sources,source_id);flags,policy_sha=policy(cfg)
    with readonly(cfg['path']) as db:row,result,body=batch(db,cfg,batch_id=batch_id)
    c=next((c for c in body['chapters'] if c['chapter_ref']==ref),None)
    if not c:raise Refusal('not_found','Chapter input is absent from this pinned packet.',404)
    visible=[]
    for i in c['interpretations']:
        visible.append(i if i['chapter_ref'] not in flags else {'chapter_ref':i['chapter_ref'],'name':'Protected first-pass summary','summary':'Withheld by the source owner.','status':'source_restricted','visibility':{'rule':'native_interpretation_policy','reason':flags[i['chapter_ref']],'audit_route':'/v1/dreamer/visibility'}})
    sources_cfg=sources.config.get(cfg.get('ledger_source',''))
    resolved=[];unique_messages=set();membership=set();complete=True
    if not sources_cfg or sources_cfg.get('kind')!='ledger':raise Refusal('source_unavailable','Exact native Ledger source is not registered.',404)
    if len(c['pointers'])>80:raise Refusal('source_limit','Chapter source list exceeds the admitted pointer bound.')
    with readonly(sources_cfg['path']) as db:
        for pointer in dict.fromkeys(c['pointers']):
            m=POINTER.fullmatch(pointer)
            if not m:resolved.append({'pointer':pointer,'state':'unsupported_pointer'});complete=False;continue
            u=db.execute('SELECT edition,ordinal,source,title,kind,kind_ordinal,message_count FROM reading_units WHERE edition=? AND kind=? AND kind_ordinal=?',(m[1],m[2],int(m[3]))).fetchone()
            if not u:resolved.append({'pointer':pointer,'state':'missing_exact_unit'});complete=False;continue
            rows=list(db.execute('SELECT r.message_id,r.position,m.message_id AS present FROM reading_members r LEFT JOIN corpus_messages m ON m.message_id=r.message_id WHERE r.edition=? AND r.unit_ordinal=? ORDER BY r.position LIMIT 2049',(u['edition'],u['ordinal'])))
            valid=len(rows)==u['message_count'] and 0<len(rows)<=2048 and all(r['present'] for r in rows) and [r['position'] for r in rows]==list(range(1,len(rows)+1))
            if valid:
                ids=tuple(r['message_id'] for r in rows);membership.add(ids);unique_messages.update(ids)
            else:complete=False
            resolved.append({**dict(u),'pointer':pointer,'state':'resolved_membership' if valid else 'partial_membership'})
    return bounded({'chapter':{**c,'interpretations':visible},'sources':resolved,'batch_id':batch_id,'policy_sha256':policy_sha,
        'coverage':{'unique_message_revisions':len(unique_messages),'distinct_ordered_memberships':len(membership),'complete_for_selected_pointers':complete,
            'basis':'exact ordered message revision IDs; repeated model interpretations and equivalent pointer placements are not independent evidence'},
        'dispositions':[d for d in result.get('dispositions',[]) if d['chapter_ref']==ref],
        'scope':'chapter-level enriched T/E input, not an established semantic Chapter; raw source remains separately readable'})
