"""File-based, one-child integration against scoped owner CLI + synthetic DB."""
import hashlib
import json
import sqlite3
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import test_research as fixtures
from dreamer import knowledge, research
from dreamer.service import Dreamer
from dreamer.store import Refusal

OWNER=Path('/Users/calderwong/Documents/Codex/2026-05-25/can-you-grab-my-1-amazon/hapa_second_brain/protocol_catalog.py')

class KnowledgeTests(unittest.TestCase):
    tearDown=fixtures.ResearchTests.tearDown
    base=fixtures.ResearchTests.base
    gap=fixtures.ResearchTests.gap
    brief=fixtures.ResearchTests.brief
    start=fixtures.ResearchTests.start
    result=fixtures.ResearchTests.result
    dossier=fixtures.ResearchTests.dossier
    def setUp(self):
        if not OWNER.is_file():self.skipTest('Reviewed local Second Brain CLI unavailable; integration not qualified')
        fixtures.ResearchTests.setUp(self)
        self.root=self.root.resolve()
        module=self.root/'protocol_catalog.py';module.write_bytes(OWNER.read_bytes())
        self.native=self.root/'owner.sqlite'
        with sqlite3.connect(self.native) as db:
            db.execute('CREATE TABLE wiki_articles(article_id TEXT PRIMARY KEY,slug TEXT UNIQUE,title TEXT,article_type TEXT,summary TEXT,body_md TEXT,related_json TEXT,created_at TEXT,updated_at TEXT)')
            db.execute('CREATE VIRTUAL TABLE article_fts USING fts5(article_id UNINDEXED,title,summary,body_md)')
        st=self.native.stat();self.config={'module':str(module),'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest(),'database':str(self.native),'database_identity':[st.st_dev,st.st_ino]}
        (self.data/'knowledge-owner.json').write_text(json.dumps(self.config))
        r=self.start(passes=1);c=research.claim(self.app,{'run_id':r['run_id'],'worker':'Fixture','lease_seconds':10},'knowledge-research-claim')
        research.submit(self.app,self.result(c),'knowledge-research-submit')
        self.saved=research.finish(self.app,{'run_id':r['run_id'],'title':'Fixture cited dossier','dossier':self.dossier()},'knowledge-research-finish')
        self.prepared=knowledge.prepare(self.app,{'record_id':self.saved['id'],'revision':1,'author':'Fixture researcher'},'knowledge-prepare-fixture')
        self.rid=self.prepared['run_id']
    def action(self,action,key):return knowledge.advance(self.app,{'run_id':self.rid,'action':action},key)
    def count(self):
        with sqlite3.connect(self.native) as db:return db.execute('SELECT count(*) FROM wiki_articles').fetchone()[0]
    def test_exact_private_projection_readback_and_replay(self):
        self.assertEqual(self.count(),0)
        self.assertEqual(self.action('check','knowledge-check-first')['state'],'ready')
        out=self.action('apply','knowledge-apply-first');self.assertEqual(out['state'],'needs_reconciliation')
        self.assertEqual(self.count(),1)
        self.assertEqual(self.action('apply','knowledge-apply-first'),out)
        self.assertEqual(self.action('check','knowledge-readback-first')['state'],'acknowledged')
        run=Dreamer(self.data).run(self.rid)
        self.assertTrue(run['delivery_telemetry']['acknowledged']);self.assertEqual(run['delivery_telemetry']['apply_attempts'],1)
        self.assertIn('not canon',run['prepared_document']);self.assertTrue(self.app.record(self.saved['id'])['knowledge_delivery'])
        with sqlite3.connect(self.native) as db:
            row=db.execute('SELECT article_type,related_json FROM wiki_articles').fetchone()
            self.assertEqual(row[0],'research');self.assertEqual(json.loads(row[1])['provenance']['record_id'],self.saved['id'])
            self.assertEqual(db.execute('SELECT count(*) FROM protocol_document_revisions').fetchone()[0],1)
        self.assertTrue(self.app.store.verify_history()['ok'])
    def test_two_lost_acknowledgements_reconcile_without_duplicate_write(self):
        self.action('check','knowledge-precheck-ambiguous')
        original=knowledge.invoke
        def lost(m,apply):original(m,apply);raise SystemExit(73)
        with patch('dreamer.knowledge.invoke',side_effect=lost):
            with self.assertRaises(SystemExit):self.action('apply','knowledge-lost-apply')
        self.assertEqual(self.count(),1)
        with self.assertRaises(Refusal):self.action('apply','knowledge-lost-apply')
        self.app=Dreamer(self.data)
        with patch('dreamer.knowledge.time.time',return_value=time.time()+31),patch('dreamer.knowledge.invoke',side_effect=lost):
            with self.assertRaises(SystemExit):self.action('check','knowledge-lost-check')
        self.app=Dreamer(self.data)
        with patch('dreamer.knowledge.time.time',return_value=time.time()+62):
            self.assertEqual(self.action('check','knowledge-final-check')['state'],'acknowledged')
        self.assertEqual(self.app.run(self.rid)['delivery_telemetry']['apply_attempts'],1)
        self.assertEqual(self.count(),1)
    def test_withdrawal_retains_visible_metadata_and_blocks_dispatch(self):
        self.app.store.mutation('withdraw-knowledge-source',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        with self.assertRaises(Refusal):self.action('check','knowledge-withdraw-check')
        summary=next(r for r in self.app.runs()['items'] if r['id']==self.rid)
        self.assertEqual(summary['visibility']['category'],'restriction');self.assertEqual(summary['delivery_telemetry']['apply_attempts'],0)
        from dreamer.visibility import snapshot
        self.assertTrue(any(x['id']==self.rid for x in snapshot(self.app)['affected']))
        self.assertEqual(self.count(),0)
    def test_changed_payload_route_and_precheck_rejected(self):
        with self.assertRaises(Refusal):self.action('apply','knowledge-no-precheck')
        folder=Path(self.app.run(self.rid)['manifest']['folder']);(folder/'dossier.md').write_text('changed')
        with self.assertRaises(Refusal):self.action('check','knowledge-changed-payload')
        self.assertIn('changed',self.app.run(self.rid)['payload_visibility']['reason'])
        self.assertEqual(self.count(),0)
    def test_attempts_survive_new_keys_and_reprepare(self):
        for i in range(3):
            self.action('check','knowledge-budget-check-'+str(i))
            with patch('dreamer.knowledge.invoke',side_effect=Refusal('fixture_failure','Deliberate pre-write failure')):
                self.assertFalse(self.action('apply','knowledge-budget-apply-'+str(i))['ok'])
        self.action('check','knowledge-budget-check-final')
        with self.assertRaises(Refusal):self.action('apply','knowledge-budget-exhausted')
        with self.assertRaises(Refusal):knowledge.prepare(self.app,{'record_id':self.saved['id'],'revision':1,'author':'Fixture'},'knowledge-no-reset')
        self.assertEqual(self.app.run(self.rid)['delivery_telemetry']['apply_attempts'],3)
    def test_native_conflict_remains_visible_and_untouched(self):
        m=self.app.run(self.rid)['manifest']
        with sqlite3.connect(self.native) as db:
            db.execute('INSERT INTO wiki_articles VALUES(?,?,?,?,?,?,?,?,?)',(m['article']['article_id'],m['article']['slug'],'Foreign article','protocol','','untouched','{}','',''))
        out=self.action('check','knowledge-native-conflict')
        self.assertFalse(out['ok']);self.assertEqual(out['state'],'needs_reconciliation')
        self.assertIn('ownership conflict',out['error']['reason'])
        with sqlite3.connect(self.native) as db:self.assertEqual(db.execute('SELECT body_md FROM wiki_articles').fetchone()[0],'untouched')

    def test_timeout_owns_cleanup_and_explicit_child_configuration(self):
        import subprocess
        from unittest.mock import Mock
        child=Mock();child.communicate.side_effect=subprocess.TimeoutExpired('fixture',20)
        child.poll.return_value=None;child.wait.side_effect=[subprocess.TimeoutExpired('fixture',2),-9]
        with patch('dreamer.knowledge.subprocess.Popen',return_value=child) as start:
            with self.assertRaises(Refusal) as exc:knowledge.invoke(self.app.run(self.rid)['manifest'],False)
        self.assertEqual(exc.exception.code,'owner_timeout');child.terminate.assert_called_once();child.kill.assert_called_once()
        args,kwargs=start.call_args;self.assertEqual(args[0][1:4],['-E','-s','-B']);self.assertEqual(args[0][-1],'--check')
        self.assertNotIn('shell',kwargs);self.assertEqual(set(kwargs['env']),{'PATH','PYTHONDONTWRITEBYTECODE','HAPA_DREAMER_ROLE'})
        self.assertEqual(kwargs['env']['HAPA_DREAMER_ROLE'],'knowledge-owner')

    def test_live_intent_prevents_overlapping_owner_dispatch(self):
        with patch('dreamer.knowledge.invoke',side_effect=SystemExit(73)):
            with self.assertRaises(SystemExit):self.action('check','knowledge-inflight-intent')
        with patch('dreamer.knowledge.invoke') as invoke:
            with self.assertRaises(Refusal) as exc:self.action('check','knowledge-overlap-refused')
            self.assertEqual(exc.exception.code,'delivery_in_flight');invoke.assert_not_called()

    def test_observed_change_holds_new_write_but_allows_prior_write_readback(self):
        self.action('check','knowledge-lineage-precheck')
        self.action('apply','knowledge-lineage-write')
        self.source.write_text('New evidence changes the applicability of the earlier dossier.')
        self.app.refresh(['source'],'knowledge-lineage-refresh')
        with patch('dreamer.knowledge.invoke') as invoke:
            with self.assertRaises(Refusal) as e:self.action('apply','knowledge-lineage-held')
            self.assertEqual(e.exception.code,'lineage_review_required');invoke.assert_not_called()
        self.assertEqual(self.action('check','knowledge-lineage-reconcile')['state'],'acknowledged')
        run=self.app.run(self.rid);self.assertEqual(run['lineage']['state'],'needs_review')
        self.assertEqual(run['delivery_telemetry']['apply_attempts'],1)
