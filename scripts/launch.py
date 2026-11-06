#!/usr/bin/env python3
"""Foreground local launcher: reuse exact authenticated owner, or serve in process."""
import http.client
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from dreamer.server import serve


def existing_owner(data,port=8824):
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=2)
    try:
        try:c.request('GET','/health');r=c.getresponse();raw=r.read(4097)
        except ConnectionRefusedError:return False
        if r.status!=200 or len(raw)>4096 or json.loads(raw).get('owner')!='hapa-dreamer':
            raise RuntimeError('The local port belongs to another or unverified service. It was left unchanged.')
        c.close();c=http.client.HTTPConnection('127.0.0.1',port,timeout=2)
        token=(data/'api-token').read_text().strip()
        c.request('GET','/capabilities',headers={'Authorization':'Bearer '+token})
        r=c.getresponse();raw=r.read(16385)
        if r.status!=200 or len(raw)>16384 or json.loads(raw).get('owner')!='hapa-dreamer':
            raise RuntimeError('Another Dreamer instance could not be matched to this private store. No restart was attempted.')
        return True
    finally:c.close()


def main():
    data=ROOT/'data'
    if not (data/'dreamer.sqlite').is_file() or not (data/'api-token').is_file():
        raise RuntimeError('Initialize Dreamer explicitly using the README before launching.')
    if existing_owner(data):
        print('Hapa Dreamer is already available: http://127.0.0.1:8824/')
        return
    print('Hapa Dreamer: http://127.0.0.1:8824/\nKeep this window open. Control-C stops only this web app.',flush=True)
    serve(data,8824)


if __name__=='__main__':
    try:main()
    except Exception as exc:
        import traceback
        error=traceback.format_exc()[-32000:]
        try:(ROOT/'data'/'last-server-error.log').write_text(error)
        except OSError:pass
        print('Dreamer was not started: '+str(exc),file=sys.stderr);sys.exit(1)
