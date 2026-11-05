"""Federated, query-only pages over existing native readers; no search mirror."""
from pathlib import Path
import base64
import json
import time
from . import library, media, secondbrain_chats, semantic
from .store import Refusal, digest, encoded

SOURCES = {
    'turns-ledger': ('ledger', 'Captured discussion messages', 'Hapa Turns Ledger'),
    'photos-catalog': ('media_catalog', 'Photo & video analysis', 'Raw Library Intelligence'),
    'turns-library': ('volume_campaign', 'Native Library Volumes', 'Hapa Turns Ledger'),
    'second-brain-chats': ('secondbrain_chats', 'Captured conversation titles', 'Hapa Second Brain'),
}


def generation(sources, source, mode='exact'):
    """Conservative change detector, not a content digest or immutable snapshot.

    DB/WAL identity, size and nanosecond times detect ordinary native writes and
    replacement without copying/hashing a corpus. Native readers still enforce
    their own identity, policy, transaction and exact-record checks.
    """
    cfg = sources.config.get(source)
    if not cfg or cfg.get('kind') != SOURCES[source][0]:
        raise Refusal('source_unavailable', 'This native source is not registered.', 404)
    path = Path(cfg['path']).resolve(strict=True)
    files = []
    for p in (path, Path(str(path) + '-wal')):
        try:
            st = p.stat()
            files.append([st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns])
        except FileNotFoundError:
            if p == path:raise
            files.append(None)
    policy = semantic.config(sources,source)[2] if mode=='concepts' else library.policy(cfg)[1] if source == 'turns-library' else None
    return digest({'config': cfg, 'files': files, 'policy': policy})


