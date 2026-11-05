"""Finite UI fixture for interrupted request controls; no native work/children.

One in-process loopback server,16MiB temporary ceiling,30-minute alarm and
explicit owned-session cleanup. Synthetic owner receipts are clearly labeled.
"""
import argparse,copy,json,secrets,signal,sys,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import test_media_ingest
from dreamer import media_ingest
from dreamer.server import Server
from dreamer.store import encoded

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--manifest',type=Path,required=True);args=parser.parse_args()
    f=test_media_ingest.IngestTests();f.setUp();server=None;actions=[]
    try:
        (f.data/'api-token').write_text(secrets.token_urlsafe(32));(f.data/'api-token').chmod(0o600)
        run_id=media_ingest.prepare(f.app,{'purpose':'Synthetic proof · continue an interrupted Photos request','mode':'revisions','lane':'stills','uuids':['u1']},'continuation-ui-prepare')['run_id']
        m=f.app.run(run_id)['manifest']
        receipt={'ok':True,'request_id':m['native_request'],'manifest':{'deadline':time.time()+3600},'execution':{'state':'executing','attempts':[{'number':1,'state':'started'}]},'cycle':None,'counts':{},'execution_holds':[],'launch':{'running':False,'registered':True,'state':'not running','runs':1},'last_launch_exit':{'state':'held','at':1,'error':'Synthetic earlier coordinator interruption; saved work retained.'}}
        def native(config,argv):
            action=argv[0];actions.append(action)
            if action=='reconcile':
                receipt['execution'].update(state='yielded',reconciled_at=time.time());receipt['execution']['attempts'][0].update(state='interrupted',reconciliation={'retained_calls':[{'call':'synthetic accepted observation'}]})
            elif action=='dispatch':
                assert receipt['execution']['state']=='yielded'
                receipt['launch'].update(running=True,state='running',runs=2);receipt['execution'].update(state='executing');receipt['execution']['attempts'].append({'number':2,'state':'started'})
            elif action=='inspect' and receipt['launch']['running']:
                receipt['execution'].update(state='complete');receipt['execution']['attempts'][-1]['state']='returned';receipt['launch'].update(running=False,state='not running');receipt['cycle']={'id':'synthetic-cycle','state':'complete'}
            elif action=='release':receipt['launch'].update(registered=False)
            return copy.deepcopy(receipt)
        with patch.object(media_ingest,'invoke',side_effect=native),patch.object(media_ingest,'resources',return_value=[]):
            media_ingest.advance(f.app,{'run_id':run_id,'action':'inspect'},'continuation-ui-initial')
            server=Server(('127.0.0.1',0),f.data)
            info={'url':server.origin,'root':str(f.root),'data':str(f.data),'run_id':run_id,'synthetic':True,'native_dispatch':False}
            args.manifest.write_text(encoded(info));print(encoded(info),flush=True)
            def stop(*_):raise KeyboardInterrupt()
            signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGALRM,stop);signal.alarm(1800)
            try:server.serve_forever(poll_interval=.25)
            except KeyboardInterrupt:pass
            finally:server.server_close();signal.alarm(0)
            saved=f.app.run(run_id)
            result={'ok':saved['status']=='complete' and actions.count('dispatch')==1 and not receipt['launch']['registered'],'synthetic':True,'actions':actions,'execution':receipt['execution'],'earlier_hold_retained':bool(saved['media_ingest']['receipt']['last_launch_exit']['error']),'completed_state':saved['status']}
        size=sum(p.stat().st_size for p in f.root.rglob('*') if p.is_file());assert size<16*1024**2;result['temporary_bytes']=size
    finally:f.doCleanups()
    result['temporary_root_removed']=not f.root.exists();args.manifest.with_suffix('.result.json').write_text(encoded(result));print(encoded(result))

if __name__=='__main__':main()
