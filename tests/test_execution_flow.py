import unittest
import test_cycle as fixture
from dreamer import cycle
from dreamer.execution_flow import view

class ExecutionFlowTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.CycleTests();self.f.setUp();self.addCleanup(self.f.doCleanups)
    def test_saved_dependencies_and_new_output_are_read_without_writes(self):
        f=self.f;rid=f.prepare(f.stages());before=f.app.store.verify_history()
        first=view(f.app,rid)
        self.assertEqual(first['order'],cycle.ORDER)
        self.assertEqual([s['step'] for s in first['steps']],cycle.ORDER)
        self.assertIn({'from':9,'to':10,'kind':'dependency'},first['edges'])
        self.assertFalse(next(s for s in first['steps'] if s['step']==10)['execution']['dependencies_ready'])
        self.assertEqual(before,f.app.store.verify_history())
        cycle.advance(f.app,{'run_id':rid,'step':9,'records':[f.narrative]},'flow-fixture-advance')
        second=view(f.app,rid);stage=next(s for s in second['steps'] if s['step']==9)
        self.assertEqual(stage['execution']['state'],'accepted');self.assertEqual(len(stage['execution']['outputs']),1)
        self.assertTrue(next(s for s in second['steps'] if s['step']==10)['execution']['dependencies_ready'])
    def test_capability_map_and_cycle_paging(self):
        f=self.f
        for i in range(3):f.prepare(f.stages(),key='flow-page-'+str(i))
        page=view(f.app,limit=2);last=view(f.app,after=page['next_after'],limit=2)
        self.assertEqual(page['total_cycles'],3);self.assertEqual(len(last['cycles']),1)
        self.assertIsNone(page['run']);self.assertEqual(page['edges'],[])
        self.assertFalse(any('execution' in s for s in page['steps']))

    def test_counters_refresh_keep_scopes_and_preserve_last_good(self):
        from dreamer import metrics
        app=self.f.app
        initial=view(app)
        by_step={s['step']:s for s in initial['steps']}
        self.assertTrue(all(s['metrics'] for s in initial['steps']))
        self.assertIsNone(by_step[0]['metrics'][0]['value'])
        self.assertEqual(by_step[9]['metrics'][0]['value'],0)
        metrics.enable(app)
        metrics.save(app,'turns',metrics.result([metrics.metric('count','All records',120),metrics.metric('human_turns','Human',70),metrics.metric('unresolved_turns','Unresolved',20)],scope='Captured test edition',source_at='2026-09-01T00:00:00+00:00'))
        metrics.save(app,'nodes',metrics.result([metrics.metric('count','Locations',9)],scope='Partial test census',coverage={'scan_in_progress':True}))
        before=app.store.verify_history()
        first={s['step']:s for s in view(app)['steps']}
        self.assertEqual([m['value'] for m in first[0]['metrics'][:3]],[120,70,20])
        self.assertEqual(first[2]['metrics'][0]['state'],'partial')
        self.assertEqual(first[0]['metrics'][0]['source_at'],'2026-09-01T00:00:00+00:00')
        metrics.save(app,'turns',error='Source offline')
        held={s['step']:s for s in view(app)['steps']}[0]['metrics'][0]
        self.assertEqual((held['value'],held['state'],held['error']),(120,'last_good','Source offline'))
        metrics.save(app,'turns',metrics.result([metrics.metric('count','All records',121)],scope='New edition'))
        self.assertEqual(next(s for s in view(app)['steps'] if s['step']==0)['metrics'][0]['value'],121)
        self.assertEqual(before,app.store.verify_history())

    def test_media_inventory_is_not_delta_work_or_revision_cycle(self):
        import sqlite3,json
        from dreamer.flow_metrics import media_counters
        app=self.f.app;p=self.f.root/'stills.sqlite'
        with sqlite3.connect(p) as db:
            db.executescript('CREATE TABLE cycles(id,slot,state,created,deadline,config_sha,error,updated,inventory); CREATE TABLE items(uuid PRIMARY KEY,state,updated);')
            census={'visible_photos':400000,'admitted_photos':2,'unadmitted_photos':8,'frozen_at':1793914930}
            db.execute('INSERT INTO cycles VALUES(?,?,?,?,?,?,?,?,?)',('capture','capture','held',10,20,'sha',None,15,json.dumps(census)))
            db.execute('INSERT INTO cycles VALUES(?,?,?,?,?,?,?,?,?)',('revision','dreamer-revision:test','held',30,40,'sha',None,35,None))
            db.executemany('INSERT INTO items VALUES(?,?,?)',[('a','indexed',16),('b','pending',17)])
        st=p.stat();app.sources.config['photos-delivery']={'kind':'media_delivery','journals':{'stills':{'path':str(p),'identity':[st.st_dev,st.st_ino]}}}
        counts={m['key']:m for m in media_counters(app)}
        self.assertEqual(counts['stills']['value'],400000)
        self.assertEqual(counts['stills_journal']['value'],2)
        self.assertEqual(counts['stills_indexed']['value'],1)
        self.assertIsNone(counts['video']['value'])
        self.assertIsNone(counts['media_total']['value'])
        self.assertIsNotNone(counts['stills']['source_at'])
