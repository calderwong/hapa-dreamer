"""One sleeping pipe worker; synthetic permits only, no network/descendants."""
import json,os,sys,time
assert os.environ.get('HAPA_DREAMER_ROLE')=='card-owner-execution'
request=json.loads(sys.argv[1])
if request.get('stall'):
    time.sleep(30)
else:
    print(json.dumps({'type':'permit','nonce':'a'*32,'request_hash':'b'*64}),flush=True)
    response=json.loads(sys.stdin.readline());assert response['ok']
    time.sleep(request.get('delay',.2))
    print(json.dumps({'type':'result','id':request['id'],'packetHash':request['packetHash'],'workerActive':False,'state':'complete','imageCount':1,'savedCards':1,'attempts':1}),flush=True)
