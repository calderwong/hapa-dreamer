"""Isolated HTTP -> owned synthetic worker proof. No owner/provider access."""
import json,os,signal
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_card_execution import CardExecutionTests
from dreamer.server import Server
assert os.environ.get('HAPA_DREAMER_FIXTURE')=='execution-http'
fixture=CardExecutionTests();fixture.setUp();server=None
try:
    token='synthetic-http-artwork-'+'x'*40;(fixture.data/'api-token').write_text(token)
    server=Server(('127.0.0.1',0),fixture.data)
    signal.signal(signal.SIGTERM,lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    signal.signal(signal.SIGALRM,lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()));signal.alarm(20)
    with fixture.spawn(delay=1.5):
        print(json.dumps({'port':server.server_address[1],'payload':fixture.p,'token':token,'run_id':fixture.rid}),flush=True)
        server.serve_forever(poll_interval=.02)
except KeyboardInterrupt:pass
finally:
    if server:server.server_close()
    fixture.doCleanups()
