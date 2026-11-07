import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from dreamer.origin_reviews import apply, load
from dreamer.repository_census import git_metadata
from dreamer.repository_origins import breakdown


class OriginReviewTests(unittest.TestCase):
    def test_observer_reuses_review_and_refreshes_only_when_review_changes(self):
        from dreamer.service import Dreamer
        from dreamer.repository_census import Census
        from dreamer.repository_assessment import advance, read
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); project=root/'project'; project.mkdir()
            doc=project/'README.md'; doc.write_text('Custom scene composition.')
            app=Dreamer(root/'app'); app.store.initialize()
            census=Census(root/'census',[str(project)]); census.publish(); census.close()
            review={'path':str(project),'category':'Hapa Brewed','role':'Composition',
                    'basis':'Reviewed original composition.', 'reviewed_by':'Fixture',
                    'reviewed_at':'2026-11-07','id':'one',
                    'anchors':[{'file':'README.md','sha256':hashlib.sha256(doc.read_bytes()).hexdigest(),'signal':'Composition'}]}
            path=app.store.root/'repository-origin-reviews.jsonl'; path.write_text(json.dumps(review)+'\n')
            with patch('dreamer.metrics.config',return_value={'repository_census_root':str(root/'census')}):
                inventory={'nodes':[{'path':str(project),'name':'Example'}]}
                advance(app,inventory); first=read(app,detail=str(project))
                advance(app,inventory); self.assertEqual(read(app,detail=str(project))['checked_at'],first['checked_at'])
                review.update(id='two',basis='Reviewed composition; framework attribution retained.')
                with path.open('a') as f:f.write(json.dumps(review)+'\n')
                advance(app,inventory); updated=read(app,detail=str(project))
                self.assertEqual(updated['origin']['review_id'],'two')
                self.assertNotEqual(updated['checked_at'],first['checked_at'])
                self.assertEqual(len(path.read_text().splitlines()),2)

    def test_exact_location_evidence_change_and_conflict(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / 'README.md'; source.write_text('Own application over external framework.')
            review = {'path': str(root), 'category': 'Hapa Brewed', 'role': 'Application',
                      'basis': 'Reviewed native implementation and creation history.',
                      'reviewed_by': 'Fixture reviewer', 'reviewed_at': '2026-11-07', 'id': 'fixture',
                      'anchors': [{'file': 'README.md', 'sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'signal': 'Project purpose'}]}
            path = root / 'repository-origin-reviews.jsonl'; path.write_text(json.dumps(review)+'\n')
            reviews, digest = load(SimpleNamespace(store=SimpleNamespace(root=root)))
            unresolved = {'category': 'Origin unresolved'}
            result = apply(root, {}, unresolved, reviews)
            self.assertEqual(result['category'], 'Hapa Brewed')
            self.assertEqual(apply(root/'same-name-copy', {}, unresolved, reviews), unresolved)
            self.assertEqual(apply(root, {}, {'category': 'Hapa Forked'}, reviews)['category'], 'Conflicting provenance')
            source.write_text('Different project')
            stale = apply(root, {}, unresolved, reviews)
            self.assertEqual(stale['reason'], 'review_evidence_changed')
            self.assertEqual(stale['reviewed_category'], 'Hapa Brewed')
            self.assertEqual(load(SimpleNamespace(store=SimpleNamespace(root=root)))[1], digest)

    def test_dependency_pin_and_checkout_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); f=root/'Package.resolved'; f.write_text('pin')
            review={'category':'Upstream','role':'Dependency','basis':'Exact upstream pin',
                    'reviewed_by':'Fixture','reviewed_at':'2026-11-07','id':'pin',
                    'common_directory':'/store','pinned_revision':'abc',
                    'anchors':[{'file':'Package.resolved','sha256':hashlib.sha256(f.read_bytes()).hexdigest(),'signal':'pin'}]}
            reviews={str(root):review}; scan={'category':'Origin unresolved'}
            self.assertEqual(apply(root,{'common_directory':'/store','revision':'abc'},scan,reviews)['category'],'Upstream')
            self.assertEqual(apply(root,{'common_directory':'/store','revision':'def'},scan,reviews)['category'],'Origin unresolved')
            self.assertEqual(apply(root,{'common_directory':'/replacement','revision':'abc'},scan,reviews)['category'],'Origin unresolved')

    def test_submodule_urls_are_not_repository_remotes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'.git').mkdir()
            (root/'.git/config').write_text('[remote "origin"]\n url = https://github.com/calderwong/example.git\n[submodule "engine"]\n url = https://github.com/other/engine.git\n')
            self.assertEqual(git_metadata(root)['remotes'],['github.com/calderwong/example'])

    def test_reviewed_brewed_counts_are_not_explicit_declarations(self):
        nodes=[{'assessment':{'origin':{'category':'Hapa Brewed','method':'Source and lineage review'}}},
               {'assessment':{'origin':{'category':'Hapa Brewed'}}},
               {'assessment':{'origin':{'category':'Hapa Brewed · declared'}}}]
        result=breakdown(nodes)
        self.assertEqual((result['brewed'],result['brewed_reviewed'],result['brewed_explicit'],result['brewed_declared']),(3,1,1,1))
