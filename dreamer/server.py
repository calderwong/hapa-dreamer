"""Single-process, loopback-only HTTP facade; startup and GETs never dispatch work."""
from __future__ import annotations
import hmac
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import secrets
import select
import time
from urllib.parse import parse_qs, urlsplit
from . import __version__
from .service import Dreamer
from .store import Refusal
from . import reading, secondbrain_chats, human, metrics, node_status
from . import library, card_library
from . import truth, truth_overview, whole_coverage
from . import work
from . import visibility, lineage, board_delivery
from . import semantic
from . import research, knowledge, knowledge_withdrawal, discovery, native_discovery, discussions, narrative, capture
from . import capture_plan, card_owner, native_cards, artwork, comparison, card_control, card_custody, card_execution, capture_execution

APP_ROOT=Path(__file__).resolve().parents[1]
STATIC={'/':('index.html','text/html; charset=utf-8'),'/app.js':('app.js','text/javascript; charset=utf-8'),'/style.css':('style.css','text/css; charset=utf-8')}
STATIC['/narrative.js']=('narrative.js','text/javascript; charset=utf-8')
STATIC['/navigation.js']=('navigation.js','text/javascript; charset=utf-8')
STATIC['/discovery.js']=('discovery.js','text/javascript; charset=utf-8')
STATIC['/discussions.js']=('discussions.js','text/javascript; charset=utf-8')
STATIC['/cycles.js']=('cycles.js','text/javascript; charset=utf-8')
STATIC['/secondbrain.js']=('secondbrain.js','text/javascript; charset=utf-8')
STATIC['/media.js']=('media.js','text/javascript; charset=utf-8')
STATIC['/mining.js']=('mining.js','text/javascript; charset=utf-8')
STATIC['/cultivation.js']=('cultivation.js','text/javascript; charset=utf-8')
STATIC['/workflows.js']=('workflows.js','text/javascript; charset=utf-8')
STATIC['/reading.js']=('reading.js','text/javascript; charset=utf-8')
STATIC['/library.js']=('library.js','text/javascript; charset=utf-8')
STATIC['/intentions.js']=('intentions.js','text/javascript; charset=utf-8')
STATIC['/work.js']=('work.js','text/javascript; charset=utf-8')
STATIC['/lineage.js']=('lineage.js','text/javascript; charset=utf-8')
STATIC['/visibility.js']=('visibility.js','text/javascript; charset=utf-8')
STATIC['/board-delivery.js']=('board-delivery.js','text/javascript; charset=utf-8')
STATIC['/comparison.js']=('comparison.js','text/javascript; charset=utf-8')
STATIC['/artwork.js']=('artwork.js','text/javascript; charset=utf-8')
STATIC['/native-cards.js']=('native-cards.js','text/javascript; charset=utf-8')
STATIC['/card-owner.js']=('card-owner.js','text/javascript; charset=utf-8')
STATIC['/knowledge.js']=('knowledge.js','text/javascript; charset=utf-8')
STATIC['/research.js']=('research.js','text/javascript; charset=utf-8')
STATIC['/watches.js']=('watches.js','text/javascript; charset=utf-8')
STATIC['/story.js']=('story.js','text/javascript; charset=utf-8')
STATIC['/semantic.js']=('semantic.js','text/javascript; charset=utf-8')
STATIC['/truth.js']=('truth.js','text/javascript; charset=utf-8')
STATIC['/card-library.js']=('card-library.js','text/javascript; charset=utf-8')
STATIC['/card-library.css']=('card-library.css','text/css; charset=utf-8')
STATIC['/human.js']=('human.js','text/javascript; charset=utf-8')
STATIC['/human.css']=('human.css','text/css; charset=utf-8')
STATIC['/metrics-series.js']=('metrics-series.js','text/javascript; charset=utf-8')
STATIC['/protocol-inventory.js']=('protocol-inventory.js','text/javascript; charset=utf-8')
STATIC['/protocol-inventory.css']=('protocol-inventory.css','text/css; charset=utf-8')
STATIC['/protocol-guide.js']=('protocol-guide.js','text/javascript; charset=utf-8')
STATIC['/protocol-guide.css']=('protocol-guide.css','text/css; charset=utf-8')
STATIC['/metrics-ecosystem.js']=('metrics-ecosystem.js','text/javascript; charset=utf-8')
STATIC['/execution-flow.js']=('execution-flow.js','text/javascript; charset=utf-8')
STATIC['/execution-flow.css']=('execution-flow.css','text/css; charset=utf-8')
STATIC['/repository-assessment.js']=('repository-assessment.js','text/javascript; charset=utf-8')
STATIC['/metrics.js']=('metrics.js','text/javascript; charset=utf-8')
STATIC['/metrics.css']=('metrics.css','text/css; charset=utf-8')
STATIC['/transport.js']=('transport.js','text/javascript; charset=utf-8')
STATIC['/vendor/marked.umd.js']=('vendor/marked.umd.js','text/javascript; charset=utf-8')
STATIC['/markdown.js']=('markdown.js','text/javascript; charset=utf-8')
STATIC['/node-status.js']=('node-status.js','text/javascript; charset=utf-8')


