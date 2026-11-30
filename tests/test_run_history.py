import unittest
import test_cycle as fixtures
from dreamer.store import Refusal


class RunHistoryTests(unittest.TestCase):
    setUp=fixtures.CycleTests.setUp
    prepare=fixtures.CycleTests.prepare

    def test_cycle_detail_is_bounded_and_pages_preserve_every_event(self):
        rid=self.prepare([{'step':9,'action':'author'}])
        with self.app.store.connect(write=True) as db:
            for i in range(75):
                self.app.store.event(db,'fixture.progress',{'run_id':rid,'number':i,'text':'x'*2048},'history-fixture-'+str(i))
            expected=[r['seq'] for r in db.execute("SELECT seq FROM events WHERE json_extract(payload,'$.run_id')=? ORDER BY seq DESC",(rid,))]
        before=self.app.store.verify_history()
        run=self.app.run(rid)
        self.assertEqual(len(run['history']),30)
        found=[r['seq'] for r in reversed(run['history'])];cursor=run['history_page']['next_before']
        # Concurrent new events must not shift or repeat the earlier pages.
        with self.app.store.connect(write=True) as db:
            self.app.store.event(db,'fixture.new',{'run_id':rid},'history-fixture-new')
        while cursor is not None:
            page=self.app.run_history(rid,cursor,17)
            found.extend(r['seq'] for r in page['items']);cursor=page['next_before']
        self.assertEqual(found,expected)
        self.assertEqual(self.app.run(rid,history_limit=0)['history'],[])
        self.assertTrue(self.app.store.verify_history()['ok'])
        self.assertTrue(before['ok'])

    def test_history_respects_current_source_restriction(self):
        rid=self.prepare([{'step':9,'action':'author'}])
        with self.app.store.connect(write=True) as db:
            self.app.store.event(db,'fixture.secret',{'run_id':rid,'secret':'not disclosed'},'history-secret')
            db.execute('UPDATE evidence SET restricted=1 WHERE id=?',(self.ev,))
        page=self.app.run_history(rid)
        self.assertTrue(page['items'])
        self.assertTrue(all('withheld' in x['payload'] for x in page['items']))

    def test_invalid_cursors_and_limits_refuse(self):
        rid=self.prepare([{'step':9,'action':'author'}])
        for before,limit in [(0,30),(None,0),(None,101)]:
            with self.assertRaises(Refusal):self.app.run_history(rid,before,limit)


if __name__=='__main__':unittest.main()
