"""Bounded collector-supplied external citations; no network, workers or raw mirror."""
import ipaddress
import re
from urllib.parse import urlsplit,urlunsplit
from datetime import datetime,timezone
from .store import Refusal,digest,encoded,now
from .service import required_text,unpack
from .review import parse_deadline

KIND='external_research'
SCHEMA='hapa.dreamer.external-citation.v1'
MAX_CITATIONS=32


def public_url(value):
    if not isinstance(value,str) or len(value)>2048 or any(ord(c)<33 for c in value):
        raise Refusal('citation_url','Use a bounded public HTTPS source URL.',400)
    try:
        u=urlsplit(value);host=u.hostname
        if u.scheme!='https' or not host or u.username is not None or u.password is not None or u.port not in {None,443}:raise ValueError()
        host=host.encode('idna').decode('ascii').lower().rstrip('.')
        try:address=ipaddress.ip_address(host)
        except ValueError:
            address=None
            if (len(host)>253 or '.' not in host or host.endswith(('.localhost','.local','.internal'))
                or all(c in '0123456789.' for c in host)
                or any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?',label) for label in host.split('.'))):raise ValueError()
        if address:
            if not address.is_global:raise ValueError()
            if address.version==6:host='['+host+']'
        return urlunsplit(('https',host,u.path or '/',u.query,u.fragment))
    except (ValueError,UnicodeError):raise Refusal('citation_url','Use a public HTTPS URL without credentials or a local address.',400)


def cite(app,p,key):
    """One observation joins an active pass; repeated exact input reuses its identity."""
    from . import research
    def save(db):
        run=research.load(db,p.get('run_id'));m=run['manifest'];rows=research.units(db,run['id']);research.permission(app,db,m,rows)
        if not m['plan']['source_policy']['external_research']:raise Refusal('external_research_out_of_scope','This frozen brief permits local sources only.',403)
        unit=next((u for u in rows if u['id']==p.get('pass_id')),None)
        if run['status']!='running' or not unit or unit['status']!='leased' or unit['result']['attempts'][-1]['id']!=p.get('lease_id'):
            raise Refusal('stale_research_lease','Retain a citation within the exact active research pass.',409)
        attempt=unit['result']['attempts'][-1]
        clock=research.time.time()
        if clock<attempt['started_at'] or clock>=min(attempt['deadline'],parse_deadline(m['deadline']))-m['commit_reserve_seconds']:
            raise Refusal('research_lease_expired','The active pass has no citation commit window remaining; retained evidence stays saved.')
        item=p.get('citation')
        if not isinstance(item,dict):raise Refusal('citation_required','Supply a structured citation.',400)
        url=public_url(item.get('url'))
        fields={k:required_text(item,k,limit) for k,limit in [('title',500),('publisher',300),('author',300),('location',1000),('content',4000),('retention_basis',1000),('primary_source_basis',1000),('applicability',2000),('limitations',2000),('independence_group',500)]}
        content_kind=item.get('content_kind');availability=item.get('availability','available')
        if content_kind not in {'quotation','collector_summary','metadata_only'} or availability not in {'available','retracted','unavailable'}:
            raise Refusal('citation_kind','Declare quotation, collector_summary or metadata_only and the observed availability.',400)
        retrieved=parse_deadline(item.get('retrieved_at'))
        if retrieved>clock+60:raise Refusal('citation_time','Retrieval time cannot be in the future.',400)
        publication=item.get('publication_date');version=item.get('version')
        if publication is not None:
            try:datetime.fromisoformat(publication.replace('Z','+00:00'))
            except (ValueError,TypeError,AttributeError):raise Refusal('citation_publication','Use an ISO publication date or explicit null when unknown.',400)
        if version is not None and (not isinstance(version,str) or not version.strip() or len(version)>300):raise Refusal('citation_version','Use a bounded version or explicit null.',400)
        locator={'schema':SCHEMA,'kind':KIND,'url':url,**{k:v for k,v in fields.items() if k not in {'title','content'}},
            'publication_date':publication,'version':version,'retrieved_at':datetime.fromtimestamp(retrieved,timezone.utc).isoformat(),
            'content_kind':content_kind,'availability':availability,'collector':attempt['worker'],
            'research_run':run['id'],'brief':m['brief'],'source_policy_digest':digest(m['plan']['source_policy']),
            'verification':'Collector-supplied observation; Dreamer did not fetch the URL or independently verify its claims.',
            'content_digest':digest(fields['content'])}
        research.bounded({'title':fields['title'],'content':fields['content'],'locator':locator},32*1024,'External citation observation')
        source='external:'+run['id'];native=url+' # '+fields['location'];revision=digest({'title':fields['title'],'content':fields['content'],'locator':locator})
        eid='ev:'+digest([source,native,revision])[:32]
        if db.execute('SELECT 1 FROM evidence WHERE id=?',(eid,)).fetchone():return {'ok':True,'id':eid,'source_id':source,'reused':True}
        retained=list(db.execute('SELECT id,native_id FROM evidence WHERE source_id=? ORDER BY rowid LIMIT ?',(source,MAX_CITATIONS+1)))
        if len(retained)>=MAX_CITATIONS:raise Refusal('external_citation_limit','This run retains at most 32 citation observations, including revisions. Reuse the saved evidence.',413)
        if research.time.time()>=min(attempt['deadline'],parse_deadline(m['deadline']))-m['commit_reserve_seconds']:
            raise Refusal('research_lease_expired','Citation validation exhausted the commit window; no new observation was saved.')
        at=now()
        db.execute('INSERT INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,source_time,truth) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
            (eid,source,native,revision,KIND,fields['title'],fields['content'],encoded(locator),at,publication,'collector_supplied_external_observation'))
        heads={r['native_id']:r['id'] for r in retained};heads[native]=eid
        body={'record_ids':list(heads.values()),'research_run':run['id'],'scope':'Retained external citations for this frozen research brief; not a website crawl or live freshness check.','observations':len(retained)+1,'network_dispatch':False}
        db.execute('INSERT OR REPLACE INTO sources VALUES(?,?,?,?,?,?)',(source,KIND,'available',digest(body),at,encoded(body)))
        app.store.event(db,'research.external_citation_saved',{'run_id':run['id'],'pass_id':unit['id'],'lease_id':attempt['id'],'evidence_id':eid,'url':url,'availability':availability,'content_kind':content_kind},key)
        return {'ok':True,'id':eid,'source_id':source,'reused':False,'scope':body['scope']}
    return app.store.mutation(key,p,save)


def admitted(e,m):
    loc=e.get('locator',{})
    return (e.get('kind')==KIND and m['plan']['source_policy']['external_research'] is True
        and loc.get('schema')==SCHEMA and loc.get('brief')==m['brief']
        and loc.get('source_policy_digest')==digest(m['plan']['source_policy']))
