"""Explicit, read-only native inventory previews with durable Dreamer history."""
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import sys
import threading
import time
from .store import Refusal, digest, encoded, now


def code_digest(root):
    package = Path(root) / 'turn_ledger'
    paths = sorted(package.glob('*.py'))
    if not paths or len(paths) > 512:
        raise Refusal('capture_owner_changed', 'Native package inventory is unavailable or outside its limit.')
    total = 0; hashes = []
    for p in paths:
        if p.resolve() != p or not p.is_file():
            raise Refusal('capture_owner_changed', 'Native source path is redirected.')
        total += p.stat().st_size
        if total > 16 * 1024 * 1024:
            raise Refusal('capture_owner_changed', 'Native source exceeds the reviewed 16 MiB limit.')
        hashes.append([p.name, hashlib.sha256(p.read_bytes()).hexdigest()])
    return digest(hashes)


def configuration(app, source):
    from .capture import configuration as source_config
    cfg = source_config(app.sources, source)
    p = app.store.root / 'capture-owner.json'
    if p.is_symlink() or not p.is_file() or p.stat().st_size > 8192:
        raise Refusal('capture_owner_unconfigured', 'The native capture preview route has not been registered.')
    c = json.loads(p.read_text()); root = Path(c['root']); database = Path(cfg['path'])
    if c.get('source') != source or c.get('native_source') != 'source:codex-local-default':
        raise Refusal('capture_owner_unconfigured', 'This source has no reviewed capture preview route.')
    if root.resolve() != root or database.resolve() != database or not database.is_file():
        raise Refusal('capture_owner_changed', 'Owner or database path changed; inspect the registered route.')
    st = database.stat()
    if str(database) != c['database'] or [st.st_dev, st.st_ino] != c['database_identity'] or code_digest(root) != c['code_digest']:
        raise Refusal('capture_owner_changed', 'Native code or database identity changed; no owner command was started.')
    return c


def command(c):
    return [sys.executable, '-E', '-s', '-B', '-m', 'turn_ledger', 'bulk-plan',
            '--state-root', str(Path(c['database']).parent), '--source-id', c['native_source'],
            '--actor-ref', 'actor:hapa-dreamer-preview', '--dry-run', '--preserve-pause']


def invoke(c, *, timeout=20):
    """One child, no shell/worker children; bounded pipe bytes and cleanup."""
    if os.environ.get('HAPA_DREAMER_ROLE'):
        raise Refusal('worker_recursion', 'A worker cannot dispatch a native capture preview.')
    child = None; prior = None; guard = threading.current_thread() is threading.main_thread()
    def interrupted(signum, frame): raise SystemExit(128 + signum)
    try:
        if guard: prior = signal.signal(signal.SIGTERM, interrupted)
        child = subprocess.Popen(command(c), cwd=c['root'], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            env={'PATH':'/usr/bin:/bin', 'PYTHONDONTWRITEBYTECODE':'1', 'HAPA_DREAMER_ROLE':'capture-preview'})
        chunks = {child.stdout:bytearray(), child.stderr:bytearray()}; size = 0
        deadline = time.monotonic() + timeout
        with selectors.DefaultSelector() as poll:
            for stream in chunks: poll.register(stream, selectors.EVENT_READ)
            while poll.get_map():
                remaining = deadline - time.monotonic()
                if remaining <= 0: raise Refusal('capture_preview_timeout', 'Native preview exceeded its 20-second window; no automatic retry.')
                for item, _ in poll.select(min(remaining, .2)):
                    data = os.read(item.fileobj.fileno(), 4096)
                    if not data: poll.unregister(item.fileobj); continue
                    size += len(data)
                    if size > 65536: raise Refusal('capture_receipt_limit', 'Native output exceeded 64 KiB; no capture was requested.')
                    chunks[item.fileobj].extend(data)
            try: child.wait(timeout=max(.001, deadline-time.monotonic()))
            except subprocess.TimeoutExpired: raise Refusal('capture_preview_timeout', 'Native preview did not exit within its window.')
        try: result = json.loads(chunks[child.stdout if child.returncode == 0 else child.stderr])
        except (ValueError, UnicodeError): raise Refusal('capture_receipt_invalid', 'Native preview returned no valid JSON receipt.')
        if not isinstance(result, dict): raise Refusal('capture_receipt_invalid', 'Native receipt is not an object.')
        if child.returncode != 0 or result.get('ok') is not True:
            # Only typed codes reach UI/history. Never forward arbitrary CLI text.
            code = result.get('error', '')
            if not isinstance(code, str) or not re.fullmatch('[a-z][a-z0-9_]{0,100}', code): code = 'native_preview_failed'
            raise Refusal(code, 'Native capture preview refused; controls and source state were left unchanged.')
        return result
    finally:
        if child:
            if child.poll() is None:
                child.terminate()
                try: child.wait(timeout=2)
                except subprocess.TimeoutExpired: child.kill(); child.wait(timeout=2)
            for stream in (child.stdout, child.stderr):
                if stream: stream.close()
        if guard and prior is not None: signal.signal(signal.SIGTERM, prior)


