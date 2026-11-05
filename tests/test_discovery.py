import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from dreamer.service import Dreamer
from dreamer.store import Store, Refusal
from dreamer import discovery as d


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(prefix='hapa-dreamer-discovery-')
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name);self.data=self.root/'data';Store(self.data).initialize()
        self.source=self.root/'source.md';self.source.write_text('Shared fact with caveat, a 100% literal match. Straße.')
        (self.data/'sources.json').write_text(json.dumps({'fixture':{'kind':'document','path':str(self.source),'title':'Original evidence'}}))
        self.app=Dreamer(self.data);self.app.refresh(['fixture'],'initial-discovery-refresh')
        self.ref=self.app.evidence()['items'][0]['id']
        self.entry=self.app.save_record(self.payload('First chronicle'),'first-chronicle')

    def payload(self, title, **extra):
        return {'kind':'narrative_entry','title':title,'source_refs':[self.ref],
                'body':{'text':'Shared fact with caveat.','layer':'factual'},**extra}

    def query(self, **kw):return d.search(self.app,kw)

    def freeze(self, report, members=None, key='frozen-discovery'):
        p={'mode':'cohort','title':'Exact evidence set','author':'Fixture reader',
           'criteria':report['criteria'],'watermark':report['watermark'],
           'members':members or [d.target(x) for x in report['items']]}
        return p,d.save(self.app,p,key)

    def test_literal_unicode_filters_dates_and_read_only(self):
        old=self.app.store.verify_history()
        self.assertEqual(len(self.query(q='STRASSE')['items']),1)
        self.assertEqual(len(self.query(q='100%')['items']),1)
        self.assertEqual(len(self.query(type='record',kind='narrative_entry')['items']),1)
        # Document filesystem time is not silently substituted for source time.
        r=self.query(type='record',date_kind='source_time',**{'from':'2026-01-01'})
        self.assertEqual(r['items'],[]);self.assertEqual(r['unknown_dates_before_date_filter'],1)
        for bad in [{'sort':'random'},{'from':'2026-2-1'},{'from':'2026-03-01','to':'2026-02-01'},{'arbitrary':'x'}]:
            with self.assertRaises(Refusal):d.search(self.app,bad)
        self.assertEqual(old,self.app.store.verify_history())

    def test_watermark_rejects_changed_query_and_source_but_saved_query_reexecutes(self):
        first=d.search(self.app,{},limit=1)
        second=d.search(self.app,{},after=1,limit=1,watermark=first['watermark'])
        self.assertNotEqual(first['items'][0]['id'],second['items'][0]['id'])
        with self.assertRaises(Refusal):d.search(self.app,{'q':'changed'},after=1,watermark=first['watermark'])
        saved=d.save(self.app,{'mode':'query','title':'Chronicles','author':'Reader','criteria':{'type':'record'}},'reusable-search')
        # Saving criteria does not invalidate the content selection.
        d.search(self.app,{},after=1,watermark=first['watermark'])
        self.app.save_record(self.payload('Second chronicle'),'second-chronicle')
        with self.assertRaises(Refusal) as e:d.search(self.app,{},after=1,watermark=first['watermark'])
        self.assertEqual(e.exception.code,'search_changed')
        v=d.detail(self.app,saved['id']);self.assertEqual(len(d.search(self.app,v['criteria'])['items']),2)

    def test_frozen_editions_reopen_and_permissions_precede_matching(self):
        report=self.query(type='record');p,saved=self.freeze(report)
        self.app.save_record(self.payload('Corrected',id=self.entry['id'],expected_revision=1),'corrected-entry')
        self.assertEqual(d.detail(self.app,saved['id'])['items'][0]['title'],'First chronicle')
        app=Dreamer(self.data);self.assertEqual(d.save(app,p,'frozen-discovery'),saved)
        with app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ref,))
        hidden=d.search(app,{'q':'Shared fact'})
        self.assertEqual(hidden['items'],[]);self.assertEqual(len(hidden['coverage']['excluded']),2)
        raw=json.dumps(hidden);self.assertNotIn('Shared fact with caveat',raw);self.assertNotIn('Corrected',raw)
        item=d.detail(app,saved['id'])['items'][0]
        self.assertIn('visibility',item);self.assertNotIn('title',item)

    def test_selection_binds_exact_members_and_preserves_two_lost_ack_replays(self):
        report=self.query();before=self.app.store.verify_history()['events']
        for i in range(2):
            key='lost-discovery-'+str(i);p,saved=self.freeze(report,key=key)
            self.assertEqual(d.save(Dreamer(self.data),p,key),saved)
        self.assertEqual(self.app.store.verify_history()['events'],before+2)
        bad=[{**d.target(report['items'][0]),'digest':'forged'}]
        with self.assertRaises(Refusal):self.freeze(report,bad,key='forged-selection')
        with self.assertRaises(Refusal):self.freeze(report,[d.target(report['items'][0])]*2,key='duplicate-selection')
        self.assertEqual(self.app.store.verify_history()['events'],before+2)

    def test_queue_run_access_and_mutable_commitments(self):
        design=self.app.save_record({'kind':'card_design','title':'Keeper','source_refs':[self.ref],'body':{
            'name':'Keeper','description':'Record evidence','flavor_text':'Hold the thread','abilities':[],
            'parameters':[],'no_parameters_reason':'No operational parameters','image_prompt':'A luminous keeper'}},'keeper-design')
        cardset=self.app.save_record({'kind':'card_set','title':'Keepers','source_refs':[self.ref],
            'body':{'members':[{'id':design['id'],'revision':1}]}},'keepers-set')
        self.app.prepare_card_run({'set_id':cardset['id'],'set_revision':1,'model':'fixture'},'keepers-run')
        report=self.query(type='queue');self.assertEqual(len(report['items']),1)
        p,saved=self.freeze(report)
        with self.app.store.connect(write=True) as db:db.execute("UPDATE queue SET state='changed',version=2")
        v=d.detail(self.app,saved['id'])['items'][0]
        self.assertEqual(v['visibility']['code'],'selection_changed');self.assertEqual(v['revision'],1)
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1')
        r=self.query();self.assertEqual(r['items'],[])
        self.assertEqual({x['type'] for x in r['coverage']['excluded']},{'evidence','record','run','queue'})

    def test_caps_fail_explicitly_and_failed_save_is_atomic(self):
        report=self.query();before=self.app.store.verify_history()
        with patch('dreamer.discovery.MAX_BYTES',1):
            with self.assertRaises(Refusal) as e:self.query()
            self.assertEqual(e.exception.code,'discovery_limit')
        with patch('dreamer.store.MAX_LOCAL_BYTES',1):
            with self.assertRaises(Refusal):self.freeze(report)
        self.assertEqual(self.app.store.verify_history(),before)
        self.assertEqual(d.saved(self.app)['items'],[])

    def test_native_access_change_invalidates_pagination_without_local_write(self):
        first=self.query();history=self.app.store.verify_history()
        with patch.object(self.app,'check_evidence',side_effect=Refusal('source_restricted','Native policy changed',403)):
            with self.assertRaises(Refusal) as e:d.search(self.app,{},after=1,watermark=first['watermark'])
            self.assertEqual(e.exception.code,'search_changed')
        self.assertEqual(self.app.store.verify_history(),history)

    def test_selection_can_span_pages_without_snapshotting_payloads(self):
        for i in range(41):self.app.save_record(self.payload('Chronicle '+str(i)),'chronicle-'+str(i))
        first=d.search(self.app,{'type':'record'},limit=30)
        second=d.search(self.app,{'type':'record'},after=30,limit=30,watermark=first['watermark'])
        refs=[d.target(first['items'][0]),d.target(second['items'][-1])]
        p,v=self.freeze(first,refs)
        self.assertEqual(v['members'],refs)
        self.assertNotIn('Shared fact',json.dumps(v))
        self.assertEqual(len(d.detail(self.app,v['id'])['items']),2)




    def test_old_observations_do_not_consume_current_catalog_bounds(self):
        baseline=self.query()
        with self.app.store.connect(write=True) as db:
            original=dict(db.execute('SELECT * FROM evidence WHERE id=?',(self.ref,)).fetchone())
            # Historical payloads must not crowd out the actual current scope.
            columns=','.join(original);sql='INSERT INTO evidence('+columns+') VALUES('+','.join('?' for _ in original)+')'
            for n in range(4002):
                row={**original,'id':'old:'+str(n),'excerpt':'x'*(d.MAX_BYTES+1) if n==0 else 'older'}
                db.execute(sql,list(row.values()))
        result=self.query()
        self.assertEqual(result['total'],baseline['total'])
        self.assertEqual(result['coverage']['older_observations_omitted'],4002)
        self.assertEqual(result['coverage']['serialized_input_bytes'],baseline['coverage']['serialized_input_bytes'])
        self.assertEqual(result['watermark'],baseline['watermark'])

    def test_native_query_intent_survives_reopen_without_source_reads_or_result_copy(self):
        payload={'mode':'query','title':'Video and chapter research','author':'Reader',
                 'criteria':{'q':'Hapa','actor':'__unknown__'},
                 'native':{'groups':['concepts','media'],'media_kind':'video','concept_level':'chapters','filters':{'sort':'oldest','date_kind':'recorded_time','actor':'__unknown__','from':'2020-01-01'}}}
        # Native sources are deliberately not registered. Saving intent is valid
        # even when an owner is offline; opening detail must not query that owner.
        with patch('dreamer.native_discovery.search',side_effect=AssertionError('unexpected native read')):
            saved=d.save(self.app,payload,'native-settings')
            reopened=Dreamer(self.data)
            self.assertEqual(d.save(reopened,payload,'native-settings'),saved)
            view=d.detail(reopened,saved['id'])
            self.assertEqual(view['native'],{'groups':['media','concepts'],'media_kind':'video','concept_level':'chapters','filters':d.native_filters(payload['native']['filters'])})
            self.assertEqual(view['criteria']['actor'],'__unknown__')
            self.assertEqual(d.saved(reopened)['items'][0]['native'],view['native'])
            self.assertNotIn('members',view);self.assertNotIn('watermark',view)

    def test_legacy_query_does_not_invent_native_coverage(self):
        view=d.save(self.app,{'mode':'query','title':'Old saved view','author':'Reader','criteria':{}},'legacy-query')
        self.assertNotIn('native',d.detail(self.app,view['id']))
        explicit=d.save(self.app,{'mode':'query','title':'Saved only','author':'Reader','native':{'groups':[]}},'saved-only-query')
        self.assertEqual(d.detail(self.app,explicit['id'])['native']['groups'],[])

    def test_invalid_native_intent_is_atomic_and_not_a_frozen_membership(self):
        before=self.app.store.verify_history()
        for i,native in enumerate([None,[],{'groups':['media','media']},{'groups':['unknown']},
            {'groups':[{}]},{'groups':'media'},{'groups':['media'],'media_kind':'movie'},
            {'concept_level':[]},{'groups':[],'watermark':'invented'},{'mode':'embedding'},{'filters':[]},{'filters':{'date_kind':'guessed'}}]):
            with self.assertRaises(Refusal):
                d.save(self.app,{'mode':'query','title':'Invalid','author':'Reader','native':native},'bad-native-'+str(i))
        with self.assertRaises(Refusal):
            d.save(self.app,{'mode':'cohort','title':'Not frozen','author':'Reader','native':{'groups':['media']}},'native-cohort')
        with self.assertRaises(Refusal):
            d.save(self.app,{'mode':'query','title':'Long','author':'Reader','criteria':{'q':'x'*201},'native':{'groups':['media']}},'long-native')
        self.assertEqual(self.app.store.verify_history(),before)


if __name__=='__main__':unittest.main()
