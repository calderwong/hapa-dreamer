"""Private, attributed origin reviews; exact locations, evidence and history.

No project code, Git commands, network or GUI is executed. This augments the
declaration scanner with completed investigation, not a name-based guess.
"""
import hashlib
import json
from pathlib import Path

MAX_REVIEWS_BYTES = 4 * 1024 * 1024
MAX_ANCHOR_BYTES = 1024 * 1024
CATEGORIES = {'Hapa Brewed', 'Hapa Forked', 'Hapa Integrated', 'Upstream'}


def load(app):
    path = app.store.root / 'repository-origin-reviews.jsonl'
    if not path.exists():
        return {}, 'none'
    with path.open('rb') as stream:
        raw = stream.read(MAX_REVIEWS_BYTES + 1)
    if len(raw) > MAX_REVIEWS_BYTES:
        raise ValueError('Origin review history exceeds its 4 MiB allowance; previous assessments retained.')
    reviews = {}
    for line in raw.splitlines():
        if not line.strip():
            continue
        review = json.loads(line)
        if (review.get('category') not in CATEGORIES or not review.get('basis')
                or not review.get('reviewed_by') or not review.get('reviewed_at')
                or not review.get('anchors') or not Path(review.get('path', '')).is_absolute()):
            raise ValueError('Invalid origin review; previous assessments retained.')
        reviews[review['path']] = review
    return reviews, hashlib.sha256(raw).hexdigest()


def apply(root, git, scanned, reviews):
    review = (reviews or {}).get(str(root))
    if not review:
        return scanned
    gaps = []
    expected_store = review.get('common_directory')
    if expected_store and git.get('common_directory') != expected_store:
        gaps.append('The checkout no longer points to the reviewed Git history store.')
    if review.get('pinned_revision') and git.get('revision') != review['pinned_revision']:
        gaps.append('The dependency revision differs from the reviewed upstream pin.')
    evidence = []
    for anchor in review['anchors']:
        path = Path(anchor['file'])
        if not path.is_absolute():
            path = root / path
        try:
            with path.open('rb') as stream:
                raw = stream.read(MAX_ANCHOR_BYTES + 1)
            valid = len(raw) <= MAX_ANCHOR_BYTES and hashlib.sha256(raw).hexdigest() == anchor['sha256']
        except OSError:
            valid = False
        if not valid:
            gaps.append('Reviewed evidence changed or is unavailable: ' + anchor['file'])
        evidence.append({'file': anchor['file'], 'line': anchor.get('line', 1),
                         'read_sha256': anchor['sha256'], 'signal': anchor['signal']})
    common = {'reviewed_by': review['reviewed_by'], 'reviewed_at': review['reviewed_at'],
              'review_id': review['id'], 'role': review['role'],
              'method': 'Source and lineage review', 'evidence': evidence,
              'lineage': review.get('lineage', []), 'reviewed_category': review['category']}
    if gaps:
        return dict(common, category='Origin unresolved', reason='review_evidence_changed',
                    basis='A previous origin review needs a focused update.', gaps=gaps,
                    next_action='Review the changed evidence listed below; retain the previous finding as dated history.')
    # A later explicit contradictory declaration must not be hidden by a review.
    scanned_category = scanned['category'].replace(' · declared', '')
    if scanned_category not in {'Origin unresolved', review['category']}:
        return dict(common, category='Conflicting provenance',
                    basis='The current declaration scan differs from the retained source review.',
                    scan_finding=scanned, next_action='Reconcile the current declaration with the cited source review.')
    return dict(common, category=review['category'], basis=review['basis'],
                qualification='Reviewed project relationship, including explicitly labeled inference; not a claim that every dependency, asset or quoted source was created by Hapa.')
