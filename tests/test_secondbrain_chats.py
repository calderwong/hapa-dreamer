import json,sqlite3,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from unittest.mock import patch
from dreamer import secondbrain_chats as chats,cycle,discovery
from dreamer.service import Dreamer
from dreamer.store import Store,Refusal

class ChatReaderTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='dreamer-chat-reader-');self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.native=self.root/'owner.sqlite';self.data=self.root/'app'
        with sqlite3.connect(self.native) as db:
            db.executescript('''CREATE TABLE ai_chat_threads(thread_id TEXT PRIMARY KEY,platform TEXT,source_id TEXT,title TEXT,model_display TEXT,created_at_source TEXT,updated_at_source TEXT,source_path TEXT,source_link TEXT,message_count INTEGER,turn_count INTEGER,metadata_json TEXT,updated_at TEXT);
            CREATE INDEX thread_platform ON ai_chat_threads(platform);
            CREATE TABLE ai_chat_messages(message_id TEXT PRIMARY KEY,thread_id TEXT,platform TEXT,external_message_id TEXT,parent_message_id TEXT,role TEXT,author_name TEXT,model_slug TEXT,message_index INTEGER,created_at_source TEXT,updated_at_source TEXT,content_type TEXT,content_text TEXT,content_sha256 TEXT,source_path TEXT,source_link TEXT,metadata_json TEXT,created_at TEXT);
            CREATE INDEX message_thread ON ai_chat_messages(thread_id,message_index);
            CREATE TABLE ai_chat_sources(source_id TEXT PRIMARY KEY,platform TEXT,source_type TEXT,path TEXT,file_sha256 TEXT,imported_at TEXT);''')
            for family in ['notebooklm','antigravity','codex']:
                db.execute('INSERT INTO ai_chat_threads VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(family,family,family,'Hapa '+family,None,None,None,'native/export',None,3,1,'{}','2026-01-02'))
                db.execute('INSERT INTO ai_chat_sources VALUES(?,?,?,?,?,?)',(family,family,'export','native/export','file-hash','2026-01-02'))
                for n in range(3):
                    db.execute('INSERT INTO ai_chat_messages VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(family+str(n),family,family,str(n),str(n-1) if n else None,'user' if n==0 else 'assistant','Native author',None,n,None,None,'artifact' if family=='antigravity' else 'html_export_message','🌙 Hapa source '+str(n),'native-hash','native/export',None,json.dumps({'source_interpretation':'Objective proxy'}),'2026-01-02'))
            db.execute("INSERT INTO ai_chat_threads SELECT 'empty',platform,source_id,'Metadata only',model_display,created_at_source,updated_at_source,source_path,source_link,0,0,metadata_json,updated_at FROM ai_chat_threads WHERE thread_id='antigravity'")
        Store(self.data).initialize();st=self.native.stat();self.cfg={chats.SOURCE:{'kind':'secondbrain_chats','path':str(self.native),'identity':[st.st_dev,st.st_ino]}}
        (self.data/'sources.json').write_text(json.dumps(self.cfg));self.app=Dreamer(self.data)
    def pin(self,mid='notebooklm0',key='chat-reader-pin',offset=0,limit=10000):
        r=chats.message(self.app.sources,mid,offset,limit);self.payload={'message_id':mid,'digest':r['digest'],'offset':offset,'limit':limit}
        return chats.pin(self.app,self.payload,key)
    def test_family_and_proxy_boundaries_unknown_time_and_empty_threads(self):
        a=chats.message(self.app.sources,'antigravity0');self.assertEqual(a['body']['evidence_class'],'task_artifact_proxy');self.assertIsNone(a['body']['message']['created_at_source'])
        self.assertEqual(chats.message(self.app.sources,'notebooklm0')['body']['evidence_class'],'exported_message')
        self.assertEqual(chats.message(self.app.sources,'codex0')['body']['message']['platform'],'codex')
        self.assertEqual(chats.conversation(self.app.sources,'empty')['items'],[])
        self.assertEqual(chats.threads(self.app.sources,'gemini')['items'],[])
    def test_human_reader_keeps_technical_messages_in_original_view(self):
        with sqlite3.connect(self.native) as db:
            db.execute("UPDATE ai_chat_messages SET role='tool' WHERE message_id='codex1'")
            db.execute("UPDATE ai_chat_messages SET content_text='' WHERE message_id='codex2'")
        page=chats.conversation(self.app.sources,'codex',view='human')
        self.assertEqual([m['message_id'] for m in page['items']],['codex0'])
        self.assertEqual(page['technical_or_empty_messages'],2)
        self.assertEqual(len(chats.conversation(self.app.sources,'codex')['items']),3)

    def test_saved_author_correction_reaches_derivative_with_unknown_identity_preserved(self):
        first=self.pin(key='chat-identity-first')
        record=self.app.save_record({'kind':'narrative_entry','title':'Source observation','body':{'text':'A dated source report.','layer':'factual'},'source_refs':[first['id']]},'chat-identity-record')
        a=self.app.evidence_detail(first['id'])['locator']['attribution_profile']
        self.assertEqual(a['source_author'],'Native author');self.assertIsNone(a['agent_instance']);self.assertIsNone(a['source_event_time'])
        with sqlite3.connect(self.native) as db:db.execute("UPDATE ai_chat_messages SET author_name='Corrected declaration' WHERE message_id='notebooklm0'")
        corrected=self.pin(key='chat-identity-corrected');self.assertNotEqual(corrected['id'],first['id'])
        self.assertEqual(self.app.record(record['id'])['lineage']['state'],'needs_review')
        self.assertEqual(self.app.evidence_detail(first['id'])['locator']['attribution_profile']['source_author'],'Native author')
        self.assertEqual(self.app.evidence_detail(corrected['id'])['locator']['attribution_profile']['source_author'],'Corrected declaration')
    def test_pagination_keeps_parent_and_export_positions(self):
        a=chats.conversation(self.app.sources,'notebooklm',limit=1);b=chats.conversation(self.app.sources,'notebooklm',after=a['next_cursor'],limit=1)
        self.assertNotEqual(a['items'][0]['message_id'],b['items'][0]['message_id'])
        m=chats.message(self.app.sources,b['items'][0]['message_id'])['body']['message'];self.assertEqual(m['parent_message_id'],'0');self.assertEqual(m['message_index'],1)
    def test_unicode_pin_expansion_native_immutability_and_discovery(self):
        before=self.native.read_bytes();p=self.pin(limit=1)
        self.assertEqual(self.app.evidence_detail(p['id'])['excerpt'],'🌙');self.assertEqual(self.app.expand_evidence(p['id'],0,1)['text'],'🌙')
        self.assertEqual(before,self.native.read_bytes())
        self.assertIn(p['id'],[r['id'] for r in discovery.search(self.app,{})['items']])
    def test_native_text_and_attribution_drift_preserve_saved_source(self):
        p=self.pin()
        with sqlite3.connect(self.native) as db:db.execute("UPDATE ai_chat_messages SET author_name='Changed author' WHERE message_id='notebooklm0'")
        with self.assertRaises(Refusal):self.app.expand_evidence(p['id'])
        with self.assertRaises(Refusal):chats.pin(self.app,self.payload,'chat-reader-changed')
        self.assertEqual(chats.pin(self.app,self.payload,'chat-reader-pin'),p)
        self.assertIn('Hapa source',self.app.evidence_detail(p['id'])['excerpt'])
    def test_two_interrupted_pins_and_committed_replay_after_unavailable_owner(self):
        r=chats.message(self.app.sources,'notebooklm0');payload={'message_id':'notebooklm0','digest':r['digest']}
        for _ in range(2):
            with patch.object(self.app.store,'event',side_effect=RuntimeError('interrupted')):
                with self.assertRaises(RuntimeError):chats.pin(self.app,payload,'chat-interrupted-pin')
            self.app=Dreamer(self.data);self.assertEqual(self.app.evidence()['items'],[])
        p=chats.pin(self.app,payload,'chat-interrupted-pin');self.native.rename(self.root/'offline.sqlite')
        self.assertEqual(chats.pin(self.app,payload,'chat-interrupted-pin'),p)
    def test_native_binding_and_size_guards(self):
        with sqlite3.connect(self.native) as db:db.execute("UPDATE ai_chat_messages SET metadata_json=? WHERE message_id='notebooklm0'",('x'*8193,))
        with self.assertRaises(Refusal):chats.message(self.app.sources,'notebooklm0')
        self.app.sources.config[chats.SOURCE]['identity']=[-1,-1]
        with self.assertRaises(Refusal):chats.summary(self.app.sources)
    def test_saved_source_enters_existing_mining_and_context(self):
        self.app.refresh([chats.SOURCE],'chat-source-refresh');p=self.pin()
        coverage=self.app.source_coverage();self.assertEqual(coverage['denominators']['families_with_saved_index'],2)
        rid=cycle.prepare(self.app,{'purpose':'Cultivate native exported chats','sources':[chats.SOURCE],'source_refs':[p['id']],'deadline':(datetime.now(timezone.utc)+timedelta(minutes=10)).isoformat(),'stages':[{'step':0,'action':'mine'},{'step':6,'action':'context'}]},'chat-cycle-prepare')['run_id']
        finding={'actor':'Fixture reviewer','method':'Read exact exported passage','text':'A source fragment was reviewed.','limitations':'No independent verification of intent.','candidates':[],'no_candidate_reason':'No distinct useful candidate in this short fragment.'}
        cycle.advance(self.app,{'run_id':rid,'step':0,'mining':finding},'chat-cycle-mine')
        self.assertEqual(cycle.advance(self.app,{'run_id':rid,'step':6},'chat-cycle-context')['state'],'completed_for_scope')

    def test_synthetic_notebook_time_is_not_promoted_to_source_event(self):
        with sqlite3.connect(self.native) as db:db.execute("UPDATE ai_chat_messages SET created_at_source='2020-01-01T00:00:01Z' WHERE message_id='notebooklm0'")
        p=self.pin();ev=self.app.evidence_detail(p['id'])
        self.assertIsNone(ev['source_time']);self.assertEqual(ev['locator']['native_recorded_time'],'2020-01-01T00:00:01Z')
        self.assertIn('not observed message times',ev['locator']['time_basis'])
