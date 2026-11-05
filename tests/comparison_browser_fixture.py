"""Finite, isolated browser proof. Synthetic receipts/pixels; never invokes Builder.

Run with the qualified Python and --manifest /private/tmp/...json. The server
owns no children/threads and expires after 30 minutes. --outputs reads that
manifest and attaches two synthetic receipts to the one UI-created child run.
Aggregate temporary ceiling: 16 MiB including SQLite/journals, four <=64 KiB
PNG fixtures, controls and logs; no native data or credentials are copied.
The original manifest/output hashes are checked before and after the review.
"""
import argparse
import contextlib
import hashlib
import io
import json
from pathlib import Path
import secrets
import signal
import struct
import sys
import tempfile
import zlib
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dreamer import artwork, card_owner, comparison
from dreamer.service import Dreamer
from dreamer.server import Server
from dreamer.store import Store, Refusal, digest, encoded, now


def png(card, variant):
    width, height = 256, 384
    rows = bytearray()
    color = ((245, 178, 56), (78, 212, 230))[variant]
    for y in range(height):
        rows.append(0)
        for x in range(width):
            dx, dy = x - 128, y - 180
            shape = (abs(dx) < 48 and abs(dy) < 72) if card == 0 else abs(dx) + abs(dy) < 90
            inner = (abs(dx) < 28 and abs(dy) < 50) if card == 0 else abs(dx) + abs(dy) < 58
            rim = 12 < x < 243 and (y in range(14, 20) or y in range(364, 370))
            pixel = (250, 242, 219) if inner else color if shape or rim else (18, 25, 40)
            rows.extend(pixel)
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    raw = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b'')
    assert len(raw) < 65536
    return raw


def attach(app, rid, root, variant):
    run = app.run(rid); m = run['manifest']
    assert len(m['members']) == 2
    native = 'hw-' + ('11111111-1111-4111-8111-111111111111' if variant == 0 else '22222222-2222-4222-8222-222222222222')
    folder = root / 'profile' / 'Hell Week Runs' / native
    assert not folder.exists(), 'Synthetic output receipt already exists; do not replay.'
    folder.mkdir(parents=True)
    cards, receipts = [], []
    for n, member in enumerate(m['members']):
        r = app.record(member['id'], member['revision']); b = r['body']
        raw = png(n, variant); sha = hashlib.sha256(raw).hexdigest()
        (root / 'objects' / (sha + '.png')).write_bytes(raw)
        image = {'sha256': sha, 'width': 256, 'height': 384, 'receivedAt': now(), 'fixture': True,
                 'storage': {'kind': 'external-object', 'sha256': sha, 'bytes': len(raw)}}
        source = {k: r[k] for k in ('id', 'revision', 'digest')}
        cid = 'synthetic-card-' + str(n)
        cards.append({'id': cid, 'state': 'saved', 'chunkId': 'synthetic-source', 'image': image,
                      'reviewedDesign': {'sourceOwner': 'hapa-dreamer', 'source': source},
                      'design': {'title': b['name'], 'summary': b['description'], 'flavor_text': b['flavor_text'],
                                 'skills': b['abilities'], 'parameters': [], 'no_parameters_reason': b['no_parameters_reason'], 'image_prompt': b['image_prompt']}})
        receipts.append({'id': cid, 'source': source, 'state': 'saved', 'image': image, 'registration': None, 'fixture': True})
    (folder / 'run.json').write_text(encoded({'id': native, 'schema': 'hapa.builder-hell-week.v1', 'name': 'SYNTHETIC ' + m['model'], 'state': 'fixture_saved', 'cards': cards, 'config': {'imageModel': m['model'], 'quality': 'synthetic'}, 'sourceHash': digest('synthetic'), 'planHash': digest('synthetic-plan')}))
    (folder / 'source.json').write_text(encoded({'chunks': [{'id': 'synthetic-source', 'spans': [{'text': 'Synthetic Card comparison fixture; no user source or model output.'}]}]}))
    report = {'cards': receipts}
    def save(db):
        card_owner.accept_report(app, db, {'illustration_run': rid, 'owner': 'hapa-avatar-builder', 'native_run': native}, report)
        app.store.event(db, 'fixture.owner_outputs_observed', {'run_id': rid, 'native_run': native, 'synthetic': True}, 'fixture-outputs-' + str(variant))
        return {'ok': True, 'run_id': rid, 'native_run': native}
    return app.store.mutation('fixture-outputs-' + str(variant), report, save)


