"""One finite foreground HTTP fixture, zero children/native/model dispatch.
Reuses synthetic domain fixtures; 16MiB aggregate cap,30-minute alarm and exact
SIGTERM/Ctrl-C cleanup. Seeded proposals retain ordinary unreviewed state.
"""
import json,secrets,signal,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_narrative_cycle import NarrativeCycleTests
from dreamer.server import Server
from dreamer.store import encoded

def main():
 f=NarrativeCycleTests();f.setUp()
 try:
  old=f.proposal('synopsis','Earlier accepted synopsis');f.accept(old)
  rid,lore,_=f.setup_cycle();updates=f.updates(lore)
  (f.data/'api-token').write_text(secrets.token_urlsafe(32));(f.data/'api-token').chmod(0o600)
  server=Server(('127.0.0.1',0),f.data)
  info={'url':server.origin,'root':str(f.root),'data':str(f.data),'cycle':rid,'lore':lore,'old_synopsis':old,'proposals':updates,'synthetic':True}
  Path(sys.argv[1]).write_text(encoded(info));print(encoded({k:info[k] for k in ['url','root','data','cycle','synthetic']}),flush=True)
  def stop(*_):raise KeyboardInterrupt()
  signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGALRM,stop);signal.alarm(1800)
  try:server.serve_forever(poll_interval=.25)
  except KeyboardInterrupt:pass
  finally:
   server.server_close();signal.alarm(0);total=sum(p.stat().st_size for p in f.root.rglob('*') if p.is_file());assert total<16*1024*1024
   print(encoded({'stopped':True,'temporary_bytes':total}),flush=True)
 finally:f.doCleanups()
if __name__=='__main__':main()
