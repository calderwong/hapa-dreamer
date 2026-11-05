"""Finite fake owner: zero descendants, test-owned lifetime and temp paths."""
import json
import sys
import time
mode=sys.argv[1]
if mode=='stall':time.sleep(4)
elif mode=='overflow':sys.stdout.write('x'*70000);sys.stdout.flush()
elif mode=='paused':
    print(json.dumps({'ok':False,'error_type':'ValueError','error':'source_capture_operator_paused'}),file=sys.stderr)
    sys.exit(1)
elif mode=='private-error':
    print(json.dumps({'ok':False,'error':'private /path and raw text'}),file=sys.stderr)
    sys.exit(1)
else:print(json.dumps({'ok':True,'mode':'dry_run','source_id':'source:codex-local-default','files':3,'captured_bytes':240,'previous_cursor_bytes':90,'inventory_digest':'a'*64}))