def seed(root):
    data = root / 'data'; Store(data).initialize()
    (root / 'objects').mkdir(); (root / 'profile' / 'Hell Week Runs').mkdir(parents=True)
    source = root / 'source.md'; source.write_text('SYNTHETIC ACCEPTANCE SOURCE. Preserve exact Card designs and compare separate model outputs without replacing the originals.\n')
    (data / 'sources.json').write_text(encoded({'source': {'kind': 'document', 'path': str(source), 'title': 'SYNTHETIC comparison evidence'}, 'builder-cards': {'kind': 'builder_cards', 'path': str(root / 'profile' / 'Hell Week Runs')}}))
    (data / 'api-token').write_text(secrets.token_urlsafe(32)); (data / 'api-token').chmod(0o600)
    app = Dreamer(data); app.refresh(['source'], 'fixture-source-refresh')
    ref = app.evidence()['items'][0]['id']; members = []
    for name, subject in [('SYNTHETIC Source Lantern', 'a lantern'), ('SYNTHETIC Sixfold Lens', 'a faceted lens')]:
        body = {'name': name, 'description': 'A synthetic design for checking exact source and model-output association.', 'flavor_text': 'Keep the source in sight.', 'abilities': [{'name': 'Trace', 'purpose': 'Follow the evidence', 'trigger': 'Inspect a comparison', 'effect': 'Open the exact source', 'limits': 'A proposed metaphor, not an executable power', 'implementation_status': 'proposed'}], 'parameters': [], 'no_parameters_reason': 'No game or operational parameters apply to this synthetic concept.', 'image_prompt': 'Portrait illustration of ' + subject + ' above a midnight archive, centered composition, a bright rim of light, graphic geometric style; no text or logos. Synthetic fixture only.'}
        r = app.save_record({'kind': 'card_design', 'title': name, 'body': body, 'source_refs': [ref]}, 'fixture-design-' + str(len(members)))
        members.append({'id': r['id'], 'revision': r['revision']})
    s = app.save_record({'kind': 'card_set', 'title': 'SYNTHETIC two-Card comparison', 'body': {'members': members}, 'source_refs': [ref]}, 'fixture-set-create')
    rid = app.prepare_card_run({'set_id': s['id'], 'set_revision': 1, 'model': 'fixture-model-amber', 'settings': {'width': 1024, 'height': 1536}, 'purpose': 'SYNTHETIC baseline: two preserved amber outputs'}, 'fixture-parent-run')['run_id']
    attach(app, rid, root, 0)
    frozen = app.run(rid)['manifest']; commitments = []
    with app.store.connect() as db:
        for member in frozen['members']:
            q = db.execute('SELECT body,state FROM queue WHERE id=?', (rid + ':' + member['id'],)).fetchone()
            commitments.append({**{k: member[k] for k in ('id', 'revision', 'design_digest', 'prompt_digest')}, 'queue_state': q['state'], 'owner_receipt': json.loads(q['body'])['owner_receipt']})
    return app, {'root': str(root), 'data': str(data), 'parent': rid, 'parent_manifest_digest': digest(frozen), 'parent_outputs': commitments}