def _page(app, source, query='', after='', watermark=None, limit=12, media_kind='', mode='exact', level='topics'):
    if source not in SOURCES:
        raise Refusal('invalid_source', 'Choose a registered discovery source family.', 400)
    if (not isinstance(query, str) or len(query)>200 or type(limit) is not int or
        not 1<=limit<=20 or not isinstance(after, str) or len(after)>200 or
        media_kind not in {'', 'image', 'video'} or (media_kind and source!='photos-catalog')):
        raise Refusal('query_limit', 'Use a phrase up to 200 characters, a supported media kind and at most 20 results.', 400)
    if source != 'second-brain-chats' and after and (not after.isascii() or not after.isdigit()):
        raise Refusal('invalid_cursor', 'Use the cursor returned by this source.', 400)
    if watermark is not None and (not isinstance(watermark,str) or len(watermark)!=64):
        raise Refusal('invalid_watermark', 'Use the source page watermark.', 400)
    if after and not watermark:
        raise Refusal('watermark_required', 'Continue with the original source watermark, or search again.', 400)
    if mode not in {'exact','concepts'} or level not in semantic.LEVELS or (mode=='concepts' and source!='turns-ledger'):
        raise Refusal('invalid_mode','Concept membership uses the native Ledger hierarchy.',400)
    criteria={'source':source,'q':query,'media_kind':media_kind,'limit':limit,'mode':mode,'level':level}
    before=generation(app.sources,source,mode)
    mark=digest({'criteria':criteria,'generation':before})
    if watermark and watermark!=mark:
        raise Refusal('source_changed', 'This source, policy or query changed. Search again to start a consistent page sequence.')
    cursor=int(after or 0) if source!='second-brain-chats' else after
    items=[];excluded=[]
    if mode=='concepts':
        result=semantic.nodes(app.sources,source,'latest',level,query,cursor,limit)
        for r in result['items']:
            items.append({'id':r['pointer'],'type':'native_concept','title':r['name'],'excerpt':r['summary'],
                'family':level,'actor':result['edition'].get('actor_ref'),'model':result['edition'].get('model_ref'),
                'source_time':None,'recorded_time':result['edition'].get('recorded_at'),
                'time_basis':'Native semantic edition time, not the time of underlying events.',
                'visibility':r['visibility']})
        excluded=[{**notice,'rule_owner':'Dreamer semantic reader','source_owner':'Hapa Turns Ledger',
                   'actor':None,'decision_time':None,'inspected_scope':'selected semantic candidate page'} for notice in result['visibility']['masked_fragments']]
        result.update(next_cursor=result['next_after'],watermark=result['edition']['edition'],sort='native concept ordinal; expand saved semantic memberships, not embedding similarity')
        scope=result['scope'];display_mode='semantic concept membership: literal concept-label/summary lookup, then related-source expansion'
    elif source=='turns-ledger':
        result=app.sources.ledger_search(source,query,cursor,limit)
        for r in result['items']:
            items.append({'id':r['message_id'],'type':'native_message','title':r['title'] or 'Untitled discussion',
                'excerpt':r['excerpt'],'family':r['source'],'actor':r['actor'],'model':r['model'],
                'source_time':r['source_time'],'time_basis':'Native source declaration; missing time remains unknown.',
                'role':r['role'],'attribution':r['attribution']})
        scope=result['scope'];display_mode=result['mode']
    elif source=='photos-catalog':
        result=media.search(app.sources,query,media_kind,cursor,limit=limit)
        from .media_dates import capture_dates
        dates=capture_dates(app.sources,[(r['asset'],r['revision']) for r in result['items']]) if result['items'] else {}
        for r in result['items']:
            items.append({'id':r['id'],'type':'native_media','title':r['rel'].rsplit('/',1)[-1]+' · '+r['kind'],
                'excerpt':r['excerpt'],'family':r['media_kind'],'actor':None,'model':None,
                'source_time':None,'recorded_time':r['created'],'time_basis':'Analysis recorded time and capture metadata are separate; multiple occurrences or unresolved capture dates remain unplaced.',
                'capture_time':dates[(r['asset'],r['revision'])]['capture_time'],'capture_dates':dates[(r['asset'],r['revision'])],
                'asset':r['asset'],'revision':r['revision'],'current_revision':r['current_revision'],
                'start_us':r['start_us'],'end_us':r['end_us']})
        scope=result['scope'];display_mode=result['query_basis']
    elif source=='turns-library':
        result=library.catalog(app.sources,source,query,cursor,limit=limit)
        for r in result['items']:
            if r['restricted']:continue
            items.append({'id':r['edition_ref'],'type':'native_volume','title':r['title'],
                'excerpt':r['summary']['text'][:1600],'family':'provisional_volume','actor':None,'model':None,
                'source_time':None,'recorded_time':r['recorded_at'],'time_basis':'Native publication time; not the time of source events.',
                'tags':r['tags'],'categories':r['categories']})
        excluded=[{**e,'rule_owner':'Dreamer reader policy','source_owner':SOURCES[source][2],
                   'actor':None,'decision_time':None,'inspected_scope':'this native catalog page'} for e in result['visibility']['excluded']]
        scope=result['search_scope']+' '+result['trust'];display_mode='literal title, scope, summary, tags and categories'
    else:
        result=secondbrain_chats.threads(app.sources,'',query,cursor,limit)
        for r in result['items']:
            items.append({'id':r['thread_id'],'type':'native_conversation','title':r['title'] or 'Untitled conversation',
                'excerpt':str(r['message_count'])+' declared captured messages; open the conversation to inspect exact source text.',
                'family':r['platform'],'actor':None,'model':None,'source_time':None,'recorded_time':r['updated_at'],
                'time_basis':'Import update time; source timestamps may be synthetic. Inspect conversation attribution.'})
        scope=result['scope'];display_mode='literal native title only; not message content search'
    if generation(app.sources,source,mode)!=before:
        raise Refusal('source_changed', 'The native index or access policy changed during this read. Search again; this page was discarded.')
    report={'source':source,'title':'Concepts & related sources' if mode=='concepts' else SOURCES[source][1],'owner':SOURCES[source][2],'criteria':criteria,
        'items':items,'next_cursor':str(result['next_cursor']) if result['next_cursor'] is not None else None,
        'watermark':mark,'native_watermark':result.get('watermark'),'scope':scope,'mode':display_mode,'sort':result['sort'],
        'visibility':{'excluded':excluded,'inspected_scope':result.get('scanned_entries',result.get('scanned','native indexed query page')),
            'rule_owner':'Dreamer discovery reader','source_owner':SOURCES[source][2]},
        'pagination':'Conservative DB/WAL generation and policy guard; no persistent native snapshot or global cross-owner ranking.',
        'selection':'Open exact source and pin a passage into saved evidence before freezing a cross-source cohort.'}
    if len(encoded(report).encode())>192*1024:
        raise Refusal('source_limit','The native page exceeds 192 KiB; use a smaller page.',413)
    return report


