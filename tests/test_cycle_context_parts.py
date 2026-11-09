import json
import copy
import unittest
from dreamer import cycle_context_parts
from dreamer.store import encoded, Refusal
import test_cycle as fixtures

class ContextPartsTests(unittest.TestCase):
    setUp=fixtures.CycleTests.setUp

    def test_large_snapshot_roundtrips_without_truncation_and_keeps_permissions(self):
        packet={'schema':'hapa.dreamer.cycle-context.v1','cycle_id':'cycle:test',
            'stages':[{'step':9,'name':'Narrative','action':'author','state':'pending','reason':'still open','outputs':[]}],
            'outputs':[], 'targets':[], 'added_reading_batches':[],
            'text':'A growing dream with preserved output history.','goals':[]}
        packet['stages'][0]['outputs']=[{'id':'output:'+str(i),'revision':1,'digest':'a'*64,'title':'節'*80} for i in range(180)]
        with self.app.store.connect(write=True) as db:
            summary,refs=cycle_context_parts.compact(self.app,db,packet,[self.ev],'parts-test')
        self.assertLess(len(encoded(summary).encode()),16000)
        records=[self.app.record(p['id'],p['revision']) for p in summary['detail_parts']]
        self.assertEqual(json.loads(''.join(r['body']['text'] for r in records)),packet)
        self.assertEqual(records[0]['source_refs'],[self.ev])
        with self.assertRaises(Refusal):self.app.save_record({'id':records[0]['id'],'expected_revision':1,'kind':'context','title':'Overwrite','body':records[0]['body'],'source_refs':[self.ev]},'overwrite-page')
        with self.app.store.connect(write=True) as db:db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        with self.app.store.connect() as db:
            with self.assertRaises(Refusal):self.app.permitted_record(db,records[0]['id'],1)

    def test_repaired_context_does_not_keep_current_failure_text(self):
        from dreamer import cycle
        self.prepare=fixtures.CycleTests.prepare.__get__(self)
        rid=self.prepare([{'step':6,'action':'context'}])
        with self.app.store.connect(write=True) as db:
            db.execute("UPDATE units SET result=json_set(result,'$.reason','old failure','$.execution_error','old_error') WHERE run_id=? AND stage='6'",(rid,))
        cycle.advance(self.app,{'run_id':rid,'step':6},'clear-repaired-context')
        u=next(x for x in self.app.run(rid)['units'] if x['stage']=='6')
        self.assertEqual(u['status'],'accepted')
        self.assertNotIn('execution_error',u['result'])
        self.assertNotIn('reason',u['result'])

    def test_small_context_stays_inline(self):
        p={'text':'small'}
        self.assertEqual(cycle_context_parts.compact(None,None,p,[],None),(p,[]))
