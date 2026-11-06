import unittest,json
from unittest.mock import patch
import test_domain as fixtures
from dreamer import lineage
from dreamer.store import Refusal

class ScopedLineageTests(unittest.TestCase):
    setUp=fixtures.DomainTests.setUp
    tearDown=fixtures.DomainTests.tearDown
    record=fixtures.DomainTests.record

    def populate(self):
        def seed(db):
            db.executemany("INSERT INTO evidence(id,source_id,native_id,revision,kind,title,excerpt,locator,observed_at,truth) VALUES(?,'source',?,'1','document','Unrelated','','{}','2026-11-05','fixture')",[('filler:'+str(i),'other:'+str(i)) for i in range(4001)])
            return {'ok':True}
        self.app.store.mutation('scope-unrelated-evidence',{},seed)
        self.source.write_text('Current selected evidence beyond the overview.');self.app.refresh(['source'],'scope-new-source')
        with self.app.store.connect() as db:self.ref=json.loads(db.execute("SELECT body FROM sources WHERE id='source'").fetchone()[0])['record_ids'][0]
        r=self.app.save_record(self.record(),'scope-new-record')
        return {'kind':'record','id':r['id'],'revision':r['revision']}

    def test_new_selection_admits_and_later_correction_requires_exact_review(self):
        t=self.populate()
        with self.app.store.connect() as db:
            _,overview=lineage.analyze(self.app,db);self.assertFalse(overview['complete'])
            lineage.require_current(self.app,db,t)
        d=lineage.detail(self.app,t);self.assertTrue(d['coverage']['complete']);self.assertFalse(d['descendant_scope']['coverage']['complete'])
        self.assertLess(d['coverage']['inspected']['evidence'],10)
        self.source.write_text('A later correction outside the first 4,000.');self.app.refresh(['source'],'scope-later-correction')
        with self.app.store.connect() as db:
            with self.assertRaises(Refusal) as e:lineage.require_current(self.app,db,t)
            self.assertEqual(e.exception.code,'lineage_review_required')
        d=lineage.detail(self.app,t);self.assertEqual(d['state'],'needs_review')
        lineage.review(self.app,{'target':t,'impact_digest':d['impact_digest'],'author':'Fixture','reason':'This record explicitly describes the previous dated observation.','decision':'valid_for_frozen_scope'},'scope-valid-review')
        with self.app.store.connect() as db:lineage.require_current(self.app,db,t)
        self.app.store.mutation('scope-restrict',{},lambda db:(db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,)) and {'ok':True}))
        with self.app.store.connect() as db:
            with self.assertRaises(Refusal):lineage.require_current(self.app,db,t)

    def test_missing_and_oversized_dependencies_never_appear_complete(self):
        r=self.app.save_record(self.record(),'scope-bounded-record');t={'kind':'record','id':r['id'],'revision':1}
        with self.app.store.connect() as db:
            with patch('dreamer.lineage_scope.MAX_TARGET_ROWS',1):
                with self.assertRaises(Refusal) as e:lineage.require_current(self.app,db,t)
                self.assertEqual(e.exception.code,'lineage_scope_limit')
            with self.assertRaises(Refusal) as e:lineage.require_current(self.app,db,{'kind':'evidence','id':'missing'})
            self.assertEqual(e.exception.code,'lineage_scope_incomplete')

    def test_focused_and_complete_overview_have_identical_causes(self):
        r=self.app.save_record(self.record(),'scope-parity-record');t={'kind':'record','id':r['id'],'revision':1}
        self.source.write_text('Changed original.');self.app.refresh(['source'],'scope-parity-change')
        with self.app.store.connect() as db:
            g,_=lineage.analyze(self.app,db);f,_=lineage.analyze(self.app,db,t)
            k=lineage.identity('record',r['id'],1)
            self.assertEqual(g[k]['impact_digest'],f[k]['impact_digest'])
