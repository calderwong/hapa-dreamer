import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
from dreamer.service import Dreamer
from dreamer.repository_census import Census
from dreamer.repository_assessment import advance,read
from dreamer.repository_assessment import inspect,provenance

class AssessmentTests(unittest.TestCase):
    def test_natural_ownership_and_manifest_owner_forms(self):
        for owner in ['Hapa.ai / Calder Wong','Hapa.ai','Calder Wong','HAPA','hapa-example',{'name':'Hapa.ai / Calder Wong'}]:
            with self.subTest(owner=owner):
                result=provenance(Path('/x'),[],{'owner':owner},{},'')
                self.assertEqual(result['category'],'Hapa Brewed · declared')
        doc='The current Hapa UI prototype is attributed to Hapa.ai / Calder Wong unless a file says otherwise.'
        self.assertEqual(provenance(Path('/x'),[('README.md',doc,'x')],{},{},'')['category'],'Hapa Brewed · declared')

    def test_project_wrapper_and_component_adaptation_are_distinct(self):
        doc='A local studio around **SenseNova-6.8-Code2Video**.\nUpstream ownership is preserved.\nThe renderer is adapted from upstream.'
        result=provenance(Path('/x'),[('README.md',doc,'x')],{},{},'')
        self.assertEqual(result['category'],'Hapa Integrated');self.assertTrue(result['evidence'])
        self.assertEqual(provenance(Path('/x'),[('README.md','The renderer is adapted from upstream.','x')],{},{},'')['category'],'Origin unresolved')
        self.assertEqual(provenance(Path('/x'),[('docs/PROVENANCE.md','This repository is a fork of ExampleEngine.','x')],{},{},'')['category'],'Hapa Forked')

    def test_dependencies_examples_and_negation_do_not_claim_ownership(self):
        docs=['Uses React and FFmpeg.','This project is not owned by Hapa.','Hapa Example is not owned by Hapa.',
              '```md\nHapa relationship: Owned\n```',
              '<!-- HAPA_ECOSYSTEM_CONTEXT_START -->\nHapa relationship: Owned\n<!-- HAPA_ECOSYSTEM_CONTEXT_END -->',
              'Example: Hapa relationship: Owned', '> Hapa relationship: Owned']
        for doc in docs:
            with self.subTest(doc=doc):self.assertEqual(provenance(Path('/x'),[('README.md',doc,'x')],{},{},'')['category'],'Origin unresolved')
        self.assertEqual(provenance(Path('/x'),[],{'owner':'Third party Hapa integration'},{},'')['category'],'Origin unresolved')

    def test_resume_reuses_completed_roots_and_refresh_observes_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);app=Dreamer(p/'app');app.store.initialize();c=Census(p/'census',[str(p/'sources')]);c.publish();c.close()
            nodes=[]
            for name in ['one','two','three']:
                root=p/name;root.mkdir();(root/'README.md').write_text('# Example\nHapa relationship: Owned.');nodes.append({'path':str(root),'name':name})
            with patch('dreamer.metrics.config',return_value={'repository_census_root':str(p/'census')}):
                advance(app,{'nodes':nodes},seconds=0);first=read(app)['items'][0]['checked_at']
                advance(app,{'nodes':nodes},seconds=0);advance(app,{'nodes':nodes},seconds=0)
                self.assertEqual(read(app)['total'],3);self.assertEqual(read(app)['items'][0]['checked_at'],first)
                (Path(nodes[0]['path'])/'README.md').write_text('# Example\nHapa relationship: Adapted.')
                with app.store.connect(write=True) as db:db.execute("INSERT OR REPLACE INTO meta VALUES('repository_assessment_refresh_at','2099-01-01')")
                advance(app,{'nodes':nodes},seconds=0)
                self.assertEqual(read(app,detail=nodes[0]['path'])['origin']['category'],'Hapa Forked')
    def test_declarations_and_client_requests_do_not_pass_protocol(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'hapa-node.json').write_text('{"parity":{"ui":true,"api":true,"cli":true}}');(p/'web').mkdir();(p/'web/app.js').write_text("fetch('/health'); fetch('/capabilities');")
            v=inspect(p);checks={c['id']:c for c in v['checks']}
            self.assertEqual(checks['api_health']['state'],'Not established');self.assertEqual(checks['parity_verified']['state'],'Not verified');self.assertEqual(v['origin']['category'],'Origin unresolved')
    def test_real_entrypoints_and_corrected_docs_refresh(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'server.py').write_text("from fastapi import FastAPI\napp=FastAPI()\n@app.get('/health')\ndef health():return {}")
            (p/'README.md').write_text('# Hapa thing\nHapa relationship: Adapted.\nPrototype.\n')
            a=inspect(p);self.assertEqual(a['origin']['category'],'Hapa Forked');self.assertTrue(next(c for c in a['checks'] if c['id']=='api_health')['evidence'])
            (p/'README.md').write_text('# Hapa thing\nHapa relationship: Integrated.\nPrototype.\n')
            b=inspect(p);self.assertEqual(b['origin']['category'],'Hapa Integrated');self.assertNotEqual(a['fingerprint'],b['fingerprint'])
    def test_cli_requires_health_and_capabilities_commands(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);entry=p/'cli.py';entry.write_text('import argparse\np=argparse.ArgumentParser()\n')
            self.assertEqual(inspect(p)['entrypoints']['CLI'],'Partial source')
            entry.write_text(entry.read_text()+"commands=p.add_subparsers()\ncommands.add_parser('health')\ncommands.add_parser('capabilities')\n")
            self.assertEqual(inspect(p)['entrypoints']['CLI'],'Source found')
    def test_exact_register_match_and_conflicting_provenance(self):
        register='| MTPLX | **Adapted + Integrated** | [fork](https://github.com/calderwong/mtplx) | [original](https://github.com/youssofal/mtplx) | boundary |'
        self.assertEqual(provenance(Path('/x'),[],{}, {'remotes':['github.com/calderwong/mtplx']},register)['category'],'Hapa Forked')
        self.assertEqual(provenance(Path('/x'),[],{}, {'remotes':['github.com/youssofal/mtplx']},register)['category'],'Upstream')
        self.assertEqual(provenance(Path('/x'),[('README.md','Hapa relationship: Owned.','x')],{}, {'remotes':['github.com/youssofal/mtplx']},register)['category'],'Conflicting provenance')
        self.assertEqual(provenance(Path('/x'),[('README.md','The original implementation is upstream.','x')],{}, {},'')['category'],'Origin unresolved')