class Server(HTTPServer):
    allow_reuse_address=True  # Rebind after a clean restart; never SO_REUSEPORT.
    request_queue_size=8
    def __init__(self,address,data):
        if address[0]!='127.0.0.1':raise Refusal('loopback_required','Only literal 127.0.0.1 is supported.',400)
        self.app=Dreamer(data)
        # Read-only readiness; explicit CLI init creates schema/credentials.
        self.app.capabilities()
        with self.app.store.connect() as db:
            schema=db.execute('SELECT value FROM meta WHERE key="schema"').fetchone()
            if not schema or schema[0]!='hapa.dreamer.v1':raise Refusal('schema_mismatch','The existing store needs an explicit owner migration.',503)
        self.token=(self.app.store.root/'api-token').read_text().strip()
        if len(self.token)<32:raise Refusal('credential_missing','Initialize a valid local API credential.',503)
        self.sessions={}
        self.metrics_observer=metrics.Observer(self.app)
        self.node_observer=node_status.Observer(self.app)
        self.execution=card_execution.Execution(self.app)
        self.capture_execution=capture_execution.Execution(self.app)
        from .cycle_execution import Coordinator
        self.cycle_execution=Coordinator(self.app,self.capture_execution,self.execution)
        from .cycle_driver import Driver
        self.cycle_driver=Driver(self.cycle_execution)
        super().__init__(address,Handler)
        self.authority='127.0.0.1:'+str(self.server_address[1])
        self.origin='http://'+self.authority
    def service_actions(self):
        from .background_budget import budget
        self.execution.poll()
        self.capture_execution.poll()
        try:
            with budget():self.node_observer.poll()
        except Exception as exc:
            self.node_observer.last_error=str(exc)[:500]
            self.node_observer.next_poll=time.monotonic()+300
        # Serve queued browser requests before admitting another measurement unit.
        if not select.select([self.socket],[],[],0)[0]:
            self.cycle_driver.poll()
            try:
                with budget():self.metrics_observer.poll()
                with budget():card_library.poll(self.app)
            except Exception as exc:
                self.metrics_observer.last_error=str(exc)[:1000]
                self.metrics_observer.next_poll=time.monotonic()+300
    def server_close(self):
        try:
            try:self.execution.close()
            finally:
                try:self.capture_execution.close()
                finally:self.node_observer.close()
        finally:super().server_close()
    def get_request(self):
        sock,addr=super().get_request();sock.settimeout(5);return sock,addr


