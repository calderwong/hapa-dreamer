import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from dreamer import protocol_guide as pg
from dreamer.store import Refusal

class ProtocolGuideTests(unittest.TestCase):
    def row(self,slug,title,body,**extra):
        return dict(slug=slug,title=title,summary='',body_md=body,related_json='{}',updated_at='2026-11-07',**extra)
    def test_story_is_reference_despite_protocol_tag(self):
        r=pg.analyze(self.row('hapa-story-book1-event','Book 1: A discovery','Private authored draft reference, not reviewed shared canon.\n\n## Event\n\nA character discovers a machine.'))
        self.assertEqual((r['kind'],r['priority'],r['category']),('story','reference','writing'))
    def test_canonical_standard_precedes_app_and_dated_reports(self):
        r=pg.analyze(self.row('hapa-protocol-standards-canonical-v1','Hapa Protocol Standards','# Hapa Protocol Standards\n\nOperating contract.'))
        self.assertEqual((r['priority'],r['kind']),('start','standard'))
        r=pg.analyze(self.row('hapa-living-light-checkpoint','Saved verification','# A checkpoint\n\nA saved test result.'))
        self.assertEqual((r['priority'],r['kind']),('reference','report'))
        r=pg.analyze(self.row('hapa-dreamer-cycles-v1','Dreamer cycles','# Cycles\n\nOperate the selected cycle.'))
        self.assertEqual((r['priority'],r['kind'],r['category']),('task','guide','dreamer'))
    def test_unknown_is_not_promoted_to_global_requirement(self):
        r=pg.analyze(self.row('new-capability','New capability','# A guide\n\nNew instructions.'))
        self.assertEqual(r['priority'],'task');self.assertEqual(r['category'],'reference')
        self.assertIn('no specific',r['classification_reason'])
    def test_source_excerpt_avoids_generic_catalog_boilerplate(self):
        body='---\ntype: operations-protocol\n---\n# Test\n\nStatus: prototype.\n\nThis actual operating paragraph explains how to retain useful progress and continue from saved work.'
        r=pg.analyze(self.row('test','Test',body))
        self.assertTrue(r['summary'].startswith('This actual'))
    def test_catalog_and_reader_cover_all_records_and_refresh(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'source.db'
            with sqlite3.connect(p) as db:
                db.execute('CREATE TABLE wiki_articles(slug,title,summary,body_md,related_json,updated_at,article_type)')
                for i in range(127):db.execute('INSERT INTO wiki_articles VALUES(?,?,?,?,?,?,?)',(str(i),'Guide '+str(i),'','Useful source '*3000,'{}','2026-11-07','protocol'))
            with patch.object(pg,'path',return_value=p):
                a=pg.collect(None);self.assertEqual(len(a['items']),127)
                self.assertEqual(sum(x['count'] for x in a['guide']['categories']),127)
                self.assertEqual(sum(x['count'] for x in a['guide']['kinds']),127)
                first=pg.article(None,'0');second=pg.article(None,'0',first['next_offset'])
                self.assertEqual(first['text']+second['text'],'Useful source '*3000)
                with self.assertRaises(Refusal):pg.article(None,'absent')
                with sqlite3.connect(p) as db:db.execute("INSERT INTO wiki_articles VALUES('new','New','','Changed source','{}','2026-11-07','protocol')")
                self.assertEqual(pg.collect(None)['metrics'][0]['value'],128)
                with self.assertRaises(Refusal):pg.article(None,'0',-1)
    def test_teaching_card_not_another_standard(self):
        r=pg.analyze(self.row('hapa-durable-work-card-01-v1','Work Card','# A teaching card'))
        self.assertEqual((r['kind'],r['priority']),('teaching','reference'))

if __name__=='__main__':unittest.main()
