"""Query-only exact native discovery-page verification."""
import json
from .media_delivery import configuration
from .sources import readonly
from .store import Refusal


def verify_page(app,manifest,receipt):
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
