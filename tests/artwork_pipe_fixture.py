import os
import sys
import time
sys.stdin.buffer.read(16385)
assert os.environ.get('HAPA_DREAMER_ROLE')=='artwork-reader'
mode=sys.argv[1]
if mode=='success':sys.stdout.buffer.write(b'png-fixture')
elif mode=='fail':sys.stderr.write('private error fixture');sys.exit(1)
elif mode=='overflow':sys.stdout.buffer.write(b'x'*20000)
elif mode=='timeout':time.sleep(20)
