"""Bounded, read-only discovery over native designs; artwork stays owner-held."""
from . import native_cards
from .store import Refusal,digest,encoded

SCAN_LIMIT=64

def search(sources,run_id,*,query='',artwork='',custody='',state='',order='forward',after=0,limit=6,watermark=None):
    if not isinstance(query,str) or len(query)>200 or not isinstance(state,str) or len(state)>80:
        raise Refusal('gallery_query','Use a search phrase of at most 200 characters and a bounded native state.',400)
    if artwork not in {'','saved','pending'} or custody not in {'','recorded','not_recorded'} or order not in {'forward','reverse'}:
        raise Refusal('gallery_filter','Choose a supported artwork, custody and native-order filter.',400)
    if type(after) is not int or after<0 or type(limit) is not int or not 1<=limit<=6:
        raise Refusal('gallery_page','Use a nonnegative offset and one to six results.',400)
    snapshot=native_cards.run(sources,run_id);run,control_hash=snapshot
    config,root=native_cards.config(sources);plan=None
    if run['schema'].endswith('.v1'):
        count=len(run.get('cards',[]))
        if count:plan=native_cards.read_file(root/run_id/'source.json')
        source_hash=plan[1] if plan else None
    else:
        count=run.get('totalCards',0)
        _,source_hash=native_cards.read_file(config['storage_config'],16384)
    if type(count) is not int or count<0:raise Refusal('native_schema_changed','Native design count is invalid.')
    criteria={'query':query.strip(),'artwork':artwork,'custody':custody,'state':state.strip(),'order':order}
    mark=digest({'run':run_id,'control':control_hash,'source':source_hash,'route':config,'criteria':criteria,'limit':limit})
    if watermark and watermark!=mark:raise Refusal('gallery_changed','The native run or search selection changed. Refresh from the beginning; saved runs are unchanged.',409)
    items=[];unavailable=[];cursor=after;scanned=0
    while cursor<count and scanned<SCAN_LIMIT and len(items)<limit:
        ordinal=cursor if order=='forward' else count-1-cursor
        cursor+=1;scanned+=1
        try:d=native_cards.selected(sources,run_id,ordinal,_run=snapshot,_plan=plan)
        except (Refusal,OSError,ValueError) as exc:
            unavailable.append({'ordinal':ordinal,'reason':str(exc)});continue
        image=d.get('artwork');saved=bool(isinstance(image,dict) and image)
        registration=d.get('native_registration') or {};has_custody=bool(isinstance(registration,dict) and registration.get('custody'))
        if artwork and (artwork=='saved')!=saved:continue
        if custody and (custody=='recorded')!=has_custody:continue
        if criteria['state'] and criteria['state']!=d.get('native_state'):continue
        if criteria['query'].casefold() not in encoded(d['draft']).casefold():continue
        items.append({k:d[k] for k in ('ordinal','card_id','revision','state','native_state','missing_fields','existing_design','artwork','artwork_revision','native_registration')}|
                     {'title':d['draft']['name'],'models':d['raw']['models'],'run_id':run_id})
    result={'run_id':run_id,'name':run.get('name',run_id),'items':items,'unavailable':unavailable,'criteria':criteria,'watermark':mark,
            'next_offset':cursor if cursor<count else None,'saved_designs':count,
            'coverage':{'start':after,'end':cursor,'inspected':scanned,'remaining':max(0,count-cursor),'scan_limit':SCAN_LIMIT,
                        'matched_on_page':len(items),'complete':cursor>=count,
                        'consistency':'Native control and source-plan/config revision. V2 Card receipts are read individually at request time; this is not a frozen comparison.'},
            'scope':'Name, description, flavor, abilities, parameters and image prompt; native ordinal order, not creation time. Receipt presence is owner-reported, not image availability or independent custody verification.'}
    if len(encoded(result).encode())>240*1024:raise Refusal('gallery_response_limit','Selected receipt metadata exceeds the response limit; narrow this page.',413)
    return result