class Handler(BaseHTTPRequestHandler):
    server_version='HapaDreamer'
    sys_version=''
    protocol_version='HTTP/1.0'
    def log_message(self,*args):pass

    def respond(self,status,data,ctype='application/json; charset=utf-8',headers=None):
        body=data if isinstance(data,bytes) else json.dumps(data,ensure_ascii=False,separators=(',',':')).encode()
        self.send_response(status)
        self.send_header('Content-Type',ctype);self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        for k,v in (headers or {}).items():self.send_header(k,v)
        self.end_headers();self.wfile.write(body)

    def host_gate(self):
        if self.headers.get('Host')!=self.server.authority:raise Refusal('host_rejected','Exact loopback authority required.',403)

    def first_party(self):
        return self.headers.get('Origin')==self.server.origin and self.headers.get('Sec-Fetch-Site')=='same-origin' and self.headers.get('X-Hapa-Intent')=='dreamer-ui'

    def authenticate(self,mutation=False):
        authorization=self.headers.get('Authorization','')
        if authorization.startswith('Bearer ') and hmac.compare_digest(authorization[7:],self.server.token):
            if self.headers.get('Origin') is not None:raise Refusal('browser_bearer_rejected','Browser requests must use a private session.',403)
            return
        cookie=SimpleCookie()
        try:cookie.load(self.headers.get('Cookie',''))
        except Exception:raise Refusal('auth_required','Session required.',401)
        sid=cookie.get('hapa_dreamer')
        if not sid or self.server.sessions.get(sid.value,0)<time.monotonic():raise Refusal('auth_required','Session expired or missing; no action was dispatched.',401)
        if mutation and not self.first_party():raise Refusal('csrf_rejected','First-party mutation required.',403)

    def body(self):
        if self.headers.get('Transfer-Encoding'):raise Refusal('body_encoding','Transfer encoding is not supported.',400)
        try:size=int(self.headers.get('Content-Length','0'))
        except ValueError:raise Refusal('invalid_length','Invalid Content-Length.',400)
        if size<0 or size>256*1024:raise Refusal('body_limit','Body exceeds 256 KiB.',413)
        if self.headers.get('Content-Type','').split(';')[0]!='application/json':raise Refusal('json_required','JSON request required.',415)
        raw=self.rfile.read(size)
        if len(raw)!=size:raise Refusal('partial_body','Request body is incomplete.',400)
        try:result=json.loads(raw)
        except (ValueError,UnicodeDecodeError):raise Refusal('invalid_json','Invalid JSON.',400)
        if not isinstance(result,dict):raise Refusal('invalid_body','Request body must be an object.',400)
        return result

    def do_GET(self):self.handle_request(False)
    def do_POST(self):self.handle_request(True)

    def handle_request(self,mutation):
        try:
            self.host_gate();url=urlsplit(self.path);path=url.path;q=parse_qs(url.query)
            param=lambda key,default='':q.get(key,[default])[0]
            if not mutation and path=='/health':return self.respond(200,{'ok':True,'owner':'hapa-dreamer','version':__version__,'stage':'prototype','dispatch':'explicit-saved-cycle-only','cycle_driver':'held' if self.server.cycle_driver.fault else 'available'})
            if not mutation and path in STATIC:
                name,ctype=STATIC[path];return self.respond(200,(APP_ROOT/'web'/name).read_bytes(),ctype)
            if mutation and path=='/v1/session':
                if not self.first_party() or self.headers.get('Content-Length','0')!='0':raise Refusal('session_rejected','Empty-body first-party session request required.',403)
                self.server.sessions={k:v for k,v in self.server.sessions.items() if v>time.monotonic()}
                if len(self.server.sessions)>=32:raise Refusal('session_limit','Local session capacity reached.',429)
                sid=secrets.token_urlsafe(32);self.server.sessions[sid]=time.monotonic()+1800
                return self.respond(200,{'ok':True,'expires_in_seconds':1800},'application/json; charset=utf-8',{'Set-Cookie':f'hapa_dreamer={sid}; HttpOnly; SameSite=Strict; Path=/; Max-Age=1800'})
            self.authenticate(mutation)
            app=self.server.app
            if not mutation:
                if path=='/v1/dreamer/native-cards/artwork':return self.respond(200,artwork.read(app,param('run_id'),int(param('ordinal','0')),param('revision')),'image/png')
                elif path=='/capabilities':result=app.capabilities()
                elif path=='/v1/dreamer/agent-work':
                    from . import agent_work
                    result=agent_work.history(app,param('run_id'),int(param('step')),int(param('after','0')),int(param('limit','8')),param('watermark') or None) if param('history')=='1' else agent_work.read(app,param('run_id'),int(param('step')))
                elif path=='/v1/dreamer/repositories':
                    from .repository_census import read as read_census
                    result=read_census(app,param('q'),param('kind'),param('context'),param('association'),int(param('after','0')),int(param('limit','50')))
                elif path=='/v1/dreamer/execution-flow':
                    from .execution_flow import view
                    result=view(app,param('run'),int(param('after','0')),int(param('limit','30')))
                elif path=='/v1/dreamer/node-status':
                    result=node_status.read(app,param('path') or None)
                    result['observer_error']=self.server.node_observer.last_error
                    result['checking_path']=self.server.node_observer.path if self.server.node_observer.child else None
                    from .store import digest
                    version=digest({k:v for k,v in result.items() if k!='read_at'})
                    if param('watermark')==version:result={'unchanged':True,'watermark':version}
                    else:result['watermark']=version
                elif path=='/v1/dreamer/cycles/media-backlog':
                    from .cycle_media_backlog import detail
                    result=detail(app,param('run_id'),int(param('offset','0')),int(param('limit','50')))
                elif path=='/v1/dreamer/repository-assessments':
                    from .repository_assessment import read as read_assessments
                    result=read_assessments(app,param('q'),param('origin'),param('protocol'),param('documentation'),int(param('after','0')),int(param('limit','50')),param('path') or None)
                elif path=='/v1/dreamer/card-library':
                    result=card_library.query(app,**{k:param(k) for k in ['q','source','type','media','value']},view=param('view','cards'),order=param('order','content'),after=int(param('after','0')),limit=int(param('limit','24')))
                    result['observer_enabled']=metrics.enabled(app)
                elif path=='/v1/dreamer/card-library/detail':
                    result=card_library.detail(app,param('id'))
                elif path=='/v1/dreamer/card-library/image':
                    raw,mime=card_library.image(app,param('id'),int(param('ordinal','0')))
                    return self.respond(200,raw,mime,{'X-Content-Type-Options':'nosniff'})
                elif path=='/v1/dreamer/protocols/inventory':
                    from .protocol_inventory import overview
                    result=overview(param('watermark'),param('media_watermark'))
                elif path=='/v1/dreamer/protocols/families':
                    from .protocol_inventory import catalog
                    result=catalog(**{k:param(k) for k in ['q','role','category','reviewed','flag','source','id','watermark','media']},order=param('order','priority'),after=int(param('after','0')),limit=int(param('limit','24')))
                elif path=='/v1/dreamer/protocols/history':
                    from .protocol_history import history
                    result=history(app.sources,param('id'),param('watermark'))
                elif path=='/v1/dreamer/protocols/history/mentions':
                    from .protocol_history import mentions
                    result=mentions(app.sources,param('id'),int(param('after','0')),int(param('limit','12')))
                elif path=='/v1/dreamer/protocols/media':
                    from .protocol_media import gallery
                    result=gallery(param('id'),int(param('after','0')),int(param('limit','12')),param('refresh')=='1')
                elif path=='/v1/dreamer/protocols/media/image':
                    from .protocol_media import image
                    raw,mime=image(param('asset'),param('revision'))
                    return self.respond(200,raw,mime,{'Content-Disposition':'inline','X-Content-Type-Options':'nosniff'})
                elif path=='/v1/dreamer/protocols/review':
                    from .protocol_inventory import review
                    result=review()
                elif path=='/v1/dreamer/protocols/article':
                    from .protocol_guide import article
                    result=article(app,param('id'),int(param('offset','0')))
                elif path=='/v1/dreamer/protocols/source':
                    from .protocol_sources import source
                    result=source(param('id'),int(param('ordinal','0')),param('resolved')=='1',int(param('offset','0')),param('digest'),param('watermark'))
                elif path=='/v1/dreamer/metrics/entity':result=metrics.entity_history(app,param('group'),param('id'))
                elif path=='/v1/dreamer/metrics':
                    result=metrics.get(app,param('group') or None,param('q'),int(param('after','0')),int(param('limit','50')))
                    result['observer_error']=self.server.metrics_observer.last_error
                elif path=='/v1/dreamer/card-runs/compare':result=comparison.compare(app,param('left'),param('right'),int(param('after','0')))
                elif path=='/v1/dreamer/native-cards/gallery':
                    from . import gallery
                    result=gallery.search(app.sources,param('run_id'),query=param('q'),artwork=param('artwork'),custody=param('custody'),state=param('state'),order=param('order','forward'),after=int(param('after','0')),limit=int(param('limit','6')),watermark=param('watermark') or None)
                elif path=='/v1/dreamer/native-cards/runs':result=native_cards.catalog(app.sources,param('after',''))
                elif path=='/v1/dreamer/native-cards/designs':result=native_cards.designs(app.sources,param('run_id'),int(param('after','0')),int(param('limit','12')))
                elif path=='/v1/dreamer/native-cards/design':result=native_cards.inspect(app,param('run_id'),int(param('ordinal','0')))
                elif path=='/v1/dreamer/overview':result=app.overview()
                elif path=='/v1/dreamer/narrative':result=narrative.catalog(app,param('kind'),param('layer'),int(param('after','0')),int(param('limit','30')),param('watermark') or None)
                elif path=='/v1/dreamer/narrative/current':result=narrative.current(app)
                elif path=='/v1/dreamer/narrative/detail':result=narrative.detail(app,param('id'),int(param('revision')) if param('revision') else None)
                elif path=='/v1/dreamer/narrative/coverage':result=narrative.coverage_page(app,param('id'),int(param('revision','0')),int(param('after','0')),int(param('limit','40')))
                elif path=='/v1/dreamer/narrative/changes':result=narrative.changes(app,int(param('after','0')))
                elif path=='/v1/dreamer/discovery':result=discovery.search(app,{k:param(k) for k in discovery.FIELDS if k in q},int(param('after','0')),int(param('limit','30')),param('watermark') or None)
                elif path=='/v1/dreamer/discovery/native':result=native_discovery.search(app,param('source'),param('q'),param('after'),param('watermark') or None,int(param('limit','12')),param('media_kind'),param('mode','exact'),param('level','topics'),{k:param(k) for k in discovery.NATIVE_FILTER_FIELDS if k in q})
                elif path=='/v1/dreamer/discovery/saved':result=discovery.saved(app,int(param('before')) if param('before') else None)
                elif path=='/v1/dreamer/discussions/related':result=discussions.suggestions(app,param('anchor'),int(param('after','0')),int(param('limit','20')),param('watermark') or None)
                elif path=='/v1/dreamer/discovery/detail':result=discovery.detail(app,param('id'))
                elif path=='/v1/dreamer/coverage':result=app.source_coverage()
                elif path=='/v1/dreamer/capture':result=capture.status(app.sources,param('source','turns-ledger'))
                elif path=='/v1/dreamer/capture/recovery':result=capture.recovery_status(capture.configuration(app.sources,param('source','turns-ledger')))
                elif path=='/v1/dreamer/metrics/control':result=metrics.control(app,body.get('action'),body.get('group'))
                elif path=='/v1/dreamer/capture/preview':result=capture_plan.latest(app)
                elif path=='/v1/dreamer/capture/execution':result=capture_execution.latest(app)
                elif path=='/v1/dreamer/capture/events':result=capture.events(app.sources,param('source','turns-ledger'),param('run'),int(param('after','0')),int(param('watermark')) if param('watermark') else None)
                elif path=='/v1/dreamer/lineage':result=lineage.audit(app,int(param('after','0')),int(param('limit','40')),param('watermark') or None,param('affected','true')!='false')
                elif path=='/v1/dreamer/lineage/detail':result=lineage.detail(app,{'kind':param('kind'),'id':param('id'),'revision':int(param('revision')) if param('revision') else None})
                elif path=='/v1/dreamer/lineage/history':result=lineage.history(app,int(param('before')) if param('before') else None)
                elif path=='/v1/dreamer/lineage/event':result=lineage.event_detail(app,int(param('seq')))
                elif path=='/v1/dreamer/visibility':result=visibility.snapshot(app)
                elif path=='/v1/dreamer/visibility/history':result=visibility.history(app,int(param('before')) if param('before') else None)
                elif path=='/v1/dreamer/visibility/observation':result=visibility.history_detail(app,int(param('seq','0')))
                elif path=='/v1/dreamer/human/history':result=human.history(app)
                elif path=='/v1/dreamer/ecosystem/work':
                    from .ecosystem import portfolio
                    result=portfolio(app,param('q'),param('project'),param('state'),int(param('after','0')),int(param('limit','40')))
                elif path=='/v1/dreamer/content/search':result=secondbrain_chats.content_search(app.sources,param('q'),int(param('after','0')),int(param('limit','20')),param('group','turns'))
                elif path=='/v1/dreamer/content/read':result=secondbrain_chats.content_read(app.sources,param('group'),param('id'),int(param('offset','0')))
                elif path=='/v1/dreamer/work/boards':result=work.boards(app)
                elif path=='/v1/dreamer/work':result=work.diagnose(app,param('source'),param('q'),int(param('after','0')),int(param('limit','40')),param('watermark') or None,param('issue'))
                elif path=='/v1/dreamer/work/proposal-check':result=work.check_proposal(app,param('id'),int(param('revision')) if param('revision') else None)
                elif path=='/v1/dreamer/truth/coverage':result=whole_coverage.view(app,int(param('after','0')))
                elif path=='/v1/dreamer/truth/selection':result=whole_coverage.selection(app,param('run'),int(param('after','0')))
                elif path=='/v1/dreamer/truth/overview':result=truth_overview.view(app,param('watermark') or None)
                elif path=='/v1/dreamer/truth/guide':result=truth_overview.guide(param('source'))
                elif path=='/v1/dreamer/truth/sources':result=truth.registry(app)
                elif path=='/v1/dreamer/truth':result=truth.catalog(app,param('q'),int(param('after','0')),int(param('limit','24')),param('watermark') or None)
                elif path=='/v1/dreamer/truth/entity':result=truth.detail(app,param('evidence'))
                elif path=='/v1/dreamer/library':result=library.catalog(app.sources,param('source','turns-library'),param('q'),int(param('after','0')),int(param('watermark')) if param('watermark') else None,int(param('limit','12')))
                elif path=='/v1/dreamer/library/volume':result=library.read(app.sources,param('source','turns-library'),param('ref'))
                elif path=='/v1/dreamer/library/chapter':result=library.chapter(app.sources,param('source','turns-library'),param('batch'),param('ref'))
                elif path=='/v1/dreamer/semantic/editions':result=semantic.editions(app.sources,param('source','turns-ledger'),int(param('before')) if param('before') else None)
                elif path=='/v1/dreamer/semantic/nodes':result=semantic.nodes(app.sources,param('source','turns-ledger'),param('edition','latest'),param('level','libraries'),param('q'),int(param('after','0')),int(param('limit','20')))
                elif path=='/v1/dreamer/semantic/node':result=semantic.resolve(app.sources,param('source','turns-ledger'),param('pointer'),int(param('after','0')),int(param('limit','20')),int(param('parent_after','0')))
                elif path=='/v1/dreamer/semantic/coverage':result=semantic.coverage(app.sources,param('source','turns-ledger'),param('pointer'))
                elif path=='/v1/dreamer/sources':result={'sources':[{k:v for k,v in {'id':sid,**cfg}.items() if k!='path'} for sid,cfg in app.sources.config.items()]}
                elif path=='/v1/dreamer/evidence':result=app.evidence(param('q'),param('kind'),param('source'),int(param('after','0')),int(param('limit','40')))
                elif path=='/v1/dreamer/evidence/detail':result=app.evidence_detail(param('id'))
                elif path=='/v1/dreamer/evidence/expand':result=app.expand_evidence(param('id'),int(param('offset','0')),int(param('limit','12000')))
                elif path=='/v1/dreamer/records':result=app.records(param('kind'),param('q'),int(param('limit','50')))
                elif path=='/v1/dreamer/records/detail':result=app.record(param('id'),int(param('revision')) if param('revision') else None)
                elif path=='/v1/dreamer/queue':result=app.queue(**{k:param(k) for k in ['q','state','model','run','set_id','concept','card_type','source','lore','review','queued_from','queued_to','admission','blocker']},sort=param('sort','updated'),after=int(param('after','0')),limit=int(param('limit','40')),watermark=param('watermark') or None)
                elif path=='/v1/dreamer/watches/schedules':
                    from .watches import schedules
                    result=schedules()
                elif path=='/v1/dreamer/runs':result=app.runs(int(param('after','0')),int(param('limit','30')),param('kind'))
                elif path=='/v1/dreamer/runs/detail':
                    result=app.run(param('id'),int(param('history_limit')) if param('history_limit') else None)
                    if result['manifest'].get('kind')=='dream_cycle' and self.server.cycle_driver.fault:
                        result['execution_driver']['service_error']=self.server.cycle_driver.fault
                elif path=='/v1/dreamer/runs/history':
                    result=app.run_history(param('id'),int(param('before')) if param('before') else None,int(param('limit','30')))
                elif path=='/v1/dreamer/context':result=app.context(param('purpose','Catch up'),int(param('max_bytes','24000')),param('selection_id') or None,param('next_action') or None)
                elif path=='/v1/dreamer/ledger/search':result=app.sources.ledger_search(param('source','turns-ledger'),param('q'),int(param('after','0')),int(param('limit','30')))
                elif path in {'/v1/dreamer/secondbrain/threads','/v1/dreamer/secondbrain/conversation','/v1/dreamer/secondbrain/message'}:
                    from . import secondbrain_chats as chats
                    if path.endswith('/threads'):result=chats.threads(app.sources,param('platform'),param('q'),param('after'),int(param('limit','30')))
                    elif path.endswith('/conversation'):result=chats.conversation(app.sources,param('id'),int(param('after','-1')),int(param('limit','30')),param('view','all'))
                    elif path.endswith('/message'):result=chats.message(app.sources,param('id'),int(param('offset','0')),int(param('limit','10000')))
                    else:raise Refusal('not_found','Unknown chat reader route.',404)
                elif path=='/v1/dreamer/media/open-work':
                    from .media_coverage import open_work
                    result=open_work(app,param('lane','stills'),parse_qs(url.query,keep_blank_values=True).get('state',['open'])[0],param('after'),int(param('limit','30')))
                elif path=='/v1/dreamer/media/coverage':
                    from .media_coverage import coverage
                    result=coverage(app)
                elif path=='/v1/dreamer/media/delivery/items':
                    from .media_delivery import inventory
                    result=inventory(app,param('lane','stills'),param('state'),param('after'),int(param('limit','30')))
                elif path=='/v1/dreamer/media/search':
                    from .media import search
                    result=search(app.sources,param('q'),param('kind'),int(param('after','0')),int(param('watermark')) if param('watermark') else None,int(param('since','0')),int(param('limit','24')))
                elif path=='/v1/dreamer/media/review/latest':
                    from .media_review import latest
                    result=latest(app)
                elif path=='/v1/dreamer/media/ingest/latest':
                    from .media_ingest import latest
                    result=latest(app)
                elif path=='/v1/dreamer/media/delta-page':
                    from .media_deltas import window_page
                    result=window_page(app,param('run_id'),int(param('index','0')))
                elif path=='/v1/dreamer/media/review/inspect':
                    from .media_review import inspect
                    result=inspect(app,param('run_id'),param('id'))
                elif path=='/v1/dreamer/media/review/cycles':
                    from .media_review import cultivation_cycles
                    result=cultivation_cycles(app,param('run_id'),int(param('after','0')),int(param('watermark')) if param('watermark') else None,int(param('limit','16')))
                elif path=='/v1/dreamer/media/edition':
                    from .media_edition import read
                    result=read(app.sources,param('id'),int(param('after','0')),int(param('limit','48')),int(param('watermark')) if param('watermark') else None)
                elif path=='/v1/dreamer/cycles/media-reading':
                    from .cycle_media_backlog import reading_batch
                    result=reading_batch(app,param('run_id'),int(param('start','0')))
                elif path=='/v1/dreamer/cycles/cultivation-coverage':
                    from .cultivation_coverage import read
                    result=read(app,param('run_id'),int(param('step','9')),int(param('offset','0')),int(param('limit','40')))
                elif path=='/v1/dreamer/media/observation':
                    from .media import read
                    result=read(app.sources,param('id'))
                elif path=='/v1/dreamer/ledger/message':result=app.sources.ledger_message(param('source','turns-ledger'),param('id'))
                elif path=='/v1/dreamer/ledger/reader':result=reading.message(app.sources,param('source','turns-ledger'),param('id'),int(param('offset','0')),int(param('limit','12000')),param('conversation'),param('edition'))
                elif path in {'/v1/dreamer/ledger/structure','/v1/dreamer/ledger/execution-event'}:
                    from . import source_structure
                    if path.endswith('/structure'):result=source_structure.structure(app.sources,param('source','turns-ledger'),param('id'),param('conversation'),param('edition'),param('after'),int(param('watermark')) if param('watermark') else None,int(param('limit','20')))
                    else:result=source_structure.execution_event(app.sources,param('source','turns-ledger'),param('id'),param('occurrence'),int(param('offset','0')),int(param('limit','12000')))
                elif path=='/v1/dreamer/history/editions':result=reading.editions(app.sources,param('source','turns-ledger'),int(param('after','0')),int(param('limit','20')))
                elif path=='/v1/dreamer/history/units':result=reading.units(app.sources,param('owner','turns-ledger'),param('edition','latest'),param('kind'),param('source'),param('q'),int(param('after','0')),int(param('limit','30')))
                elif path=='/v1/dreamer/history/unit':result=reading.unit(app.sources,param('source','turns-ledger'),param('edition'),int(param('ordinal','0')),int(param('after','0')),int(param('limit','32')))
                elif path=='/v1/dreamer/history/verify':result=app.store.verify_history()
                elif path=='/v1/dreamer/docs':
                    name=param('name','README.md')
                    allowed={'docs/NODE_STATUS.md','docs/PROTOCOL_GUIDE.md','docs/EXECUTION_FLOW.md','docs/REPOSITORY_ASSESSMENT.md','docs/REPOSITORY_CENSUS.md','docs/METRICS.md','docs/RELEASE_REVIEW.md','docs/FEATURE_PARITY.md','docs/WATCHES.md','docs/RUN_TELEMETRY.md','docs/MEDIA.md','docs/CAPTURE.md','docs/CARD_EXECUTION.md','docs/CARD_CONTROLS.md','docs/CARD_CUSTODY.md','docs/CARD_COMPARISON.md','docs/ARTWORK.md','docs/NATIVE_CARDS.md','docs/CARD_OWNER.md','docs/CYCLES.md','docs/ARCHITECTURE.md','docs/OVERVIEW.md','README.md','AGENTS.md','docs/BUILD_SCOPE.md','docs/REQUIREMENTS.md','docs/DASHBOARD_DESIGN.md','docs/IMPLEMENTATION_STATUS.md','docs/TRUTH.md','docs/INTENTIONS.md','docs/WORK.md','docs/CONTEXT.md','docs/SOURCE_READING.md','docs/FINITE_REVIEW.md','docs/VISIBILITY.md','docs/SEMANTIC_HISTORY.md','docs/STORY_RESEARCH.md','docs/RESEARCH_EXECUTION.md','docs/KNOWLEDGE_DELIVERY.md','docs/LINEAGE.md','docs/BOARD_DELIVERY.md','docs/DISCOVERY.md','docs/NARRATIVE.md'}
                    if name not in allowed:raise Refusal('unknown_document','Document is not registered.',404)
                    result={'name':name,'text':(APP_ROOT/name).read_text()}
                else:raise Refusal('not_found','Unknown route.',404)
            else:
                body=self.body();key=self.headers.get('Idempotency-Key','')
                if not 8<=len(key)<=200:raise Refusal('request_key_required','A stable request key is required.',400)
                if path=='/v1/dreamer/node-status/check':result=node_status.request(app,body.get('path'))
                elif path=='/v1/dreamer/refresh':result=app.refresh(body.get('sources'),key)
                elif path=='/v1/dreamer/metrics/control':result=metrics.control(app,body.get('action'),body.get('group'))
                elif path=='/v1/dreamer/capture/preview':result=capture_plan.preview(app,body,key)
                elif path=='/v1/dreamer/capture/execute':
                    if self.server.execution.child:raise Refusal('execution_active','Finish the current artwork execution before capture.')
                    result=self.server.capture_execution.start(body,key)
                elif path=='/v1/dreamer/capture/publish':
                    if self.server.execution.child:raise Refusal('execution_active','Finish the current artwork execution before publication.')
                    result=self.server.capture_execution.publish(body,key)
                elif path=='/v1/dreamer/capture/sources':
                    if self.server.execution.child:raise Refusal('execution_active','Finish the existing native work before source refresh.')
                    result=self.server.capture_execution.refresh_sources(body,key)
                elif path=='/v1/dreamer/capture/sources-reconcile':result=self.server.capture_execution.sources_reconcile(body,key)
                elif path=='/v1/dreamer/capture/publication-reconcile':result=self.server.capture_execution.publication_reconcile(body,key)
                elif path=='/v1/dreamer/capture/stop':result=self.server.capture_execution.stop(body,key)
                elif path=='/v1/dreamer/capture/reconcile':result=self.server.capture_execution.reconcile(body,key)
                elif path=='/v1/dreamer/narrative/review':result=narrative.review(app,body,key)
                elif path=='/v1/dreamer/narrative/fidelity':result=narrative.review_fidelity(app,body,key)
                elif path=='/v1/dreamer/narrative/export':result=narrative.export(app,body)
                elif path=='/v1/dreamer/discovery/save':result=discovery.save(app,body,key)
                elif path=='/v1/dreamer/lineage/review':result=lineage.review(app,body,key)
                elif path=='/v1/dreamer/lineage/observe':result=lineage.observe(app,key)
                elif path=='/v1/dreamer/visibility/observe':result=visibility.observe(app,key)
                elif path=='/v1/dreamer/visibility/library':result=visibility.inspect_library(app,body,key)
                elif path=='/v1/dreamer/records':result=app.save_record(body,key)
                elif path in {'/v1/dreamer/media/delivery/prepare','/v1/dreamer/media/delivery/advance'}:
                    from . import media_delivery
                    result=getattr(media_delivery,path.rsplit('/',1)[1])(app,body,key)
                elif path=='/v1/dreamer/secondbrain/pin':
                    from .secondbrain_chats import pin
                    result=pin(app,body,key)
                elif path=='/v1/dreamer/media/pin-edition':
                    from .media_edition import pin
                    result=pin(app,body,key)
                elif path=='/v1/dreamer/media/pin':result=app.pin_media(body,key)
                elif path in {'/v1/dreamer/media/review/prepare','/v1/dreamer/media/review/decide'}:
                    from . import media_review
                    result=getattr(media_review,path.rsplit('/',1)[1])(app,body,key)
                elif path in {'/v1/dreamer/media/ingest/prepare','/v1/dreamer/media/ingest/advance'}:
                    from . import media_ingest
                    result=getattr(media_ingest,path.rsplit('/',1)[1])(app,body,key)
                elif path=='/v1/dreamer/evidence/pin':result=app.pin_message(body,key)
                elif path=='/v1/dreamer/library/pin':result=app.pin_volume(body,key)
                elif path=='/v1/dreamer/semantic/pin':result=app.pin_semantic(body,key)
                elif path=='/v1/dreamer/card-runs/review':result=comparison.review(app,body,key)
                elif path=='/v1/dreamer/queue/control':
                    from .queue_control import operate
                    result=operate(app,body,key)
                elif path=='/v1/dreamer/card-runs/prepare':result=app.prepare_card_run(body,key)
                elif path=='/v1/dreamer/board-delivery/prepare':result=board_delivery.prepare(app,body,key)
                elif path=='/v1/dreamer/board-delivery/advance':result=board_delivery.advance(app,body,key)
                elif path=='/v1/dreamer/native-cards/pin':result=native_cards.pin(app,body,key)
                elif path=='/v1/dreamer/native-cards/review':result=native_cards.review(app,body,key)
                elif path=='/v1/dreamer/card-owner/execute':
                    if self.server.capture_execution.child:raise Refusal('capture_active','Finish the current capture before artwork execution.')
                    result=self.server.execution.start(body,key)
                elif path=='/v1/dreamer/card-owner/execution-reconcile':result=self.server.execution.reconcile(body,key)
                elif path=='/v1/dreamer/card-owner/control':result=card_control.operate(app,body,key)
                elif path=='/v1/dreamer/card-owner/custody':result=card_custody.operate(app,body,key)
                elif path=='/v1/dreamer/card-owner/prepare':result=card_owner.prepare(self.server.app,body,key)
                elif path=='/v1/dreamer/card-owner/advance':result=card_owner.advance(self.server.app,body,key)
                elif path=='/v1/dreamer/knowledge/withdrawal/prepare':result=knowledge_withdrawal.prepare(app,body,key)
                elif path=='/v1/dreamer/knowledge/withdrawal/advance':result=knowledge_withdrawal.advance(app,body,key)
                elif path=='/v1/dreamer/knowledge/prepare':result=knowledge.prepare(app,body,key)
                elif path=='/v1/dreamer/knowledge/advance':result=knowledge.advance(app,body,key)
                elif path=='/v1/dreamer/research/cite':result=research.cite(app,body,key)
                elif path=='/v1/dreamer/research/prepare':result=research.prepare(app,body,key)
                elif path=='/v1/dreamer/research/claim':result=research.claim(app,body,key)
                elif path=='/v1/dreamer/research/checkpoint':result=research.submit(app,body,key,checkpoint=True)
                elif path=='/v1/dreamer/research/submit':result=research.submit(app,body,key)
                elif path=='/v1/dreamer/research/control':result=research.control(app,body,key)
                elif path=='/v1/dreamer/research/finish':result=research.finish(app,body,key)
                elif path in {'/v1/dreamer/agent-work/media-inputs','/v1/dreamer/agent-work/inputs','/v1/dreamer/agent-work/claim','/v1/dreamer/agent-work/checkpoint','/v1/dreamer/agent-work/submit','/v1/dreamer/agent-work/release'}:
                    from . import agent_work
                    result=getattr(agent_work,path.rsplit('/',1)[1].replace('-','_'))(app,body,key)
                elif path=='/v1/dreamer/cycles/start':result=self.server.cycle_driver.start(body,key)
                elif path=='/v1/dreamer/cycles/continue':result=self.server.cycle_execution.continue_run(body,key)
                elif path=='/v1/dreamer/cycles/control':result=self.server.cycle_execution.control(body,key)
                elif path=='/v1/dreamer/cycles/media-repair':result=self.server.cycle_execution.media_repair(body,key)
                elif path=='/v1/dreamer/cycles/media-backlog':result=self.server.cycle_execution.media_backlog(body,key)
                elif path in {'/v1/dreamer/cycles/prepare','/v1/dreamer/cycles/advance','/v1/dreamer/cycles/control'}:
                    from . import cycle
                    result=getattr(cycle,path.rsplit('/',1)[1])(app,body,key)
                elif path=='/v1/dreamer/watches/prepare':result=app.prepare_watch(body,key)
                elif path=='/v1/dreamer/watches/check':result=app.check_watch(body,key)
                elif path=='/v1/dreamer/watches/control':result=app.control_watch(body,key)
                elif path=='/v1/dreamer/reviews/prepare':result=app.prepare_review(body,key)
                elif path=='/v1/dreamer/reviews/advance':result=app.advance_review(body,key)
                elif path=='/v1/dreamer/reviews/control':result=app.control_review(body,key)
                else:raise Refusal('not_found','Unknown action; no work was dispatched.',404)
            self.respond(200,result)
        except Refusal as e:self.respond(e.status,{'ok':False,'error':e.code,'message':e.message,'pre_dispatch_auth_rejection':e.code=='auth_required'})
        except (ValueError,TypeError,KeyError):self.respond(400,{'ok':False,'error':'invalid_input','message':'Check the request fields and bounds.'})
        except (BrokenPipeError,ConnectionResetError,TimeoutError):pass
        except Exception as exc:
            # Keep one bounded private diagnostic, without request bodies,
            # credentials, exception text or local variable values.
            import traceback
            try:
                frames=traceback.extract_tb(exc.__traceback__)[-16:]
                report={'type':type(exc).__name__,'sqlite_error':getattr(exc,'sqlite_errorname',None),
                        'frames':[{'file':Path(f.filename).name,'line':f.lineno,'function':f.name} for f in frames]}
                target=self.server.app.store.root/'last-request-error.json'
                target.write_text(json.dumps(report));target.chmod(0o600)
            except Exception:pass
            self.respond(503,{'ok':False,'error':'operation_unavailable','message':'Operation unavailable; retain the last good view and inspect the native owner.'})


def serve(data,port):
    server=Server(('127.0.0.1',port),data)
    import signal
    prior=signal.signal(signal.SIGTERM,lambda signum,frame: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:server.serve_forever(poll_interval=.25)
    except KeyboardInterrupt:pass
    finally:
        try:server.server_close()
        finally:signal.signal(signal.SIGTERM,prior)
