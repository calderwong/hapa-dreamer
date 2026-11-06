"""One foreground synthetic UI fixture; zero children and 16 MiB local cap.
Ten-minute alarm; Ctrl-C/SIGTERM closes socket and removes this fixture only.
"""
import json,secrets,signal,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_research_sources import ExternalResearchTests
from dreamer.server import Server
from dreamer.store import encoded

def main():
 f=ExternalResearchTests();f.setUp()
 try:
  c=f.start();p=f.citation(c)
  (f.data/'api-token').write_text(secrets.token_urlsafe(32));(f.data/'api-token').chmod(0o600)
  server=Server(('127.0.0.1',0),f.data)
  info={'url':server.origin,'root':str(f.root),'data':str(f.data),'claim':c,'citation':p,'synthetic':True}
  Path(sys.argv[1]).write_text(encoded(info));print(encoded({k:info[k] for k in ['url','root','data','synthetic']}),flush=True)
  def stop(*_):raise KeyboardInterrupt()
  signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGALRM,stop);signal.alarm(600)
  try:server.serve_forever(poll_interval=.25)
  except KeyboardInterrupt:pass
  finally:
   server.server_close();signal.alarm(0);total=sum(p.stat().st_size for p in f.root.rglob('*') if p.is_file());assert total<16*1024*1024
   print(encoded({'stopped':True,'temporary_bytes':total}),flush=True)
 finally:f.tearDown()
if __name__=='__main__':main()