def main():
    p = argparse.ArgumentParser(); p.add_argument('--manifest', type=Path, required=True); p.add_argument('--outputs', action='store_true'); p.add_argument('--check', action='store_true'); a = p.parse_args()
    if a.outputs or a.check:
        info = json.loads(a.manifest.read_text()); root = Path(info['root']); app = Dreamer(Path(info['data']))
        with app.store.connect() as db:
            candidates = [row['id'] for row in db.execute("SELECT id FROM runs WHERE json_extract(manifest,'$.model')='fixture-model-cyan'")]
        assert len(candidates) == 1, 'Create exactly one fixture-model-cyan comparison in the UI.'
        child = candidates[0]; assert app.run(child)['manifest']['parent_run'] == info['parent']
        if a.outputs:
            print(encoded(attach(app, child, root, 1))); return
        view = comparison.compare(app, info['parent'], child)
        assert digest(app.run(info['parent'])['manifest']) == info['parent_manifest_digest']
        assert view['output_commitments'][info['parent']] == info['parent_outputs']
        assert len(view['reviews']) == 1 and view['reviews'][0]['matches_current_outputs']
        assert view['reviews'][0]['body']['preferred_run'] == child
        assert all(row['left']['prompt_digest'] == row['right']['prompt_digest'] for row in view['rows'])
        assert len({s['owner_receipt']['image']['sha256'] for row in view['rows'] for s in (row['left'], row['right'])}) == 4
        token = (app.store.root / 'api-token').read_text().strip()
        def get(route):
            with urlopen(Request(info['url'] + route, headers={'Authorization': 'Bearer ' + token}), timeout=5) as response:
                return response.read()
        assert json.loads(get('/v1/dreamer/card-runs/compare?' + urlencode({'left': info['parent'], 'right': child}))) == view
        from dreamer.__main__ import main as cli
        output = io.StringIO()
        with patch.object(sys, 'argv', ['dreamer', '--data', info['data'], 'compare-card-runs', info['parent'], child]), contextlib.redirect_stdout(output):
            assert cli() == 0
        assert json.loads(output.getvalue()) == view
        for row in view['rows']:
            for side in ('left', 'right'):
                member = row[side]; receipt = member['owner_receipt']
                raw = get('/v1/dreamer/native-cards/artwork?' + urlencode({'run_id': receipt['run_id'], 'ordinal': member['owner_ordinal'], 'revision': digest(receipt['image'])}))
                assert hashlib.sha256(raw).hexdigest() == receipt['image']['sha256']
                assert len(raw) == receipt['image']['storage']['bytes']
        total = sum(f.stat().st_size for f in root.rglob('*') if f.is_file()); assert total < 16 * 1024 * 1024
        print(encoded({'ok': True, 'synthetic': True, 'parent': info['parent'], 'child': child, 'comparison': view, 'api_cli_domain_equal': True, 'four_http_image_digests_verified': True, 'parent_manifest_and_receipts_unchanged': True, 'temporary_bytes': total, 'history': app.store.verify_history(), 'scope': 'Actual UI/API/domain and image integrity; synthetic owner receipt/configuration/byte resolver. No provider, native write or custody qualification.'})); return
    with tempfile.TemporaryDirectory(prefix='dreamer-comparison-browser-') as tmp:
        root = Path(tmp).resolve(); app, info = seed(root)
        def config(_): return {'profile': str(root / 'profile')}
        def read_bytes(c, ref): return (root / 'objects' / (ref['sha256'] + '.png')).read_bytes()
        def forbidden(*args, **kwargs): raise Refusal('synthetic_fixture_only', 'This fixture cannot dispatch native work.')
        with patch.object(card_owner, 'configuration', side_effect=config), patch.object(card_owner, 'invoke', side_effect=forbidden), patch.object(artwork, 'invoke', side_effect=read_bytes):
            server = Server(('127.0.0.1', 0), app.store.root)
            info['url'] = server.origin; a.manifest.write_text(encoded(info)); a.manifest.chmod(0o600)
            print(encoded({'url': server.origin, 'root': str(root), 'synthetic': True, 'expiry_seconds': 1800}), flush=True)
            def stop(*_): raise KeyboardInterrupt()
            signal.signal(signal.SIGTERM, stop); signal.signal(signal.SIGALRM, stop); signal.alarm(1800)
            try: server.serve_forever(poll_interval=.25)
            except KeyboardInterrupt: pass
            finally: server.server_close(); signal.alarm(0)


if __name__ == '__main__': main()
