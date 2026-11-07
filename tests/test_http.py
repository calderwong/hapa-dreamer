"""One owned server child, depth one; finally cleanup returns the port baseline."""
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from dreamer.store import Store


class HttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.environ.get('HAPA_DREAMER_ROLE')=='test-server':raise RuntimeError('Server role cannot orchestrate tests')
        cls.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-http-')
        cls.data=Path(cls.tmp.name);Store(cls.data).initialize();cls.token='synthetic-fixture-token-'+'x'*40
        (cls.data/'api-token').write_text(cls.token)
        with socket.socket() as sock:sock.bind(('127.0.0.1',0));cls.port=sock.getsockname()[1]
        cls.proc=None
        try:
            cls.proc=subprocess.Popen([sys.executable,'-B','-m','dreamer','--data',str(cls.data),'serve','--port',str(cls.port)],cwd=Path(__file__).resolve().parents[1],env={'PATH':'/usr/bin:/bin','PYTHONDONTWRITEBYTECODE':'1','HAPA_DREAMER_ROLE':'test-server'},stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            deadline=time.monotonic()+5
            while time.monotonic()<deadline:
                if cls.proc.poll() is not None:raise RuntimeError('Owned test server exited before readiness')
                try:
                    c=http.client.HTTPConnection('127.0.0.1',cls.port,timeout=.5);c.request('GET','/health');r=c.getresponse();r.read();c.close()
                    if r.status==200:return
                except OSError:time.sleep(.05)
            raise RuntimeError('Server readiness deadline exceeded; no retry')
        except BaseException:cls.cleanup();raise
    @classmethod
    def cleanup(cls):
        if cls.proc is not None:
            if cls.proc.poll() is None:
                cls.proc.terminate()
                try:cls.proc.wait(timeout=3)
                except subprocess.TimeoutExpired:cls.proc.kill();cls.proc.wait(timeout=2)
            if cls.proc.stderr:cls.proc.stderr.close()
        cls.tmp.cleanup()
    @classmethod
    def tearDownClass(cls):
        cls.cleanup()
        with socket.socket() as sock:
            sock.settimeout(.3)
            if sock.connect_ex(('127.0.0.1',cls.port))==0:raise AssertionError('Owned server port remained open')
    def setUp(self):
        # Each test starts with its own empty logical fixture, while the single
        # owned server is reused. Earlier cycle tests must not seed discovery.
        with Store(self.data).connect(write=True) as db:
            for table in ('requests','events','queue','units','runs','heads','records','evidence','sources'):
                db.execute('DELETE FROM '+table)

    def test_watch_routes_static_and_auth(self):
        self.assertEqual(self.request('GET','/watches.js')[0],200)
        self.assertEqual(self.request('GET','/v1/dreamer/watches/schedules')[0],401)
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'watch-http-fixture'}
        for action in ['prepare','check','control']:
            path='/v1/dreamer/watches/'+action
            self.assertEqual(self.request('POST',path,body='{}')[0],401)
            status,_,raw=self.request('POST',path,h,'{}')
            self.assertIn(status,[400,404],raw)
        status,_,raw=self.request('GET','/v1/dreamer/runs?kind=watch',h)
        self.assertEqual(status,200);self.assertEqual(json.loads(raw)['items'],[])

    def test_node_status_reader_and_mutation_boundary(self):
        self.assertEqual(self.request('GET','/node-status.js')[0],200)
        self.assertEqual(self.request('GET','/v1/dreamer/node-status')[0],401)
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'node-status-http-fixture'}
        status,_,raw=self.request('GET','/v1/dreamer/node-status',h)
        self.assertEqual(status,200);v=json.loads(raw);self.assertEqual(v['items'],[])
        status,_,raw=self.request('GET','/v1/dreamer/node-status?watermark='+v['watermark'],h)
        self.assertEqual(status,200);self.assertTrue(json.loads(raw)['unchanged'])
        self.assertEqual(self.request('GET','/v1/dreamer/node-status/check',h)[0],404)
        self.assertEqual(self.request('POST','/v1/dreamer/node-status/check',body='{}')[0],401)
        status,_,raw=self.request('POST','/v1/dreamer/node-status/check',h,'{"path":"/unregistered"}')
        self.assertIn(status,[400,404,409],raw)

    def test_native_discovery_requires_auth_and_distinguishes_source_gap(self):
        path='/v1/dreamer/discovery/native?source=turns-ledger&q=Hapa'
        self.assertEqual(self.request('GET',path)[0],401)
        status,_,body=self.request('GET',path,{'Authorization':'Bearer '+self.token})
        self.assertEqual(status,404,body)
        self.assertIn('source_unavailable',body.decode() if isinstance(body,bytes) else body)

    def test_card_queue_filters_and_bounds_share_authenticated_reader(self):
        self.assertEqual(self.request('GET','/v1/dreamer/queue')[0],401)
        h={'Authorization':'Bearer '+self.token}
        status,_,body=self.request('GET','/v1/dreamer/queue?q=lantern&state=owner_design_ready&model=fixture&sort=queued&limit=1&concept=practice&source=intent&lore=entry%401&review=proposal&card_type=skill&queued_from=2026-11-01&queued_to=2026-11-06',h)
        self.assertEqual(status,200);r=json.loads(body)
        self.assertEqual(r['schema'],'hapa.dreamer.card-queue.v2');self.assertEqual(r['total'],0)
        self.assertEqual(r['criteria']['q'],'lantern');self.assertEqual(r['criteria']['sort'],'queued')
        for k,v in {'concept':'practice','source':'intent','lore':'entry@1','review':'proposal','card_type':'skill','queued_from':'2026-11-01','queued_to':'2026-11-06'}.items():self.assertEqual(r['criteria'][k],v)
        self.assertIsNone(r['next_cursor']);self.assertTrue(r['watermark'])
        self.assertEqual(self.request('GET','/v1/dreamer/queue?limit=41',h)[0],400)
        self.assertEqual(self.request('GET','/v1/dreamer/queue?after=1',h)[0],400)

    def test_queue_control_requires_auth_and_exact_existing_selection(self):
        path='/v1/dreamer/queue/control'
        self.assertEqual(self.request('POST',path,body='{}')[0],401)
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'fixture-queue-control'}
        body=json.dumps({'items':[{'id':'missing','version':1}],'action':'pause','actor':'Fixture','reason':'Exact missing selection'})
        status,_,raw=self.request('POST',path,h,body)
        self.assertEqual(status,409);self.assertEqual(json.loads(raw)['error'],'queue_changed')

    def test_media_ingest_requires_auth_and_keeps_missing_owner_visible(self):
        path='/v1/dreamer/media/ingest/latest'
        self.assertEqual(self.request('GET',path)[0],401)
        status,_,body=self.request('GET',path,{'Authorization':'Bearer '+self.token})
        self.assertEqual(status,200);self.assertIsNone(json.loads(body)['run'])

    def test_media_review_requires_auth_and_uses_shared_reader(self):
        route='/v1/dreamer/media/review/latest'
        self.assertEqual(self.request('GET',route)[0],401)
        status,_,body=self.request('GET',route,{'Authorization':'Bearer '+self.token})
        self.assertEqual(status,200);self.assertIsNone(json.loads(body)['run'])
        status,_,body=self.request('GET','/v1/dreamer/media/review/inspect?run_id=missing&id=missing',{'Authorization':'Bearer '+self.token})
        self.assertEqual(status,404);self.assertIn('media_review_missing',body.decode())
        route='/v1/dreamer/media/review/cycles?run_id=missing'
        self.assertEqual(self.request('GET',route)[0],401)
        status,_,body=self.request('GET',route,{'Authorization':'Bearer '+self.token})
        self.assertEqual(status,404);self.assertIn('media_review_missing',body.decode())

    def test_discussion_suggestions_require_auth_and_visible_anchor(self):
        route='/v1/dreamer/discussions/related?anchor=missing'
        self.assertEqual(self.request('GET',route)[0],401)
        h={'Authorization':'Bearer '+self.token}
        status,_,body=self.request('GET',route,h)
        self.assertEqual(status,403);self.assertIn('source_restricted',body.decode())
        self.assertEqual(self.request('GET','/discussions.js')[0],200)

    def test_card_comparison_http_spine(self):
        from dreamer.store import now
        with Store(self.data).connect(write=True) as db:
            db.execute('INSERT INTO evidence VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',('http-card-evidence','fixture','card-source','v1','document','Design intention','Preserve both model runs.','{}',now(),None,'source_observed',0))
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json'}
        members=[]
        def post(path,p,key):
            h['Idempotency-Key']=key
            status,_,body=self.request('POST',path,h,json.dumps(p));self.assertEqual(status,200,body);return json.loads(body)
        for n in range(2):
            p={'kind':'card_design','title':'Compare '+str(n),'body':{'name':'Compare '+str(n),'description':'Two distinct designs','flavor_text':'Retain both histories.','abilities':[],'parameters':[],'no_parameters_reason':'Fixture design only','image_prompt':'A source-linked lantern '+str(n)}}
            p['source_refs']=['http-card-evidence']
            r=post('/v1/dreamer/records',p,'http-comparison-card-'+str(n));members.append({'id':r['id'],'revision':1})
        cardset=post('/v1/dreamer/records',{'kind':'card_set','title':'Comparison fixture','body':{'members':members}},'http-comparison-set')
        common={'set_id':cardset['id'],'set_revision':1}
        a=post('/v1/dreamer/card-runs/prepare',{**common,'model':'fixture-a'},'http-comparison-a')['run_id']
        b=post('/v1/dreamer/card-runs/prepare',{**common,'model':'fixture-b','parent_run':a},'http-comparison-b')['run_id']
        path='/v1/dreamer/card-runs/compare?left='+a+'&right='+b
        self.assertEqual(self.request('GET',path)[0],401)
        status,_,body=self.request('GET',path,h);self.assertEqual(status,200,body);d=json.loads(body);self.assertEqual(len(d['rows']),2)
        review=post('/v1/dreamer/card-runs/review',{'left_run':a,'right_run':b,'comparison_digest':d['comparison_digest'],'author':'HTTP fixture','reason':'Prepared designs only; no artwork preference.','preferred_run':None},'http-comparison-review')
        self.assertEqual(review['kind'],'card_comparison_review')

    def test_native_card_routes_authentication_and_static(self):
        self.assertEqual(self.request('GET','/native-cards.js')[0],200)
        for path in ('/runs','/designs','/design','/artwork','/gallery'):
            self.assertEqual(self.request('GET','/v1/dreamer/native-cards'+path)[0],401)
        for path in ('/pin','/review'):
            self.assertEqual(self.request('POST','/v1/dreamer/native-cards'+path,{'Content-Length':'2'},'{}')[0],401)

    def test_card_owner_routes_are_explicit_and_authenticated(self):
        self.assertEqual(self.request('GET','/card-owner.js')[0],200)
        for path in ('/v1/dreamer/card-owner/prepare','/v1/dreamer/card-owner/advance','/v1/dreamer/card-owner/control','/v1/dreamer/card-owner/execute','/v1/dreamer/card-owner/execution-reconcile'):
            self.assertEqual(self.request('POST',path,{'Content-Length':'2'},'{}')[0],401)
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'http-card-owner-invalid'}
        self.assertEqual(self.request('POST','/v1/dreamer/card-owner/prepare',h,'{}')[0],400)
        self.assertEqual(self.request('POST','/v1/dreamer/card-owner/advance',h,'{}')[0],400)
        self.assertEqual(self.request('POST','/v1/dreamer/card-owner/control',h,'{}')[0],400)

    def request(self,method,path,headers=None,body=None):
        c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=3)
        try:
            c.request(method,path,body=body,headers=headers or {});r=c.getresponse();payload=r.read();return r.status,dict(r.getheaders()),payload
        finally:c.close()
    def first_party(self):return {'Origin':f'http://127.0.0.1:{self.port}','Sec-Fetch-Site':'same-origin','X-Hapa-Intent':'dreamer-ui','Content-Length':'0'}
    def test_private_routes_require_auth_and_health_is_minimal(self):
        status,_,body=self.request('GET','/health');self.assertEqual(status,200);self.assertNotIn(self.token.encode(),body)
        status,_,body=self.request('GET','/v1/dreamer/overview');self.assertEqual(status,401);self.assertTrue(json.loads(body)['pre_dispatch_auth_rejection'])
        status,_,_=self.request('GET','/v1/dreamer/overview',{'Authorization':'Bearer '+self.token});self.assertEqual(status,200)

    def test_cycle_composition_http_contract(self):
        from datetime import datetime,timedelta,timezone
        from dreamer.store import encoded,now
        with Store(self.data).connect(write=True) as db:
            db.execute('INSERT OR IGNORE INTO sources VALUES(?,?,?,?,?,?)',('http-cycle-source','document','available','fixture',now(),encoded({'record_ids':[]})))
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'http-cycle-prepare'}
        payload={'purpose':'HTTP cycle acceptance','sources':['http-cycle-source'],'deadline':(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat(),'stages':[{'step':11,'action':'dashboard'},{'step':6,'action':'context'}]}
        self.assertEqual(self.request('POST','/v1/dreamer/cycles/prepare',{'Content-Type':'application/json'},json.dumps(payload))[0],401)
        status,_,body=self.request('POST','/v1/dreamer/cycles/prepare',h,json.dumps(payload));self.assertEqual(status,200);rid=json.loads(body)['run_id']
        for step in [11,6]:
            h['Idempotency-Key']='http-cycle-stage-'+str(step)
            status,_,body=self.request('POST','/v1/dreamer/cycles/advance',h,json.dumps({'run_id':rid,'step':step}));self.assertEqual(status,200,body)
        self.assertEqual(json.loads(body)['state'],'completed_for_scope')
        status,_,body=self.request('GET','/v1/dreamer/runs/detail?id='+rid,h);self.assertEqual(status,200)
        self.assertEqual(json.loads(body)['cycle_telemetry']['accepted'],3)
        self.assertEqual(self.request('GET','/cycles.js')[0],200)

    def test_declared_ui_scripts_are_served(self):
        import re
        status,_,html=self.request('GET','/')
        self.assertEqual(status,200)
        paths=re.findall(r'<script src="([^"]+)"',html.decode())
        self.assertIn('/cultivation.js',paths)
        for path in paths:
            status,headers,body=self.request('GET',path)
            self.assertEqual(status,200,path)
            self.assertIn('javascript',headers['Content-Type'])
            self.assertTrue(body)

    def test_context_uses_selected_cohort_through_http(self):
        from urllib.parse import urlencode
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'http-context-record'}
        status,_,body=self.request('POST','/v1/dreamer/records',h,json.dumps({'kind':'context','title':'HTTP handoff fixture','body':{'text':'Review this selected note.'},'source_refs':[]}))
        self.assertEqual(status,200)
        status,_,body=self.request('GET','/v1/dreamer/discovery?kind=context&q=HTTP%20handoff%20fixture',h)
        self.assertEqual(status,200);report=json.loads(body)
        item=report['items'][0];h['Idempotency-Key']='http-context-cohort'
        payload={'mode':'cohort','title':'HTTP selected review','author':'Fixture','criteria':report['criteria'],'watermark':report['watermark'],'members':[{k:item[k] for k in ['type','id','revision','digest']}]}
        status,_,body=self.request('POST','/v1/dreamer/discovery/save',h,json.dumps(payload));self.assertEqual(status,200)
        selected=json.loads(body)
        status,_,body=self.request('GET','/v1/dreamer/context?'+urlencode({'selection_id':selected['id'],'purpose':'Continue the selected review','next_action':'Read the cited note.','max_bytes':48000}),h)
        self.assertEqual(status,200);packet=json.loads(body)
        self.assertEqual(packet['selection']['items'][0]['id'],item['id'])
        self.assertEqual(packet['next_action'],'Read the cited note.')
        self.assertEqual(packet['next_action_basis'],'caller_proposed_not_execution_authority')

    def test_capture_preview_failure_is_saved_and_replayable_without_owner_dispatch(self):
        route='/v1/dreamer/capture/preview'
        self.assertEqual(self.request('GET',route)[0],401)
        headers={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'http-capture-preview'}
        status,_,body=self.request('POST',route,headers,json.dumps({'source':'turns-ledger'}))
        self.assertEqual(status,200);saved=json.loads(body)
        self.assertFalse(saved['ok']);self.assertEqual(saved['status'],'preview_failed')
        self.assertEqual(saved['manifest']['native_dispatch'],'none')
        status,_,body=self.request('POST',route,headers,json.dumps({'source':'turns-ledger'}))
        self.assertEqual(json.loads(body),saved)
        status,_,body=self.request('GET',route,{'Authorization':'Bearer '+self.token})
        self.assertEqual(status,200);self.assertEqual(json.loads(body)['latest']['id'],saved['run_id'])
    def test_session_host_origin_intent_and_httponly_contract(self):
        status,_,_=self.request('POST','/v1/session',{'Content-Length':'0'});self.assertEqual(status,403)
        h=self.first_party();h['Origin']='https://example.invalid'
        self.assertEqual(self.request('POST','/v1/session',h)[0],403)
        h=self.first_party();h['Host']='localhost:'+str(self.port)
        self.assertEqual(self.request('POST','/v1/session',h)[0],403)
        status,headers,body=self.request('POST','/v1/session',self.first_party());self.assertEqual(status,200)
        self.assertIn('HttpOnly',headers['Set-Cookie']);self.assertIn('SameSite=Strict',headers['Set-Cookie']);self.assertNotIn(self.token.encode(),body)
        cookie=headers['Set-Cookie'].split(';')[0]
        self.assertEqual(self.request('GET','/v1/dreamer/overview',{'Cookie':cookie})[0],200)
        h={'Cookie':cookie,'Content-Type':'application/json','Idempotency-Key':'csrf-test-001'}
        self.assertEqual(self.request('POST','/v1/dreamer/records',h,'{}')[0],403)
    def test_no_path_escape_and_browser_bearer_rejected(self):
        h={'Authorization':'Bearer '+self.token}
        self.assertEqual(self.request('GET','/v1/dreamer/docs?name=../../data/api-token',h)[0],404)
        h['Origin']=f'http://127.0.0.1:{self.port}'
        self.assertEqual(self.request('GET','/capabilities',h)[0],403)
    def test_unknown_mutation_does_not_dispatch(self):
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'unknown-call-001'}
        status,_,_=self.request('POST','/v1/dreamer/generate',h,'{}');self.assertEqual(status,404)

    def test_discovery_shared_read_save_and_reopen_routes(self):
        h={'Authorization':'Bearer '+self.token}
        self.assertEqual(self.request('GET','/v1/dreamer/discovery')[0],401)
        status,_,body=self.request('GET','/v1/dreamer/discovery?type=record&sort=title',h)
        self.assertEqual(status,200);self.assertEqual(json.loads(body)['items'],[])
        h.update({'Content-Type':'application/json','Idempotency-Key':'http-discovery-save'})
        from dreamer.discovery import native_filters
        native={'groups':['media','concepts'],'media_kind':'video','concept_level':'chapters','filters':native_filters({'sort':'newest','date_kind':'recorded_time'})}
        payload=json.dumps({'mode':'query','title':'Records','author':'Fixture reader','criteria':{'type':'record'},'native':native})
        status,_,body=self.request('POST','/v1/dreamer/discovery/save',h,payload)
        self.assertEqual(status,200);saved=json.loads(body)
        self.assertEqual(saved,json.loads(self.request('POST','/v1/dreamer/discovery/save',h,payload)[2]))
        status,_,body=self.request('GET','/v1/dreamer/discovery/detail?id='+saved['id'],h)
        self.assertEqual(status,200);self.assertEqual(json.loads(body)['mode'],'query')
        self.assertEqual(json.loads(body)['native'],native)
        self.assertEqual(self.request('GET','/discovery.js')[0],200)
        self.assertEqual(self.request('GET','/v1/dreamer/discovery?sort=unsupported',h)[0],400)

    def test_narrative_routes_keep_reading_passive_and_reviews_authenticated(self):
        h={'Authorization':'Bearer '+self.token}
        before=self.request('GET','/v1/dreamer/history/verify',h)[2]
        for path in ['/v1/dreamer/narrative','/v1/dreamer/narrative/current','/v1/dreamer/narrative/changes']:
            self.assertEqual(self.request('GET',path)[0],401)
            self.assertEqual(self.request('GET',path,h)[0],200)
        self.assertEqual(self.request('GET','/narrative.js')[0],200)
        h.update({'Content-Type':'application/json','Idempotency-Key':'http-narrative-review'})
        self.assertEqual(self.request('POST','/v1/dreamer/narrative/review',h,'{}')[0],400)
        self.assertEqual(self.request('POST','/v1/dreamer/narrative/export',h,'{}')[0],400)
        self.assertEqual(before,self.request('GET','/v1/dreamer/history/verify',h)[2])

    def test_research_routes_require_authority_and_valid_frozen_inputs(self):
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'http-research-prepare'}
        self.assertEqual(self.request('POST','/v1/dreamer/research/prepare',{'Content-Length':'2'},'{}')[0],401)
        status,_,body=self.request('POST','/v1/dreamer/research/prepare',h,'{}')
        self.assertEqual(status,400);self.assertEqual(json.loads(body)['error'],'brief_required')
        self.assertEqual(self.request('GET','/research.js')[0],200)
        self.assertEqual(self.request('GET','/knowledge.js')[0],200)
        self.assertEqual(self.request('GET','/board-delivery.js')[0],200)
        self.assertEqual(self.request('POST','/v1/dreamer/board-delivery/prepare',{'Content-Length':'2'},'{}')[0],401)
        self.assertEqual(self.request('POST','/v1/dreamer/knowledge/prepare',{'Content-Length':'2'},'{}')[0],401)
        status,_,body=self.request('POST','/v1/dreamer/knowledge/prepare',h,'{}')
        self.assertEqual(status,400);self.assertEqual(json.loads(body)['error'],'invalid_field')

    def test_visibility_read_and_explicit_observation_share_authenticated_spine(self):
        headers={'Authorization':'Bearer '+self.token}
        self.assertEqual(self.request('GET','/v1/dreamer/visibility')[0],401)
        status,_,body=self.request('GET','/v1/dreamer/visibility',headers)
        self.assertEqual(status,200);self.assertEqual(json.loads(body)['schema'],'hapa.dreamer.visibility.v1')
        headers.update({'Content-Type':'application/json','Idempotency-Key':'http-visibility-observe'})
        status,_,body=self.request('POST','/v1/dreamer/visibility/observe',headers,'{}')
        self.assertEqual(status,200);self.assertEqual(json.loads(body)['state'],'recorded')
        status,_,body=self.request('GET','/v1/dreamer/visibility/history',headers)
        event=json.loads(body)['items'][0]
        status,_,body=self.request('GET','/v1/dreamer/visibility/observation?seq='+str(event['seq']),headers)
        self.assertEqual(status,200);self.assertIn('observation',json.loads(body))
        for path in ['/v1/dreamer/semantic/editions','/v1/dreamer/semantic/nodes']:
            self.assertEqual(self.request('GET',path)[0],401)
            status,_,body=self.request('GET',path,headers)
            self.assertEqual(status,404);self.assertEqual(json.loads(body)['error'],'source_unavailable')

    def test_session_rejects_each_missing_gate_and_foreign_fetch_site(self):
        for field in ['Origin','Sec-Fetch-Site','X-Hapa-Intent']:
            h=self.first_party();h.pop(field)
            self.assertEqual(self.request('POST','/v1/session',h)[0],403,field)
        h=self.first_party();h['Sec-Fetch-Site']='cross-site'
        self.assertEqual(self.request('POST','/v1/session',h)[0],403)
        h=self.first_party();h['Content-Length']='2'
        self.assertEqual(self.request('POST','/v1/session',h,'{}')[0],403)

    def test_lineage_observation_and_exact_event_are_authenticated_and_replayable(self):
        h={'Authorization':'Bearer '+self.token,'Content-Type':'application/json','Idempotency-Key':'http-lineage-observe'}
        self.assertEqual(self.request('GET','/v1/dreamer/lineage')[0],401)
        self.assertEqual(self.request('GET','/lineage.js')[0],200)
        self.assertEqual(self.request('GET','/v1/dreamer/lineage',h)[0],200)
        first=self.request('POST','/v1/dreamer/lineage/observe',h,'{}')
        self.assertEqual(first[0],200);self.assertEqual(json.loads(first[2]),json.loads(self.request('POST','/v1/dreamer/lineage/observe',h,'{}')[2]))
        event=json.loads(self.request('GET','/v1/dreamer/lineage/history',h)[2])['items'][0]
        status,_,body=self.request('GET','/v1/dreamer/lineage/event?seq='+str(event['seq']),h)
        self.assertEqual(status,200);self.assertEqual(json.loads(body)['payload']['affected'],[])

    def test_payload_bounds_and_invalid_json_leave_history_unchanged(self):
        auth={'Authorization':'Bearer '+self.token}
        before=self.request('GET','/v1/dreamer/history/verify',auth)[2]
        h={**auth,'Content-Type':'application/json','Idempotency-Key':'body-admission-001'}
        self.assertEqual(self.request('POST','/v1/dreamer/records',h,'not-json')[0],400)
        self.assertEqual(self.request('POST','/v1/dreamer/records',h,'[]')[0],400)
        # Declared oversize is rejected before attempting to read a payload.
        h['Content-Length']=str(256*1024+1)
        self.assertEqual(self.request('POST','/v1/dreamer/records',h,'')[0],413)
        self.assertEqual(before,self.request('GET','/v1/dreamer/history/verify',auth)[2])

    def test_media_coverage_auth_and_missing_routes_are_passive(self):
        auth={'Authorization':'Bearer '+self.token}
        before=self.request('GET','/v1/dreamer/history/verify',auth)[2]
        self.assertEqual(self.request('GET','/v1/dreamer/media/coverage')[0],401)
        status,_,body=self.request('GET','/v1/dreamer/media/coverage',auth)
        self.assertEqual(status,200)
        value=json.loads(body)
        self.assertFalse(value['dispatch'])
        self.assertEqual([v['state'] for v in value['lanes']],['unavailable','unavailable'])
        self.assertEqual(before,self.request('GET','/v1/dreamer/history/verify',auth)[2])

if __name__=='__main__':unittest.main()
