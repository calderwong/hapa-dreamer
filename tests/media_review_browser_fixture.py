"""One finite in-process HTTP fixture; no children, native media or model dispatch.

Reuses the catalog fixture from test_media. Max 16 MiB aggregate temporary data,
30-minute alarm, explicit owned-session stop and cleanup. --check compares the
actual server/domain/CLI readback; --append inserts one backdated synthetic row.
"""
import argparse
import contextlib
import io
import json
from pathlib import Path
import secrets
import signal
import sqlite3
import sys
from unittest.mock import patch
from urllib.request import Request, urlopen

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import test_media
from dreamer import media_review
from dreamer.service import Dreamer
from dreamer.server import Server
from dreamer.store import encoded


def main():
    p=argparse.ArgumentParser();p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--check',action='store_true');p.add_argument('--append',action='store_true');a=p.parse_args()
    if a.check or a.append:
        info=json.loads(a.manifest.read_text());app=Dreamer(info['data'])
        if a.append:
            with sqlite3.connect(info['catalog']) as db:
                db.execute("INSERT INTO observations SELECT 'o4',analysis,asset,revision,kind,stream,start_us,end_us,bbox,payload,artifact,producer,uncertainty,'1990-01-01' FROM observations WHERE id='o1'")
            print(encoded({'synthetic':True,'appended':'o4','capture_chronology':'backdated; next insertion window'}));return
        result=media_review.latest(app)
        token=(app.store.root/'api-token').read_text().strip()
        with urlopen(Request(info['url']+'/v1/dreamer/media/review/latest',headers={'Authorization':'Bearer '+token}),timeout=5) as response:
            assert json.load(response)==result
        from dreamer.__main__ import main as cli
        output=io.StringIO()
        with patch.object(sys,'argv',['dreamer','--data',info['data'],'media-review-latest']),contextlib.redirect_stdout(output):
            assert cli()==0
        assert json.loads(output.getvalue())==result
        with app.store.connect() as db:
            runs=[dict(x) for x in db.execute("SELECT id,status,manifest FROM runs WHERE json_extract(manifest,'$.kind')='media_review'")]
            decisions=[dict(x) for x in db.execute("SELECT run_id,id,status,result FROM units WHERE stage='media_review'")]
            cycles=[dict(x) for x in db.execute("SELECT id,status,manifest FROM runs WHERE json_extract(manifest,'$.kind')='dream_cycle'")]
            contexts=[json.loads(x[0]) for x in db.execute("SELECT body FROM records WHERE kind='context'")]
        assert len(runs)==2 and runs[0]['status']=='reviewed' and runs[1]['status']=='reviewing'
        assert result['run']['checkpoint']==3 and result['run']['window_end']==4 and result['run']['pending']==1
        assert [x['status'] for x in decisions]==['selected','no_candidate','no_candidate','pending']
        citation=json.loads(decisions[0]['result'])['evidence_id']
        assert len(cycles)==1 and cycles[0]['status']=='completed_for_scope'
        assert json.loads(cycles[0]['manifest'])['source_refs']==[citation]
        assert len(contexts)==1 and contexts[0]['cycle_id']==cycles[0]['id']
        assert {s['step'] for s in contexts[0]['stages'] if s['state']=='accepted'}=={0,9,10,11}
        total=sum(f.stat().st_size for f in Path(info['root']).rglob('*') if f.is_file());assert total<16*1024*1024
        print(encoded({'ok':True,'synthetic':True,'api_cli_domain_equal':True,'latest':result,'runs':runs,'decisions':decisions,'cycle_id':cycles[0]['id'],'cycle_state':cycles[0]['status'],'exact_citation_in_completed_cycle':citation,'context_saved':True,'history':app.store.verify_history(),'temporary_bytes':total}));return
    fixture=test_media.MediaTests();fixture.setUp()
    try:
        (fixture.data/'api-token').write_text(secrets.token_urlsafe(32));(fixture.data/'api-token').chmod(0o600)
        fixture.app.refresh(['photos-catalog'],'fixture-media-refresh')
        server=Server(('127.0.0.1',0),fixture.data)
        info={'url':server.origin,'data':str(fixture.data),'root':str(fixture.root),'catalog':str(fixture.path),'synthetic':True}
        a.manifest.write_text(encoded(info));a.manifest.chmod(0o600);print(encoded(info),flush=True)
        def stop(*_):raise KeyboardInterrupt()
        signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGALRM,stop);signal.alarm(1800)
        try:server.serve_forever(poll_interval=.25)
        except KeyboardInterrupt:pass
        finally:server.server_close();signal.alarm(0)
    finally:fixture.doCleanups()


if __name__=='__main__':main()
