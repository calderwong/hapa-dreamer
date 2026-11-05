"""Finite browser fixture: synthetic owner outcomes, existing catalog, no children.

At most 16 MiB temporary data, 30-minute alarm, explicit session cleanup.
The native dispatcher is substituted; no Photos, model or launchd operation.
"""
import argparse
import json
from pathlib import Path
import secrets
import signal
import sqlite3
import sys
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import test_media_ingest
from dreamer import media_ingest
from dreamer.server import Server
from dreamer.store import encoded


def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True);a=p.parse_args()
    fixture=test_media_ingest.IngestTests();fixture.setUp();server=None
    def native(c,args):
        if args[0]=='inspect':
            with sqlite3.connect(fixture.journal) as db:db.execute("UPDATE items SET state='indexed'")
        return fixture.native(c,args)
    try:
        (fixture.data/'api-token').write_text(secrets.token_urlsafe(32));(fixture.data/'api-token').chmod(0o600)
        fixture.app.refresh(['photos-catalog'],'synthetic-ingest-source')
        with patch.object(media_ingest,'invoke',side_effect=native):
            server=Server(('127.0.0.1',0),fixture.data)
            info={'url':server.origin,'data':str(fixture.data),'root':str(fixture.root),'catalog':str(fixture.path),'synthetic':True,'native_dispatch':False}
            a.manifest.write_text(encoded(info));a.manifest.chmod(0o600);print(encoded(info),flush=True)
            def stop(*_):raise KeyboardInterrupt()
            signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGALRM,stop);signal.alarm(1800)
            try:server.serve_forever(poll_interval=.25)
            except KeyboardInterrupt:pass
            finally:server.server_close();signal.alarm(0)
        size=sum(p.stat().st_size for p in fixture.root.rglob('*') if p.is_file());assert size<16*1024**2
    finally:fixture.doCleanups()


if __name__=='__main__':main()
