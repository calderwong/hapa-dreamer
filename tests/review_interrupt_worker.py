"""Fixture child: one committed unit, then intentional lost acknowledgement."""
import os
from pathlib import Path
import sys
if os.environ.get('HAPA_DREAMER_ROLE')!='review-interruption-fixture':raise SystemExit(90)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from dreamer.service import Dreamer
app=Dreamer(sys.argv[1])
result=app.advance_review({'run_id':sys.argv[2]},sys.argv[3])
if not result['ok']:raise SystemExit(91)
os._exit(73)  # Deliberate post-commit process loss; no parent orchestration.