def receipt(value, c):
    if not isinstance(value, dict) or value.get('mode') != 'dry_run' or value.get('source_id') != c['native_source'] or value.get('ok') is not True:
        raise Refusal('capture_receipt_mismatch', 'Native receipt does not match the selected read-only operation.')
    for field in ('files', 'captured_bytes', 'previous_cursor_bytes'):
        if type(value.get(field)) is not int or value[field] < 0:
            raise Refusal('capture_receipt_mismatch', 'Native inventory counts are invalid.')
    if not 1 <= value['files'] <= 100000 or value['previous_cursor_bytes'] > value['captured_bytes'] or not re.fullmatch('[0-9a-f]{64}', str(value.get('inventory_digest', ''))):
        raise Refusal('capture_receipt_mismatch', 'Native inventory identity or bounds are invalid.')
    fields = ('source_id','files','captured_bytes','previous_cursor_bytes','inventory_digest')
    r = {k:value[k] for k in fields}
    if value.get('source_set_digest') is not None:
        if not re.fullmatch('[0-9a-f]{64}',str(value['source_set_digest'])):raise Refusal('capture_receipt_mismatch','Invalid native source-set identity.')
        r['source_set_digest']=value['source_set_digest']
    r['pending_bytes'] = r['captured_bytes'] - r['previous_cursor_bytes']
    r['basis'] = 'Registered file metadata and prior byte cursors; content is verified during native staging. A preview is not a reserved capture.'
    return r


def preview(app, p, key):
    if not isinstance(p, dict) or set(p) - {'source'}:
        raise Refusal('invalid_capture_preview', 'Choose only a registered Ledger source.', 400)
    source = p.get('source', 'turns-ledger')
    if not isinstance(source, str) or not 1 <= len(source) <= 200 or not isinstance(key, str) or not 8 <= len(key) <= 200:
        raise Refusal('invalid_capture_preview', 'Use a registered source and stable request key.', 400)
    # Read-only owner work happens outside a local writer transaction. A saved
    # replay returns its dated observation without rescanning growing files.
    request = {'operation':'capture_preview', **p}
    with app.store.connect() as db:
        old = db.execute('SELECT input_digest,response FROM requests WHERE id=?', (key,)).fetchone()
        if old:
            if old['input_digest'] != digest(request): raise Refusal('request_key_conflict', 'Key belongs to different content.')
            return json.loads(old['response'])
    started = time.monotonic(); c = None; error = None; inventory = None
    try:
        c = configuration(app, source)
        inventory = receipt(invoke(c), c)
        if configuration(app, source) != c:
            raise Refusal('capture_owner_changed', 'Owner configuration changed during preview.')
    except (Refusal, OSError, ValueError, KeyError, TypeError) as exc:
        error = {'code':exc.code if isinstance(exc, Refusal) else 'capture_preview_unavailable',
                 'message':str(exc) if isinstance(exc, Refusal) else 'Native preview is unavailable; inspect owner configuration.'}
        inventory = None
    elapsed = round(time.monotonic()-started, 3); at = now()
    def save(db):
        rid = 'capture-preview:' + digest(key)[:24]
        holds = ['Preview made no native writes. Start capture explicitly to process this exact inventory.',
                 'Capture uses128GiB whole-owner /12GiB incremental bounds and preserves native pauses; no model or schedule is started.',
                 'Reading-edition publication is deferred. New captured messages enter native search first.']
        m = {'kind':'capture_preview', 'source':source, 'observed_at':at, 'owner':'hapa-turns-ledger',
             'source_refs':[], 'inventory':inventory, 'error':error, 'duration_seconds':elapsed,
             'native_dispatch':'none', 'execution_holds':holds,
             'owner_identity':{k:c[k] for k in ('root','database','database_identity','code_digest','native_source')} if c else None,
             'scope':'Registered local Codex inventory only; other harness acquisition remains separate.'}
        state = 'preview_failed' if error else 'preview_observed'
        db.execute('INSERT INTO runs VALUES(?,?,?,?,?,?,?)', (rid,state,'Capture preview · local Codex',encoded(m),at,at,'Capture not dispatched'))
        app.store.event(db,'capture.preview_observed',{'run_id':rid,'state':state,'source':source,'inventory':inventory,'error':error,'duration_seconds':elapsed},key)
        return {'ok':error is None,'run_id':rid,'status':state,'manifest':m}
    return app.store.mutation(key, request, save)


def latest(app):
    from .service import unpack
    with app.store.connect() as db:
        row = db.execute("SELECT * FROM runs WHERE json_extract(manifest,'$.kind')='capture_preview' ORDER BY created_at DESC,rowid DESC LIMIT 1").fetchone()
    return {'latest':unpack(row) if row else None, 'scope':'Last saved preview; explicitly preview again to inspect newer growth.'}
