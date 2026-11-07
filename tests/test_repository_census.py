import json
from pathlib import Path
import tempfile
import unittest
from dreamer.repository_census import Census,classify

class CensusTests(unittest.TestCase):
    def test_cache_git_marker_is_not_a_repository(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'.git').mkdir();(p/'package.json').write_text('[]')
            item=classify(p,{'.git','package.json'},None)
            self.assertEqual(item['kind'],'Git metadata marker (unresolved)')
            self.assertFalse(item['hapa_association'])
    def test_full_discovery_resume_aliases_dependencies_and_new_round(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);root=p/'source';(root/'hapa-one/.git').mkdir(parents=True);(root/'hapa-one/.git/HEAD').write_text('a'*40);(root/'hapa-one/package.json').write_text('{"name":"hapa-one"}')
            (root/'hapa-one/node_modules/dep/.git').mkdir(parents=True);(root/'hapa-one/node_modules/dep/.git/HEAD').write_text('b'*40)
            (root/'hapa-one/nested').mkdir();(root/'hapa-one/nested/pyproject.toml').write_text('[project]');(root/'alias').symlink_to(root/'hapa-one');(root/'loop').symlink_to(root)
            c=Census(p/'out',[str(root)]);c.step(.001);c.close();c=Census(p/'out');c.step(.001);c.close();c=Census(p/'out')
            with self.assertRaises(BlockingIOError):Census(p/'out')
            while c.get('state')!='enumerated':c.step(.05)
            r=c.publish();self.assertEqual(c.db.execute('SELECT count(*) FROM findings').fetchone()[0],3);self.assertEqual(sum(i['kind']=='Git checkout / worktree' for i in r['items']),2);self.assertTrue(any(i['context']=='Dependency / package store' for i in r['items']));self.assertTrue(r['alias_count'])
            (root/'hapa-two').mkdir();(root/'hapa-two/pyproject.toml').write_text('[project]');c.begin_round()
            while c.get('state')!='enumerated':c.step(.05)
            r=c.publish();self.assertTrue(any(i['name']=='hapa-two' for i in r['items']));self.assertEqual(c.db.execute('SELECT count(*) FROM findings').fetchone()[0],4);self.assertIsNotNone(r['previous_completed']);c.close()
