"""Bounded synthetic review/cycle UI fixture. One foreground server, zero children.
16 MiB total temp cap; 30-minute alarm; SIGTERM/Ctrl-C closes server and removes
its fixture. Existing catalog fixture and domain services only. No native work.
"""
import json, secrets, signal, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_media_review import MediaReviewTests
from dreamer import cycle
from dreamer.server import Server
from dreamer.store import encoded


def main():
    fixture=MediaReviewTests();fixture.setUp()
    try:
        rid=fixture.prepare();ev=fixture.decide(rid,'o1')['evidence_id']
        fixture.decide(rid,'o2','no_candidate');fixture.decide(rid,'o3','no_candidate')
        p=fixture.cultivation_payload(rid,ev,False)
        legacy=cycle.prepare(fixture.app,p,'legacy-complete-cycle')['run_id']
        bundle={'actor':'Synthetic fixture author','narrative':{'kind':'narrative_entry','title':'The returning thread',
            'source_refs':[ev],'body':{'text':'A silver thread connects the traveler to the first observation. This is synthetic Lore, not a statement about a real scene.','layer':'lore'}},
            'cards':[{'design':{'concept_id':'fixture.returning-thread','name':'The Returning Thread','description':'Keep the route from selected evidence to completed work.',
                'flavor_text':'The path home is part of the journey.','abilities':[],'parameters':[],'no_parameters_reason':'Narrative concept only.',
                'image_prompt':'A silver thread connects a luminous observation window to a turquoise lantern and an open book; a memorable vertical card illustration.'}}],
            'set_title':'Synthetic continuity companions'}
        for step,extra in [(9,{'bundle':bundle}),(10,{}),(6,{})]:cycle.advance(fixture.app,{'run_id':legacy,'step':step,**extra},'legacy-stage-'+str(step))
        (fixture.data/'api-token').write_text(secrets.token_urlsafe(32));(fixture.data/'api-token').chmod(0o600)
        server=Server(('127.0.0.1',0),fixture.data)
        info={'url':server.origin,'data':str(fixture.data),'root':str(fixture.root),'review':rid,'legacy_cycle':legacy,'synthetic':True}
        Path(sys.argv[1]).write_text(encoded(info));print(encoded(info),flush=True)
        def stop(*_):raise KeyboardInterrupt()
        signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGALRM,stop);signal.alarm(1800)
        try:server.serve_forever(poll_interval=.25)
        except KeyboardInterrupt:pass
        finally:
            server.server_close();signal.alarm(0)
            total=sum(p.stat().st_size for p in fixture.root.rglob('*') if p.is_file())
            assert total<16*1024*1024
            print(encoded({'stopped':True,'temporary_bytes':total}),flush=True)
    finally:fixture.doCleanups()

if __name__=='__main__':main()
