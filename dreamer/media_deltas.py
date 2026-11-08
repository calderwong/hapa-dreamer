"""Query-only exact native discovery-page verification."""
import json
from .media_delivery import configuration
from .sources import readonly
from .store import Refusal,digest


def verify_window(app,manifest,receipt):
    window=receipt.get('window')
    if window is None:
        if receipt.get('execution',{}).get('state')=='complete':raise Refusal('media_delta_missing','Completed discovery has no native window.')
        return []
    if (window.get('request_id'),window.get('round'),window.get('page_size'),window.get('max_pages'))!=(manifest['native_request'],manifest['round_id'],manifest['max_items'],manifest['max_pages']):
        raise Refusal('media_delta_membership','The native window differs from its frozen request.')
    if not isinstance(window.get('pages'),list) or len(window['pages'])>manifest['max_pages']:
        raise Refusal('media_delta_membership','Native page membership exceeds the admitted window.')
    _,journal=configuration(app,manifest['lane']);counts={};cursor=window['start_cursor']
    with readonly(journal.parent/'dreamer-deltas.sqlite') as db:
        native=db.execute('SELECT round,start_seq,page_size,max_pages,result FROM windows WHERE request=?',(manifest['native_request'],)).fetchone()
        if not native or tuple(native[:4])!=(manifest['round_id'],cursor,manifest['max_items'],manifest['max_pages']):raise Refusal('media_delta_changed','Native window binding changed.')
        if window.get('window_complete') and (not native[4] or json.loads(native[4])!=window):raise Refusal('media_delta_changed','Native window completion differs from its receipt.')
        for index,ref in enumerate(window['pages']):
            expected=manifest['native_request']+':'+str(index)
            row=db.execute('SELECT substr(result,1,262145) FROM pages WHERE request=?',(expected,)).fetchone()
            if not row or len(row[0].encode())>256*1024:raise Refusal('media_delta_changed','Native committed page is unavailable.')
            page=json.loads(row[0])
            if ref!={'request_id':expected,'digest':digest(page)} or page['round']!=manifest['round_id'] or page['start_cursor']!=cursor or page['frozen_upper']!=window['frozen_upper']:
                raise Refusal('media_delta_changed','Native page chain changed.')
            if len(page['items'])>manifest['max_items']:raise Refusal('media_delta_membership','Native page exceeds its admitted size.')
            actual={s:sum(x['state']==s for x in page['items']) for s in {x['state'] for x in page['items']}}
            if actual!=page['counts']:raise Refusal('media_delta_counts','Native page counts differ from its dispositions.')
            for state,count in actual.items():counts[state]=counts.get(state,0)+count
            cursor=page['cursor']
    if cursor!=window['cursor'] or counts!=window['counts'] or window['round_complete']!=(cursor>=window['frozen_upper']):raise Refusal('media_delta_counts','Native window totals differ from committed pages.')
    # Detailed candidates stay in native pages; never copy a whole population
    # into Dreamer's control DB or claim metadata equals indexed originals.
    return []


def verify_page(app,manifest,receipt):
    if 'max_pages' in manifest:return verify_window(app,manifest,receipt)
    page=receipt.get('page')
    if page is None:
        if receipt.get('execution',{}).get('state')=='complete':raise Refusal('media_delta_missing','Completed discovery has no committed native page.')
        return []
    if not isinstance(page,dict) or page.get('request_id')!=manifest['native_request'] or not isinstance(page.get('items'),list) or len(page['items'])>manifest['max_items']:
        raise Refusal('media_delta_membership','The native discovery page differs from its request.')
    _,journal=configuration(app,manifest['lane']);path=journal.parent/'dreamer-deltas.sqlite'
    with readonly(path) as db:
        row=db.execute('SELECT substr(result,1,262145) FROM pages WHERE request=?',(manifest['native_request'],)).fetchone()
    if not row or len(row[0].encode())>256*1024 or json.loads(row[0])!=page:raise Refusal('media_delta_changed','The saved native cursor/page does not match its receipt.')
    counts={s:sum(x['state']==s for x in page['items']) for s in sorted({x['state'] for x in page['items']})}
    if counts!=page['counts']:raise Refusal('media_delta_counts','Native discovery counts do not match its dispositions.')
    candidates=[]
    with readonly(path) as db:
        for item in page['items']:
            if not item.get('candidate'):continue
            row=db.execute('SELECT uuid,pin,state,substr(metadata,1,16385) FROM candidates WHERE id=?',(item['candidate'],)).fetchone()
            if not row or (row[0],row[1],row[2])!=(item['uuid'],item['metadata_pin'],item['state']) or len(row[3].encode())>16384:
                raise Refusal('media_delta_candidate','The saved native candidate is unavailable or changed.')
            candidates.append({'uuid':item['uuid'],'candidate':item['candidate'],'metadata_pin':row[1],'state':row[2],
                'metadata':json.loads(row[3]),'satisfied':False,'resources':[],'reason':item['reason']})
    return candidates


def window_page(app,run_id,index):
    run=app.run(run_id);manifest=run['manifest']
    if manifest.get('kind')!='media_ingest' or 'max_pages' not in manifest:
        raise Refusal('media_delta_window','Choose a saved metadata window.',400)
    from .media_ingest import permission
    permission(app,manifest)
    receipt=run['media_ingest'].get('receipt') or {}
    verify_window(app,manifest,receipt)
    refs=(receipt.get('window') or {}).get('pages',[])
    if type(index) is not int or not 0<=index<len(refs):raise Refusal('media_delta_page','Choose a committed page.',400)
    _,journal=configuration(app,manifest['lane'])
    with readonly(journal.parent/'dreamer-deltas.sqlite') as db:
        row=db.execute('SELECT substr(result,1,262145) FROM pages WHERE request=?',(refs[index]['request_id'],)).fetchone()
    if not row or len(row[0].encode())>256*1024:raise Refusal('media_delta_changed','Native page unavailable.')
    page=json.loads(row[0]);single={k:v for k,v in manifest.items() if k!='max_pages'}
    single['native_request']=page['request_id']
    resources=verify_page(app,single,{'page':page})
    return {'page':page,'resources':resources,'page_index':index,'run_id':run_id}