def search(app, source, query='', after='', watermark=None, limit=12, media_kind='', mode='exact', level='topics', filters=None):
    """Sort a fixed, explicit candidate window without mirroring native indexes.

    Four existing owner pages, at most80 admitted hits/800 owner candidates.
    Recompute that same window for each display page; generation guards refuse
    concurrent changes. The next window is separate, never a global rank claim.
    """
    from .discovery import native_filters, timestamp, UNKNOWN
    f = native_filters({} if filters is None else filters)
    if f == native_filters({}):
        return _page(app,source,query,after,watermark,limit,media_kind,mode,level)
    if source not in SOURCES or type(limit) is not int or not 1<=limit<=20:
        raise Refusal('invalid_search','Choose a supported owner and 1–20 results.',400)
    if not isinstance(after,str) or len(after)>1024:
        raise Refusal('invalid_cursor','Use the returned candidate-window cursor.',400)
    if after and not watermark:
        raise Refusal('watermark_required','Continue with the original native search watermark.',400)
    start='';offset=0;expected_window=''
    if after:
        try:
            if not after.startswith('window:'):raise ValueError()
            cursor=json.loads(base64.urlsafe_b64decode(after[7:].encode()).decode())
            if set(cursor)!={'start','offset','window'}:raise ValueError()
            start=cursor['start'];offset=cursor['offset'];expected_window=cursor['window']
            if not isinstance(start,str) or len(start)>200 or type(offset) is not int or not 0<=offset<80:raise ValueError()
            if not isinstance(expected_window,str) or (offset and len(expected_window)!=64) or (not offset and expected_window):raise ValueError()
        except (ValueError,TypeError,UnicodeError):
            raise Refusal('invalid_cursor','Use the returned candidate-window cursor.',400)
    before=generation(app.sources,source,mode)
    selected={'source':source,'q':query,'media_kind':media_kind,'limit':limit,'mode':mode,'level':level,'filters':f}
    stamp=digest({'criteria':selected,'generation':before,'window_pages':4})
    if watermark is not None and watermark!=stamp:
        raise Refusal('source_changed','Native source, filters or ordering changed. Search again.')
    page_stamp=digest({'criteria':{k:v for k,v in {**selected,'limit':20}.items() if k!='filters'},'generation':before})
    rows=[];excluded=[];pages=[];cursor=start;consumed=0;began=time.monotonic()
    for _ in range(4):
        if time.monotonic()-began>5:
            raise Refusal('source_time_limit','Candidate-window read exceeded five seconds. Narrow the phrase or use native order.')
        page=_page(app,source,query,cursor,page_stamp,20,media_kind,mode,level)
        consumed+=len(encoded(page).encode())
        if consumed>1024*1024:raise Refusal('source_limit','Candidate metadata exceeds1MiB.',413)
        rows.extend(page['items']);excluded.extend(page['visibility']['excluded'])
        pages.append({'after':cursor,'inspected_scope':page['visibility']['inspected_scope']})
        next_cursor=page['next_cursor']
        if next_cursor is None:break
        if next_cursor==cursor:raise Refusal('source_stalled','Native cursor did not advance; no automatic retry.')
        cursor=next_cursor
    if generation(app.sources,source,mode)!=before:
        raise Refusal('source_changed','Native source changed during candidate collection. Search again.')
    window_stamp=digest({'items':rows,'excluded':excluded,'next':next_cursor})
    if expected_window and expected_window!=window_stamp:
        raise Refusal('search_changed','The bounded owner candidate window changed. Search again; no display continuation was substituted.')
    facets={k:set() for k in ['family','actor','model','tag']};matches=[];unknown=0
    for row in rows:
        values={k:([v for v in row.get('tags',[]) if isinstance(v,str)] if k=='tag' else [row[k]] if isinstance(row.get(k),str) and row[k] else []) for k in facets}
        for k in facets:facets[k].update(values[k] or [UNKNOWN])
        if any(f[k] and f[k] not in (values[k] or [UNKNOWN]) for k in facets):continue
        value=row.get(f['date_kind']);date=timestamp(value) if not isinstance(value,bool) else None
        if date is None:unknown+=1
        if f['from'] or f['to']:
            if date is None or (f['from'] and date[:10]<f['from']) or (f['to'] and date[:10]>f['to']):continue
        item={**row,'sort_time':date}
        phrase=query.casefold();title=row['title'].casefold();body=row['excerpt'].casefold()
        item['literal_relevance']=0 if not phrase else (100 if title==phrase else 50 if phrase in title else 0)+min(body.count(phrase),20)
        matches.append(item)
    if f['sort']!='native':matches.sort(key=lambda r:(r['type'],r['id']))
    if f['sort']=='title':matches.sort(key=lambda r:r['title'].casefold())
    elif f['sort']=='relevance':matches.sort(key=lambda r:r['literal_relevance'],reverse=True)
    elif f['sort'] in {'newest','oldest'}:
        known=[r for r in matches if r['sort_time'] is not None];missing=[r for r in matches if r['sort_time'] is None]
        known.sort(key=lambda r:r['sort_time'],reverse=f['sort']=='newest');matches=known+missing
    def continuation(start,offset):
        return 'window:'+base64.urlsafe_b64encode(encoded({'start':start,'offset':offset,'window':window_stamp if offset else ''}).encode()).decode()
    following=continuation(start,offset+limit) if offset+limit<len(matches) else continuation(next_cursor,0) if next_cursor is not None else None
    report={**page,'criteria':selected,'items':matches[offset:offset+limit],'next_cursor':following,'watermark':stamp,
        'sort':f['sort']+' within the declared candidate window only; no global or cross-owner ordering',
        'facets':{k:sorted(v) for k,v in facets.items()},
        'candidate_window':{'start':start,'digest':window_stamp,'native_pages':pages,'admitted_hits':len(rows),'matching_hits':len(matches),
            'unknown_dates_before_date_filter':unknown,'has_later_native_candidates':next_cursor is not None,
            'serialized_input_bytes':consumed,'display_offset':offset},
        'date_meaning':'source_time is a native source declaration. recorded_time is publication/import/analysis time. capture_time is the lower bound of a compatible native media capture precision interval; multi-occurrence files, rejected/conflicting/unzoned metadata remain unknown. UTC days, unknowns last and excluded by ranges; equal or overlapping intervals do not prove capture order.',
        'filter_meaning':'Exact declared metadata within this candidate window only; __unknown__ means absent metadata. No inferred actor/model/tag. Literal relevance uses title and returned excerpt, not full-text semantic ranking.',
        'visibility':{**page['visibility'],'excluded':list({digest(e):e for e in excluded}.values()),'inspected_scope':pages},
        'pagination':'Same candidate window is recomputed under its generation guard for display pages. Subsequent windows retain native order, not global rank; changed sources refuse continuation.'}
    if len(encoded(report).encode())>192*1024:raise Refusal('source_limit','Filtered native page exceeds192KiB.',413)
    return report
