import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from dreamer.metrics_inventory import expand,parse_map,catalog,enrich
from dreamer.metrics_files import scan_chunk,start_scan

class InventoryTests(unittest.TestCase):
    def test_explicit_paths_aliases_shared_boards_and_missing_measurements(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'app';source.mkdir();alias=root/'alias';alias.symlink_to(source);owner=root/'owner';(owner/'config/projects').mkdir(parents=True)
            for id,p in [('app-board',str(source)),('quest-board',str(alias)),('no-link',None)]:
                (owner/'config/projects'/f'{id}.json').write_text(json.dumps({'name':id,'protocol':{'questKeeper':{'nodePath':p}}}))
            node_map=root/'NODE_MAP.md';node_map.write_text('## Media\n| Node | Local path | Status | Role | Ecosystem meaning |\n| Related program | `$HAPA_TEST_ROOT` (related integration source) | Draft | Proposal | board `hapa-other` |\n| App | `$HAPA_TEST_ROOT` | Prototype | Make pictures | board `hapa-other` |\n')
            audit=root/'audit.json';audit.write_text('{"repositories":[]}')
            with patch('dreamer.metrics_inventory.config',return_value={'node_map_path':str(node_map),'node_path_roots':{'HAPA_TEST_ROOT':str(source)}}),patch('dreamer.metrics_inventory.path',return_value=str(audit)),patch('dreamer.ecosystem.owner',return_value=owner):
                c=catalog(object());self.assertEqual(len(c['nodes']),1);self.assertEqual(c['nodes'][0]['group'],'Media');self.assertEqual(c['nodes'][0]['name'],'App');self.assertEqual(set(c['nodes'][0]['board_ids']),{'app-board','quest-board'});self.assertEqual(c['projects']['no-link']['node_ids'],[])
    def test_unknown_macro_stays_unknown(self):
        self.assertIsNone(expand('$HAPA_UNKNOWN_ROOT/a',{}));self.assertIsNone(expand('relative/path',{}))
    def test_map_preserves_role_and_status_without_interpreting_as_runtime(self):
        row=parse_map('## Trust\n| Keys | `$HAPA_DESKTOP_ROOT/keys` | Core | Key storage | board `hapa-app-keys` |')[0]
        self.assertEqual(row['board_ids'],['hapa-app-keys']);self.assertEqual(row['group'],'Trust');self.assertEqual(row['declared_stage'],'Core')
    def test_unity_assets_code_is_measured_but_media_and_build_cache_are_not(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'Assets').mkdir();(root/'Library').mkdir();(root/'build-hapa-cpp').mkdir();(root/'build-hapa-cpp/generated.cpp').write_text('not source')
            (root/'Assets/code.cs').write_text('one\ntwo\n');(root/'Assets/guide.md').write_text('three doc words');(root/'Assets/image.png').write_bytes(b'image');(root/'Library/generated.cs').write_text('skip')
            s=start_scan()
            while not scan_chunk(root,s):pass
            self.assertEqual(s['lines'],2);self.assertEqual(s['document_words'],3)

    def test_board_totals_deduplicate_shared_roots_and_keep_unknown_footprints(self):
        from dreamer.metrics_inventory import board_metrics
        from contextlib import contextmanager
        import sqlite3
        @contextmanager
        def registry(_):
            db=sqlite3.connect(':memory:');db.row_factory=sqlite3.Row
            db.execute('CREATE TABLE hapa_nodes(node_id,label,node_type,source_path,description)')
            try:yield db
            finally:db.close()
        inv={'nodes':[{'id':'/a','path':'/a','name':'App','group':'Tools','board_ids':['b1','b2']},{'id':'/b','path':'/b','name':'Pending','group':'Tools','board_ids':['b3']}],'projects':{'b1':{'node_ids':['/a']},'b2':{'node_ids':['/a']},'b3':{'node_ids':['/b']}},'map_path':'map'}
        boards=[{'id':id,'name':id,'registered':True,'counts':{'done':2,'ready':1},'state':'available'} for id in ['b1','b2','b3','no-link']]
        p={'boards':boards,'history':[],'issues':[],'read_at':'2026-11-06','scope':'All','history_meaning':'Events'}
        with patch('dreamer.metrics_inventory.catalog',return_value=inv),patch('dreamer.metrics_inventory.path',return_value='db'),patch('dreamer.metrics_inventory.dbread',registry),patch('dreamer.ecosystem.portfolio',return_value=p),patch('dreamer.metrics_files.read_state',return_value={'items':[{'id':'/a','lines':100,'document_words':200,'documents':2}]}):
            value=board_metrics(object());rows={r['id']:r for r in value['items']};totals={m['key']:m['value'] for m in value['metrics']}
            self.assertEqual(totals['lines'],100);self.assertEqual(totals['words'],200)
            self.assertEqual(rows['b1']['lines'],rows['b2']['lines']);self.assertIsNone(rows['b3']['lines']);self.assertIsNone(rows['no-link']['lines'])
            self.assertEqual(value['gap']['shared_roots'],1);self.assertEqual(value['gap']['unmapped_boards'],1)
