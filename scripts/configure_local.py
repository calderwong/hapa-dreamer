"""Register exact inspected local sources. No reads/imports or worker dispatch here."""
import json
import os
import sys
from pathlib import Path

root=Path(__file__).resolve().parents[1]
workspace=root.parent
home=Path.home()
board=home/'Documents/Codex/2026-05-27/can-you-generate-me-some-concept/hapa-overwatch-kanban'
ledger=home/'Documents/Codex/2026-05-27/can-you-do-a-servey-of/work/hapa-turn-ledger'
config={
 'repository-observatory':{'kind':'repository_audit','path':str(workspace/'outputs/hapa-repository-audit/data/audit.json'),'owner':'hapa-repository-observatory'},
 'productivity-metrics':{'kind':'metrics','path':str(workspace/'work/hapa-productivity-metrics-dashboard/public/data/dashboard-data.json'),'owner':'hapa-productivity-metrics-dashboard'},
 'honest-discovery':{'kind':'document','path':str(home/'Desktop/hapa/docs/HONEST_DISCOVERY.md'),'title':'Node Space Honest Discovery','owner':'hapa'},
 'photos-stills':{'kind':'media_status','path':str(workspace/'hapa-raw-library-intelligence/data/get-current/status.json'),'title':'Apple Photos still-image delivery','owner':'hapa-raw-library-intelligence'},
 'photos-video':{'kind':'media_status','path':str(workspace/'hapa-raw-library-intelligence/data/video-current/status.json'),'title':'Apple Photos video delivery','owner':'hapa-raw-library-intelligence'},
 'turns-ledger':{'kind':'ledger','path':str(ledger/'runtime/restart-proof/ledger.sqlite'),'owner':'hapa-turns-ledger'},
}
for project in ['hapa-app-hapa-dreamer','hapa-app-hapa-turns-ledger','hapa-app-hapa-graphify','hapa-raw-library-intelligence']:
 config['board:'+project]={'kind':'board','path':str(board/'data'/project/'events.ndjson'),'project_id':project,'owner':'hapa-overwatch-kanban'}
campaign=ledger/'runtime/restart-proof/volumes-campaign-20261004'
config['turns-library']={'kind':'volume_campaign','path':str(campaign/'queue.sqlite'),'withholds_path':str(campaign/'view-withholds.json'),'packet_roots':[str(campaign/'claims'),str(campaign/'revision-2/batches')],'ledger_source':'turns-ledger','owner':'hapa-turns-ledger'}
config['repository-review']={'kind':'document','path':str(root/'docs/REPOSITORY_REVIEW.md'),'title':'Three-owner repository assessment','owner':'hapa-dreamer','scope':'attributed source inspection with exact native hash manifest; not independent owner acceptance'}
graphify=home/'Documents/Codex/2026-06-06/can-you-review-the-ecosystem-and/work/hapa-graphify'
before_research=dict(config)
for key,relative in [('api','hapa_graphify/api.py'),('core','hapa_graphify/core.py'),('api-tests','tests/test_api.py'),('api-doc','docs/API.md'),('performance-doc','docs/PERFORMANCE.md')]:
 config['graphify-research:'+key]={'kind':'document','path':str(graphify/relative),'title':'Graphify primary source · '+relative,'owner':'hapa-graphify','scope':'Exact source text inspection only; no graph compilation, runtime call or report write'}
before_builder=dict(config)
config['builder-cards']={'kind':'builder_cards','path':str(home/'Library/Application Support/hapa-avatar-builder/Hell Week Runs'),'storage_config':str(home/'Library/Application Support/hapa-avatar-builder/hell-week-storage.json'),'owner':'hapa-avatar-builder'}
before_media=dict(config)
media_path=workspace/'hapa-raw-library-intelligence/data/library.sqlite'
if media_path.is_file():
 st=media_path.stat()
 config['photos-catalog']={'kind':'media_catalog','path':str(media_path),'identity':[st.st_dev,st.st_ino],'owner':'hapa-raw-library-intelligence'}
before_delivery=dict(config)
journals={}
for lane,folder in [('stills','get-current'),('video','video-current')]:
 path=workspace/'hapa-raw-library-intelligence/data'/folder/'state.sqlite'
 if path.is_file():
  st=path.stat();journals[lane]={'path':str(path),'identity':[st.st_dev,st.st_ino]}
if len(journals)==2:config['photos-delivery']={'kind':'media_delivery','journals':journals,'owner':'hapa-raw-library-intelligence'}
before_chats=dict(config)
knowledge=root/'data/knowledge-owner.json'
if knowledge.is_file():
 chat_path=Path(json.loads(knowledge.read_text())['database'])
 if chat_path.is_file():
  st=chat_path.stat();config['second-brain-chats']={'kind':'secondbrain_chats','path':str(chat_path),'identity':[st.st_dev,st.st_ino],'owner':'hapa-second-brain'}
p=root/'data/sources.json'
if not p.parent.is_dir():raise SystemExit('Initialize Dreamer first.')
if p.exists():
 existing=json.loads(p.read_text())
 if existing!=config:
  before_review={k:v for k,v in before_research.items() if k!='repository-review'}
  if '--add-secondbrain-chats' in sys.argv and existing==before_chats and 'second-brain-chats' in config:pass
  elif '--add-media-delivery' in sys.argv and existing==before_delivery and 'photos-delivery' in config:config=before_chats
  elif '--add-media-catalog' in sys.argv and existing==before_media and 'photos-catalog' in config:config=before_delivery
  elif '--add-builder-cards' in sys.argv and existing==before_builder:config=before_media
  elif '--add-research-sources' in sys.argv and existing==before_research:config=before_builder
  elif '--add-repository-review' in sys.argv and existing==before_review:config=before_research
  elif '--add-library' in sys.argv and existing=={k:v for k,v in before_review.items() if k!='turns-library'}:config=before_review
  else:raise SystemExit('Existing source configuration differs; review rather than overwrite.')
  # One exact additive migration; prior configuration is recoverable from the preceding source commit.
  candidate=p.with_suffix('.json.pending')
  fd=os.open(candidate,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
  with os.fdopen(fd,'w') as f:json.dump(config,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  os.replace(candidate,p)
else:
 with p.open('x') as f:json.dump(config,f,indent=2);f.write('\n')
 p.chmod(0o600)
print(json.dumps({'ok':True,'registered_sources':len(config),'native_operations':0}))
