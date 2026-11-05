"""Selected native artwork: bounded owner resolver, no persistent media copies."""
import os
from pathlib import Path
import selectors
import signal
import subprocess
import threading
import time
from .store import Refusal, encoded, digest
from . import native_cards, card_owner

MAX_BYTES=16*1024*1024

def descriptor(app,rid,ordinal):
    selected=native_cards.selected(app.sources,rid,ordinal)
    art=selected.get('artwork')
    if not art:raise Refusal('artwork_pending','This owner design has no saved artwork.',404)
    ref=art.get('storage',{})
    if ref.get('kind')!='external-object':raise Refusal('legacy_artwork_route','This artwork needs its legacy owner viewer; no local media fallback is made.')
    if not isinstance(art.get('sha256'),str) or not __import__('re').fullmatch('[a-f0-9]{64}',art['sha256']) or art['sha256']!=ref.get('sha256'):raise Refusal('invalid_artwork','Native artwork digest is invalid.')
    if type(ref.get('bytes')) is not int or not 24<=ref['bytes']<=MAX_BYTES:raise Refusal('artwork_limit','This artwork exceeds the 16 MiB display bound.')
    if any(type(art.get(k)) is not int or not 1<=art[k]<=4096 for k in ('width','height')) or art['width']*art['height']>4*1024*1024:raise Refusal('artwork_limit','This artwork exceeds the four-megapixel display bound.')
    return selected,{**ref,'width':art['width'],'height':art['height']}


def read(app,rid,ordinal,revision):
    selected,ref=descriptor(app,rid,ordinal)
    if revision!=digest(selected['artwork']):raise Refusal('artwork_changed','The displayed artwork receipt changed. Reload its details before viewing it.')
    c=card_owner.configuration(app)
    if str(Path(c['profile'])/'Hell Week Runs')!=app.sources.config[native_cards.SOURCE]['path']:raise Refusal('artwork_owner_changed','The design source differs from the configured artwork owner.')
    raw=invoke(c,ref)
    if card_owner.configuration(app)!=c:raise Refusal('artwork_owner_changed','The owner reader changed during this request.')
    if len(raw)!=ref['bytes'] or card_owner.sha(raw)!=ref['sha256']:raise Refusal('artwork_changed','Owner bytes differ from this exact artwork receipt.')
    return raw


def invoke(c,ref,*,timeout=30):
    if os.environ.get('HAPA_DREAMER_ROLE'):raise Refusal('worker_recursion','An artwork reader cannot dispatch another worker.')
    helper=Path(__file__).resolve().parents[1]/'scripts/read_builder_artwork.cjs'
    return pipe([c['node'],str(helper),c['root'],str(Path(c['profile'])/'hell-week-storage.json')],encoded(ref).encode(),c['root'],timeout)


def pipe(argv,payload,cwd,timeout):
    if len(payload)>16384:raise Refusal('artwork_reference_limit','The owner reference exceeds the 16 KiB transfer bound.')
    child=None;prior=None;guard=threading.current_thread() is threading.main_thread()
    def interrupted(signum,frame):raise SystemExit(128+signum)
    try:
        if guard:prior=signal.signal(signal.SIGTERM,interrupted)
        child=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=cwd,env={'PATH':'/usr/bin:/bin','HOME':str(Path.home()),'HAPA_DREAMER_ROLE':'artwork-reader','UV_THREADPOOL_SIZE':'1'},start_new_session=True)
        child.stdin.write(payload);child.stdin.close()
        chunks={child.stdout:bytearray(),child.stderr:bytearray()};deadline=time.monotonic()+timeout
        with selectors.DefaultSelector() as poll:
            for stream in chunks:poll.register(stream,selectors.EVENT_READ)
            while poll.get_map():
                left=deadline-time.monotonic()
                if left<=0:raise Refusal('artwork_timeout','Owner artwork read timed out. Saved results remain intact; no automatic retry.')
                for event,_ in poll.select(min(left,.2)):
                    stream=event.fileobj;data=os.read(stream.fileno(),65536)
                    if not data:poll.unregister(stream);continue
                    if len(chunks[stream])+len(data)>(MAX_BYTES if stream is child.stdout else 8192):raise Refusal('artwork_limit','Owner artwork response exceeded its byte limit.')
                    chunks[stream].extend(data)
            try:child.wait(timeout=max(.001,deadline-time.monotonic()))
            except subprocess.TimeoutExpired:raise Refusal('artwork_timeout','Owner reader did not exit within its window.')
        if child.returncode:raise Refusal('owner_artwork_unavailable','Builder could not read the saved artwork. Check the external store and exact owner receipt; nothing was regenerated.')
        return bytes(chunks[child.stdout])
    finally:
        if child:
            try:os.killpg(child.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:child.wait(timeout=2)
            except subprocess.TimeoutExpired:
                try:os.killpg(child.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                child.wait(timeout=2)
            try:os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            for stream in (child.stdin,child.stdout,child.stderr):
                if stream and not stream.closed:stream.close()
        if guard and prior is not None:signal.signal(signal.SIGTERM,prior)
