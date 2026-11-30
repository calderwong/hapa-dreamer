import argparse
import json
import os
from pathlib import Path
import secrets
import sys
from .service import Dreamer
from .store import Store,Refusal


def main():
    parser=argparse.ArgumentParser(description='Hapa Dreamer private UI/API/CLI spine')
    parser.add_argument('--data',default=str(Path(__file__).resolve().parents[1]/'data'))
    sub=parser.add_subparsers(dest='command',required=True)
    sub.add_parser('init');sub.add_parser('status');sub.add_parser('capabilities');sub.add_parser('verify-history');sub.add_parser('coverage');sub.add_parser('watch-schedules')
    p=sub.add_parser('agent-work');p.add_argument('run_id');p.add_argument('step',type=int)
    p=sub.add_parser('execution-flow');p.add_argument('--run',default='');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=30)
    p=sub.add_parser('protocols');p.add_argument('--review',action='store_true')
    p=sub.add_parser('protocol-families')
    for key in ['q','role','category','reviewed','flag','source','id','watermark','media']:p.add_argument('--'+key,default='')
    p.add_argument('--order',default='priority');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=24)
    p=sub.add_parser('protocol-history');p.add_argument('id');p.add_argument('--mentions',action='store_true');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=12)
    p=sub.add_parser('protocol-media');p.add_argument('id');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=12);p.add_argument('--refresh',action='store_true')
    p=sub.add_parser('protocol-article');p.add_argument('id');p.add_argument('--offset',type=int,default=0)
    p=sub.add_parser('protocol-source');p.add_argument('id');p.add_argument('--ordinal',type=int,default=0);p.add_argument('--resolved',action='store_true');p.add_argument('--offset',type=int,default=0);p.add_argument('--digest',default='');p.add_argument('--watermark',default='')
    p=sub.add_parser('card-library')
    for k in ['q','source','type','media','value']:p.add_argument('--'+k,default='')
    p.add_argument('--view',choices=['cards','records','multi'],default='cards');p.add_argument('--order',default='content');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=24)
    p=sub.add_parser('card-library-detail');p.add_argument('id')
    p=sub.add_parser('metrics');p.add_argument('--group')
    p=sub.add_parser('node-status');p.add_argument('--path',default='')
    p=sub.add_parser('node-status-refresh');p.add_argument('--path',required=True)
    p=sub.add_parser('repository-assessments')
    for key in ['query','origin','protocol','documentation','path']:p.add_argument('--'+key,default='')
    p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=50)
    p=sub.add_parser('metrics-control');p.add_argument('action',choices=['enable','pause','refresh']);p.add_argument('--group')
    p=sub.add_parser('metrics-collect');p.add_argument('group')
    p=sub.add_parser('queue')
    for field in ['q','state','model','run','set_id','concept','card_type','source','lore','review','queued_from','queued_to','admission','blocker']:p.add_argument('--'+field.replace('_','-'),default='')
    qc=sub.add_parser('queue-control');qc.add_argument('file');qc.add_argument('--request-key',required=True);qc.add_argument('--dry-run',action='store_true')
    p.add_argument('--sort',default='updated');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=40);p.add_argument('--watermark')
    p=sub.add_parser('narrative');p.add_argument('--kind',default='');p.add_argument('--layer',default='');p.add_argument('--after',type=int,default=0);p.add_argument('--watermark')
    sub.add_parser('current-synopsis')
    p=sub.add_parser('narrative-detail');p.add_argument('id');p.add_argument('--revision',type=int)
    p=sub.add_parser('narrative-coverage');p.add_argument('id');p.add_argument('--revision',type=int,required=True);p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=40)
    p=sub.add_parser('narrative-changes');p.add_argument('--after',type=int,default=0)
    for name in ['narrative-review','narrative-export','narrative-fidelity']:
        p=sub.add_parser(name);p.add_argument('file');p.add_argument('--request-key',required=name!='narrative-export');p.add_argument('--dry-run',action='store_true')
    p=sub.add_parser('discover');p.add_argument('file');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=30);p.add_argument('--watermark')
    p=sub.add_parser('discover-native');p.add_argument('--source',required=True);p.add_argument('--query',default='');p.add_argument('--after',default='');p.add_argument('--watermark');p.add_argument('--limit',type=int,default=12);p.add_argument('--media-kind',default='');p.add_argument('--mode',choices=['exact','concepts'],default='exact');p.add_argument('--level',default='topics')
    for field in ['family','actor','model','tag','date_kind','from','to','sort']:p.add_argument('--'+field.replace('_','-'))
    p=sub.add_parser('save-discovery');p.add_argument('file');p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    p=sub.add_parser('saved-discovery');p.add_argument('--before',type=int)
    p=sub.add_parser('discovery-detail');p.add_argument('id')
    p=sub.add_parser('related-discussions');p.add_argument('--anchor',required=True);p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=20);p.add_argument('--watermark')
    p=sub.add_parser('compare-card-runs');p.add_argument('left');p.add_argument('right');p.add_argument('--after',type=int,default=0)
    p=sub.add_parser('native-card-gallery');p.add_argument('run_id');p.add_argument('--query',default='');p.add_argument('--artwork',default='');p.add_argument('--custody',default='');p.add_argument('--state',default='');p.add_argument('--order',default='forward');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=6);p.add_argument('--watermark')
    p=sub.add_parser('native-card-artwork');p.add_argument('run_id');p.add_argument('ordinal',type=int);p.add_argument('--revision',required=True)
    p=sub.add_parser('native-card-runs');p.add_argument('--after',default='')
    p=sub.add_parser('native-card-designs');p.add_argument('run_id');p.add_argument('--after',type=int,default=0)
    p=sub.add_parser('native-card-design');p.add_argument('run_id');p.add_argument('ordinal',type=int)
    p=sub.add_parser('serve');p.add_argument('--port',type=int,default=8824)
    p=sub.add_parser('refresh');p.add_argument('--sources',required=True);p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    p=sub.add_parser('evidence');p.add_argument('--query',default='');p.add_argument('--kind',default='');p.add_argument('--source',default='')
    p=sub.add_parser('records');p.add_argument('--kind',default='');p.add_argument('--query',default='')
    p=sub.add_parser('save-record');p.add_argument('file');p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    p=sub.add_parser('prepare-card-run');p.add_argument('file');p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    for command in ['pin-media-edition','agent-work-media-inputs','agent-work-inputs','agent-work-claim','agent-work-checkpoint','agent-work-submit','agent-work-release','watch-prepare','watch-check','watch-control','media-review-prepare','media-review-decide','secondbrain-pin','media-delivery-prepare','media-delivery-advance','capture-execute','capture-sources','capture-sources-reconcile','capture-publish','capture-publication-reconcile','capture-stop','capture-reconcile','card-owner-execute','card-owner-execution-reconcile','card-owner-control','card-owner-custody','review-card-comparison','native-card-pin','native-card-review','card-owner-prepare','card-owner-advance','cycle-prepare','cycle-advance','cycle-control','cycle-media-repair','cycle-media-backlog','cycle-start','cycle-continue','board-prepare','board-advance','lineage-review','knowledge-withdrawal-prepare','knowledge-withdrawal-advance','knowledge-prepare','knowledge-advance','research-cite','research-prepare','research-claim','research-checkpoint','research-submit','research-control','research-finish','prepare-review','advance-review','control-review','pin-media','pin-message','pin-volume','pin-semantic']:
        p=sub.add_parser(command);p.add_argument('file');p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    p=sub.add_parser('context');p.add_argument('--purpose',default='Catch up');p.add_argument('--max-bytes',type=int,default=24000);p.add_argument('--selection-id');p.add_argument('--next-action')
    p=sub.add_parser('runs');p.add_argument('--after',type=int,default=0);p.add_argument('--kind',choices=['watch'],default='')
    p=sub.add_parser('run');p.add_argument('id');p.add_argument('--history-limit',type=int)
    p=sub.add_parser('run-history');p.add_argument('id');p.add_argument('--before',type=int);p.add_argument('--limit',type=int,default=30)
    p=sub.add_parser('record');p.add_argument('id');p.add_argument('--revision',type=int)
    p=sub.add_parser('expand-evidence');p.add_argument('id');p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=12000)
    p=sub.add_parser('read-message');p.add_argument('id');p.add_argument('--source',default='turns-ledger');p.add_argument('--offset',type=int,default=0);p.add_argument('--conversation',default='');p.add_argument('--edition',default='')
    p=sub.add_parser('message-structure');p.add_argument('id');p.add_argument('--source',default='turns-ledger');p.add_argument('--conversation',default='');p.add_argument('--edition',default='');p.add_argument('--after',default='');p.add_argument('--watermark',type=int);p.add_argument('--limit',type=int,default=20)
    p=sub.add_parser('execution-event');p.add_argument('id');p.add_argument('occurrence');p.add_argument('--source',default='turns-ledger');p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=12000)
    sub.add_parser('media-review-latest')
    p=sub.add_parser('media-review-cycles');p.add_argument('run_id');p.add_argument('--after',type=int,default=0);p.add_argument('--watermark',type=int);p.add_argument('--limit',type=int,default=16)
    sub.add_parser('media-ingest-latest')
    p=sub.add_parser('media-delta-page');p.add_argument('run_id');p.add_argument('--index',type=int,default=0)
    for command in ['media-ingest-prepare','media-ingest-advance']:
        p=sub.add_parser(command);p.add_argument('file');p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    p=sub.add_parser('media-review-inspect');p.add_argument('run_id');p.add_argument('id')
    sub.add_parser('media-coverage')
    p=sub.add_parser('whole-coverage');p.add_argument('--after',type=int,default=0);p.add_argument('--run',default='')
    p=sub.add_parser('media-delivery-items');p.add_argument('--lane',default='stills');p.add_argument('--state',default='');p.add_argument('--after',default='');p.add_argument('--limit',type=int,default=30)
    p=sub.add_parser('secondbrain-threads');p.add_argument('--platform',default='');p.add_argument('--query',default='');p.add_argument('--after',default='')
    p=sub.add_parser('secondbrain-conversation');p.add_argument('id');p.add_argument('--after',type=int,default=-1)
    p=sub.add_parser('secondbrain-message');p.add_argument('id');p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=10000)
    p=sub.add_parser('media-search');p.add_argument('--query',default='');p.add_argument('--kind',default='');p.add_argument('--after',type=int,default=0);p.add_argument('--since',type=int,default=0);p.add_argument('--watermark',type=int)
    p=sub.add_parser('media-observation');p.add_argument('id')
    p=sub.add_parser('media-edition');p.add_argument('id');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=48);p.add_argument('--watermark',type=int)
    p=sub.add_parser('cycle-media-reading');p.add_argument('run_id');p.add_argument('--start',type=int,default=0)
    p=sub.add_parser('cycle-cultivation-coverage');p.add_argument('run_id');p.add_argument('--step',type=int,default=9);p.add_argument('--offset',type=int,default=0);p.add_argument('--limit',type=int,default=40)
    p=sub.add_parser('history-editions');p.add_argument('--source',default='turns-ledger');p.add_argument('--after',type=int,default=0)
    p=sub.add_parser('history-units');p.add_argument('--owner',default='turns-ledger');p.add_argument('--edition',default='latest');p.add_argument('--kind',default='');p.add_argument('--source',default='');p.add_argument('--query',default='');p.add_argument('--after',type=int,default=0)
    p=sub.add_parser('history-unit');p.add_argument('edition');p.add_argument('ordinal',type=int);p.add_argument('--source',default='turns-ledger');p.add_argument('--after',type=int,default=0)
    p=sub.add_parser('ledger-search');p.add_argument('--query',default='');p.add_argument('--source',default='turns-ledger');p.add_argument('--after',type=int,default=0)
    p=sub.add_parser('library');p.add_argument('--query',default='');p.add_argument('--after',type=int,default=0);p.add_argument('--watermark',type=int);p.add_argument('--source',default='turns-library')
    p=sub.add_parser('library-volume');p.add_argument('ref');p.add_argument('--source',default='turns-library')
    p=sub.add_parser('library-chapter');p.add_argument('batch');p.add_argument('ref');p.add_argument('--source',default='turns-library')
    p=sub.add_parser('semantic-editions');p.add_argument('--source',default='turns-ledger');p.add_argument('--before',type=int)
    p=sub.add_parser('semantic-nodes');p.add_argument('--source',default='turns-ledger');p.add_argument('--edition',default='latest');p.add_argument('--level',default='libraries');p.add_argument('--query',default='');p.add_argument('--after',type=int,default=0)
    p=sub.add_parser('semantic-node');p.add_argument('pointer');p.add_argument('--source',default='turns-ledger');p.add_argument('--after',type=int,default=0);p.add_argument('--parent-after',type=int,default=0)
    p=sub.add_parser('semantic-coverage');p.add_argument('pointer');p.add_argument('--source',default='turns-ledger')
    sub.add_parser('work-boards')
    p=sub.add_parser('ecosystem-work');p.add_argument('--query',default='');p.add_argument('--project',default='');p.add_argument('--state',default='');p.add_argument('--after',type=int,default=0)
    p=sub.add_parser('content-search');p.add_argument('--query',default='');p.add_argument('--group',choices=['turns','articles','documents','messages','notes'],default='turns');p.add_argument('--after',type=int,default=0)
    sub.add_parser('writing-history')
    p=sub.add_parser('content-read');p.add_argument('group',choices=['articles','documents','notes']);p.add_argument('id');p.add_argument('--offset',type=int,default=0)
    p=sub.add_parser('media-open-work');p.add_argument('--lane',default='stills');p.add_argument('--state',default='open');p.add_argument('--after',default='')
    p=sub.add_parser('lineage');p.add_argument('--after',type=int,default=0);p.add_argument('--limit',type=int,default=40);p.add_argument('--watermark');p.add_argument('--all',action='store_true')
    p=sub.add_parser('lineage-detail');p.add_argument('kind');p.add_argument('id');p.add_argument('--revision',type=int)
    p=sub.add_parser('lineage-history');p.add_argument('--before',type=int)
    p=sub.add_parser('lineage-event');p.add_argument('seq',type=int)
    p=sub.add_parser('observe-lineage');p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    sub.add_parser('visibility')
    p=sub.add_parser('capture-status');p.add_argument('--source',default='turns-ledger')
    p=sub.add_parser('capture-preview');p.add_argument('--source',default='turns-ledger');p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    sub.add_parser('capture-preview-latest')
    p=sub.add_parser('capture-events');p.add_argument('run');p.add_argument('--source',default='turns-ledger');p.add_argument('--after',type=int,default=0);p.add_argument('--watermark',type=int)
    p=sub.add_parser('visibility-history');p.add_argument('--before',type=int)
    p=sub.add_parser('visibility-observation');p.add_argument('seq',type=int)
    p=sub.add_parser('observe-visibility');p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    p=sub.add_parser('inspect-library-visibility');p.add_argument('--source',default='turns-library');p.add_argument('--restart',action='store_true');p.add_argument('--request-key',required=True);p.add_argument('--dry-run',action='store_true')
    p=sub.add_parser('work');p.add_argument('--source',required=True);p.add_argument('--query',default='');p.add_argument('--after',type=int,default=0);p.add_argument('--watermark');p.add_argument('--issue',default='')
    p=sub.add_parser('check-proposal');p.add_argument('id');p.add_argument('--revision',type=int)
    sub.add_parser('truth-sources')
    p=sub.add_parser('truth-overview');p.add_argument('--source',default='')
    p=sub.add_parser('truth');p.add_argument('--query',default='');p.add_argument('--after',type=int,default=0);p.add_argument('--watermark')
    p=sub.add_parser('truth-entity');p.add_argument('evidence')
    args=parser.parse_args()
    try:
        app=Dreamer(args.data);cmd=args.command
        if cmd=='init':
            result=app.store.initialize();token=app.store.root/'api-token'
            if not token.exists():
                fd=os.open(str(token),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
                with os.fdopen(fd,'w') as f:f.write(secrets.token_urlsafe(48)+'\n')
        elif cmd=='execution-flow':
            from .execution_flow import view
            result=view(app,args.run,args.after,args.limit)
        elif cmd=='node-status':
            from .node_status import read
            result=read(app,args.path or None)
        elif cmd=='node-status-refresh':
            from .node_status import request
            result=request(app,args.path)
        elif cmd=='repository-assessments':
            from .repository_assessment import read
            result=read(app,args.query,args.origin,args.protocol,args.documentation,args.after,args.limit,args.path or None)
        elif cmd=='protocols':
            from .protocol_inventory import overview, review
            result=review() if args.review else overview()
        elif cmd=='protocol-families':
            from .protocol_inventory import catalog
            result=catalog(**{k:getattr(args,k) for k in ['q','role','category','reviewed','flag','source','id','watermark','order','after','limit','media']})
        elif cmd=='protocol-history':
            from .protocol_history import history, mentions
            result=mentions(app.sources,args.id,args.after,args.limit) if args.mentions else history(app.sources,args.id)
        elif cmd=='protocol-media':
            from .protocol_media import gallery
            result=gallery(args.id,args.after,args.limit,args.refresh)
        elif cmd=='protocol-article':
            from .protocol_guide import article
            result=article(app,args.id,args.offset)
        elif cmd=='protocol-source':
            from .protocol_sources import source
            result=source(args.id,args.ordinal,args.resolved,args.offset,args.digest,args.watermark)
        elif cmd in ('card-library','card-library-detail'):
            from . import card_library
            c=card_library.catalog(app)
            while any(s['state'] in ('pending','reading') for s in c.sources.values()):c.poll()
            result=card_library.detail(app,args.id) if cmd=='card-library-detail' else card_library.query(app,**{k:getattr(args,k) for k in ['q','source','type','media','value','order','after','limit','view']})
        elif cmd.startswith('metrics'):
            from . import metrics
            result=metrics.get(app,args.group) if cmd=='metrics' else metrics.control(app,args.action,args.group) if cmd=='metrics-control' else metrics.collect(app,args.group)
        elif cmd=='serve':
            from .server import serve
            serve(args.data,args.port);return 0
        elif cmd.startswith('narrative') or cmd=='current-synopsis':
            from . import narrative
            if cmd=='narrative':result=narrative.catalog(app,args.kind,args.layer,args.after,watermark=args.watermark)
            elif cmd=='current-synopsis':result=narrative.current(app)
            elif cmd=='narrative-detail':result=narrative.detail(app,args.id,args.revision)
            elif cmd=='narrative-coverage':result=narrative.coverage_page(app,args.id,args.revision,args.after,args.limit)
            elif cmd=='narrative-changes':result=narrative.changes(app,args.after)
            else:
                p=Path(args.file)
                if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds256 KiB.',413)
                payload=json.loads(p.read_text())
                result={'ok':True,'dry_run':True,'effects':'Local narrative review or authorized selected export; no native publication'} if args.dry_run else (narrative.review_fidelity(app,payload,args.request_key) if cmd=='narrative-fidelity' else narrative.review(app,payload,args.request_key) if cmd=='narrative-review' else narrative.export(app,payload))
        elif cmd=='related-discussions':
            from .discussions import suggestions
            result=suggestions(app,args.anchor,args.after,args.limit,args.watermark)
        elif cmd=='discover-native':
            from . import native_discovery
            result=native_discovery.search(app,args.source,args.query,args.after,args.watermark,args.limit,args.media_kind,args.mode,args.level,{k:getattr(args,k) for k in ['family','actor','model','tag','date_kind','from','to','sort'] if getattr(args,k) is not None})
        elif cmd in {'discover','save-discovery','saved-discovery','discovery-detail'}:
            from . import discovery
            if cmd in {'discover','save-discovery'}:
                p=Path(args.file)
                if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
                payload=json.loads(p.read_text())
                result=discovery.search(app,payload,args.after,args.limit,args.watermark) if cmd=='discover' else ({'ok':True,'dry_run':True,'effects':'Save criteria or frozen exact identities only; no dispatch'} if args.dry_run else discovery.save(app,payload,args.request_key))
            elif cmd=='saved-discovery':result=discovery.saved(app,args.before)
            else:result=discovery.detail(app,args.id)
        elif cmd=='status':result=app.overview()
        elif cmd=='capabilities':result=app.capabilities()
        elif cmd=='coverage':result=app.source_coverage()
        elif cmd in {'capture-preview','capture-preview-latest'}:
            from . import capture_plan
            if cmd=='capture-preview-latest':result=capture_plan.latest(app)
            elif args.dry_run:result={'ok':True,'dry_run':True,'effects':'Read native planner and save a dated Dreamer preview; no capture or native write. Dry run performs neither action.'}
            else:result=capture_plan.preview(app,{'source':args.source},args.request_key)
        elif cmd in {'capture-status','capture-events'}:
            from . import capture
            result=capture.status(app.sources,args.source) if cmd=='capture-status' else capture.events(app.sources,args.source,args.run,args.after,args.watermark)
        elif cmd=='ecosystem-work':
            from .ecosystem import portfolio
            result=portfolio(app,args.query,args.project,args.state,args.after)
        elif cmd=='content-search':
            from .secondbrain_chats import content_search
            result=content_search(app.sources,args.query,args.after,group=args.group)
        elif cmd=='content-read':
            from .secondbrain_chats import content_read
            result=content_read(app.sources,args.group,args.id,args.offset)
        elif cmd=='media-open-work':
            from .media_coverage import open_work
            result=open_work(app,args.lane,args.state,args.after)
        elif cmd=='writing-history':
            from .human import history
            result=history(app)
        elif cmd=='work-boards':
            from .work import boards
            result=boards(app)
        elif cmd=='work':
            from .work import diagnose
            result=diagnose(app,args.source,args.query,args.after,watermark=args.watermark,issue=args.issue)
        elif cmd=='check-proposal':
            from .work import check_proposal
            result=check_proposal(app,args.id,args.revision)
        elif cmd=='whole-coverage':
            from .whole_coverage import view,selection
            result=selection(app,args.run,args.after) if args.run else view(app,args.after)
        elif cmd=='truth-overview':
            from .truth_overview import view,guide
            result=guide(args.source) if args.source else view(app)
        elif cmd=='truth-sources':
            from .truth import registry
            result=registry(app)
        elif cmd=='truth':
            from .truth import catalog
            result=catalog(app,args.query,args.after,watermark=args.watermark)
        elif cmd=='truth-entity':
            from .truth import detail
            result=detail(app,args.evidence)
        elif cmd in {'board-prepare','board-advance'}:
            from . import board_delivery
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            result={'ok':True,'dry_run':True,'effects':'Prepare or explicitly advance exact native board delivery'} if args.dry_run else getattr(board_delivery,'prepare' if cmd=='board-prepare' else 'advance')(app,json.loads(p.read_text()),args.request_key)
        elif cmd=='lineage':
            from .lineage import audit
            result=audit(app,args.after,args.limit,args.watermark,not args.all)
        elif cmd=='lineage-detail':
            from .lineage import detail
            result=detail(app,{'kind':args.kind,'id':args.id,'revision':args.revision})
        elif cmd=='lineage-history':
            from .lineage import history
            result=history(app,args.before)
        elif cmd=='lineage-event':
            from .lineage import event_detail
            result=event_detail(app,args.seq)
        elif cmd=='lineage-review':
            from .lineage import review
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            result={'ok':True,'dry_run':True,'effects':'Append an attributed review for the exact observed impact; no source replacement'} if args.dry_run else review(app,json.loads(p.read_text()),args.request_key)
        elif cmd=='observe-lineage':
            from .lineage import observe
            result={'ok':True,'dry_run':True,'effects':'Append bounded change-impact metadata; no native writes'} if args.dry_run else observe(app,args.request_key)
        elif cmd=='visibility':
            from .visibility import snapshot
            result=snapshot(app)
        elif cmd=='visibility-history':
            from .visibility import history
            result=history(app,args.before)
        elif cmd=='visibility-observation':
            from .visibility import history_detail
            result=history_detail(app,args.seq)
        elif cmd=='observe-visibility':
            from .visibility import observe
            result={'ok':True,'dry_run':True,'effects':'Append bounded visibility metadata only; no source content or native changes'} if args.dry_run else observe(app,args.request_key)
        elif cmd=='inspect-library-visibility':
            from .visibility import inspect_library
            result={'ok':True,'dry_run':True,'effects':'Read at most 200 native catalog entries; append control metadata and a durable cursor only'} if args.dry_run else inspect_library(app,{'source_id':args.source,'restart':args.restart},args.request_key)
        elif cmd=='semantic-editions':
            from .semantic import editions
            result=editions(app.sources,args.source,args.before)
        elif cmd=='semantic-nodes':
            from .semantic import nodes
            result=nodes(app.sources,args.source,args.edition,args.level,args.query,args.after)
        elif cmd=='semantic-node':
            from .semantic import resolve
            result=resolve(app.sources,args.source,args.pointer,args.after,parent_after=args.parent_after)
        elif cmd=='semantic-coverage':
            from .semantic import coverage
            result=coverage(app.sources,args.source,args.pointer)
        elif cmd=='library':
            from .library import catalog
            result=catalog(app.sources,args.source,args.query,args.after,args.watermark)
        elif cmd=='library-volume':
            from .library import read
            result=read(app.sources,args.source,args.ref)
        elif cmd=='library-chapter':
            from .library import chapter
            result=chapter(app.sources,args.source,args.batch,args.ref)
        elif cmd=='verify-history':result=app.store.verify_history()
        elif cmd=='queue':result=app.queue(**{k:getattr(args,k) for k in ['q','state','model','run','set_id','sort','after','limit','watermark','concept','card_type','source','lore','review','queued_from','queued_to','admission','blocker']})
        elif cmd=='queue-control':
            from .queue_control import operate
            path=Path(args.file)
            if path.stat().st_size>65536:raise Refusal('queue_selection','Queue decision input exceeds 64 KiB.',413)
            result={'ok':True,'dry_run':True,'validation':'not executed','effects':'Save an exact queue decision; no native dispatch or spend'} if args.dry_run else operate(app,json.loads(path.read_text()),args.request_key)
        elif cmd=='runs':result=app.runs(args.after,kind=args.kind)
        elif cmd=='run':result=app.run(args.id,args.history_limit)
        elif cmd=='run-history':result=app.run_history(args.id,args.before,args.limit)
        elif cmd=='record':result=app.record(args.id,args.revision)
        elif cmd=='expand-evidence':result=app.expand_evidence(args.id,args.offset,args.limit)
        elif cmd=='read-message':
            from .reading import message
            result=message(app.sources,args.source,args.id,args.offset,12000,args.conversation,args.edition)
        elif cmd in {'message-structure','execution-event'}:
            from . import source_structure
            result=source_structure.structure(app.sources,args.source,args.id,args.conversation,args.edition,args.after,args.watermark,args.limit) if cmd=='message-structure' else source_structure.execution_event(app.sources,args.source,args.id,args.occurrence,args.offset,args.limit)
        elif cmd=='media-delta-page':
            from .media_deltas import window_page
            result=window_page(app,args.run_id,args.index)
        elif cmd.startswith('media-ingest-'):
            from . import media_ingest
            if cmd=='media-ingest-latest':result=media_ingest.latest(app)
            else:
                p=Path(args.file)
                if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
                result={'ok':True,'dry_run':True,'validation':'not executed','effects':'Prepare or explicitly control one finite native media request'} if args.dry_run else getattr(media_ingest,cmd.rsplit('-',1)[1])(app,json.loads(p.read_text()),args.request_key)
        elif cmd.startswith('media-review-'):
            from . import media_review
            if cmd=='media-review-latest':result=media_review.latest(app)
            elif cmd=='media-review-cycles':result=media_review.cultivation_cycles(app,args.run_id,args.after,args.watermark,args.limit)
            elif cmd=='media-review-inspect':result=media_review.inspect(app,args.run_id,args.id)
            else:
                p=Path(args.file)
                if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
                result={'ok':True,'dry_run':True,'validation':'not executed','effects':'Save finite review scope or a cited per-item disposition; no native dispatch'} if args.dry_run else getattr(media_review,cmd.rsplit('-',1)[1])(app,json.loads(p.read_text()),args.request_key)
        elif cmd=='media-coverage':
            from .media_coverage import coverage
            result=coverage(app)
        elif cmd=='media-delivery-items':
            from .media_delivery import inventory
            result=inventory(app,args.lane,args.state,args.after,args.limit)
        elif cmd in {'media-delivery-prepare','media-delivery-advance'}:
            from . import media_delivery
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            result={'ok':True,'dry_run':True,'validation':'not executed','effects':'Freeze exact native items or save dated readback; no owner dispatch'} if args.dry_run else getattr(media_delivery,cmd.rsplit('-',1)[1])(app,json.loads(p.read_text()),args.request_key)
        elif cmd.startswith('secondbrain-'):
            from . import secondbrain_chats as chats
            if cmd=='secondbrain-threads':result=chats.threads(app.sources,args.platform,args.query,args.after)
            elif cmd=='secondbrain-conversation':result=chats.conversation(app.sources,args.id,args.after)
            elif cmd=='secondbrain-message':result=chats.message(app.sources,args.id,args.offset,args.limit)
            else:
                p=Path(args.file)
                if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
                result={'ok':True,'dry_run':True,'validation':'not executed','effects':'Save an exact source citation in Dreamer; no native writes'} if args.dry_run else chats.pin(app,json.loads(p.read_text()),args.request_key)
        elif cmd=='media-search':
            from .media import search
            result=search(app.sources,args.query,args.kind,args.after,args.watermark,args.since)
        elif cmd=='media-edition':
            from .media_edition import read
            result=read(app.sources,args.id,args.after,args.limit,args.watermark)
        elif cmd=='cycle-media-reading':
            from .cycle_media_backlog import reading_batch
            result=reading_batch(app,args.run_id,args.start)
        elif cmd=='cycle-cultivation-coverage':
            from .cultivation_coverage import read
            result=read(app,args.run_id,args.step,args.offset,args.limit)
        elif cmd=='pin-media-edition':
            from .media_edition import pin
            p=Path(args.file)
            if p.stat().st_size>16384:raise Refusal('body_limit','Citation request exceeds 16 KiB.',413)
            result={'ok':True,'dry_run':True,'effects':'Save one catalog reading citation; no native writes'} if args.dry_run else pin(app,json.loads(p.read_text()),args.request_key)
        elif cmd=='media-observation':
            from .media import read
            result=read(app.sources,args.id)
        elif cmd=='history-editions':
            from .reading import editions
            result=editions(app.sources,args.source,args.after)
        elif cmd=='history-units':
            from .reading import units
            result=units(app.sources,args.owner,args.edition,args.kind,args.source,args.query,args.after)
        elif cmd=='history-unit':
            from .reading import unit
            result=unit(app.sources,args.source,args.edition,args.ordinal,args.after)
        elif cmd=='evidence':result=app.evidence(args.query,args.kind,args.source)
        elif cmd=='records':result=app.records(args.kind,args.query)
        elif cmd=='context':result=app.context(args.purpose,args.max_bytes,args.selection_id,args.next_action)
        elif cmd=='ledger-search':result=app.sources.ledger_search(args.source,args.query,args.after)
        elif cmd=='refresh':
            selected=args.sources.split(',')
            result={'ok':True,'dry_run':True,'registered':all(s in app.sources.config for s in selected),'sources':selected,'effects':'Read selected native snapshots; write only Dreamer projections'} if args.dry_run else app.refresh(selected,args.request_key)
        elif cmd in {'cycle-media-repair','cycle-media-backlog','cycle-start','cycle-continue','cycle-control','capture-execute','capture-sources','capture-sources-reconcile','capture-publish','capture-publication-reconcile','capture-stop','capture-reconcile','card-owner-execute','card-owner-execution-reconcile'}:
            # The foreground server owns the worker; CLI never detaches a second one.
            import http.client
            p=Path(args.file)
            if p.stat().st_size>16384:raise Refusal('body_limit','Allocation exceeds16KiB.',413)
            payload=json.loads(p.read_text())
            if args.dry_run:result={'ok':True,'dry_run':True,'effects':'Explicit finite native owner action; no dispatch during dry run'}
            else:
                conn=http.client.HTTPConnection('127.0.0.1',8824,timeout=45 if cmd=='cycle-continue' else 10)
                try:
                    route=('/v1/dreamer/capture/'+cmd.removeprefix('capture-')) if cmd.startswith('capture-') else '/v1/dreamer/card-owner/'+('execute' if cmd=='card-owner-execute' else 'execution-reconcile')
                    if cmd.startswith('cycle-'):route='/v1/dreamer/cycles/'+cmd.removeprefix('cycle-')
                    conn.request('POST',route,json.dumps(payload),{'Authorization':'Bearer '+(app.store.root/'api-token').read_text().strip(),'Content-Type':'application/json','Idempotency-Key':args.request_key})
                    response=conn.getresponse();raw=response.read(65537)
                    if len(raw)>65536:raise Refusal('response_limit','Execution response exceeded its limit.')
                    result=json.loads(raw)
                    if response.status!=200:raise Refusal(result.get('error','execution_unavailable'),result.get('message','Execution unavailable.'),response.status)
                finally:conn.close()
        elif cmd=='card-owner-custody':
            from . import card_custody
            p=Path(args.file)
            if p.stat().st_size>16384:raise Refusal('body_limit','Custody request exceeds16KiB.',413)
            result={'ok':True,'dry_run':True,'effects':'Exact origin check/create, publication authorization/revocation, private staging or selected sending; action must be explicit. Dry-run dispatches nothing and does not validate owner gates.'} if args.dry_run else card_custody.operate(app,json.loads(p.read_text()),args.request_key)
        elif cmd=='card-owner-control':
            from . import card_control
            p=Path(args.file)
            if p.stat().st_size>16384:raise Refusal('body_limit','Control request exceeds16KiB.',413)
            result={'ok':True,'dry_run':True,'effects':'Read or request cooperative native pause only; never start/resume/generate'} if args.dry_run else card_control.operate(app,json.loads(p.read_text()),args.request_key)
        elif cmd=='compare-card-runs':
            from . import comparison
            result=comparison.compare(app,args.left,args.right,args.after)
        elif cmd=='review-card-comparison':
            from . import comparison
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            result={'ok':True,'dry_run':True,'effects':'Save attributed comparison review only'} if args.dry_run else comparison.review(app,json.loads(p.read_text()),args.request_key)
        elif cmd=='native-card-gallery':
            from . import gallery
            result=gallery.search(app.sources,args.run_id,query=args.query,artwork=args.artwork,custody=args.custody,state=args.state,order=args.order,after=args.after,limit=args.limit,watermark=args.watermark)
        elif cmd=='native-card-artwork':
            from . import artwork
            raw=artwork.read(app,args.run_id,args.ordinal,args.revision)
            result={'ok':True,'owner':'hapa-avatar-builder','bytes':len(raw),'sha256':__import__('hashlib').sha256(raw).hexdigest(),'mime_type':'image/png','scope':'Verified selected owner bytes; no media file saved'}
        elif cmd in {'native-card-runs','native-card-designs','native-card-design'}:
            from . import native_cards
            result=native_cards.catalog(app.sources,args.after) if cmd=='native-card-runs' else (native_cards.designs(app.sources,args.run_id,args.after) if cmd=='native-card-designs' else native_cards.inspect(app,args.run_id,args.ordinal))
        elif cmd in {'native-card-pin','native-card-review'}:
            from . import native_cards
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            result={'ok':True,'dry_run':True,'validation':'not executed','effects':'Save explicit native candidate or complete reviewed Dreamer design; no native writes'} if args.dry_run else getattr(native_cards,cmd.removeprefix('native-card-'))(app,json.loads(p.read_text()),args.request_key)
        elif cmd.startswith('card-owner-'):
            from . import card_owner
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            result={'ok':True,'dry_run':True,'validation':'not executed','effects':'Prepare or reconcile exact designs through Builder; no provider calls'} if args.dry_run else getattr(card_owner,cmd.removeprefix('card-owner-'))(app,json.loads(p.read_text()),args.request_key)
        elif cmd.startswith('knowledge-withdrawal-'):
            from . import knowledge_withdrawal
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            result={'ok':True,'dry_run':True,'validation':'not executed','effects':'Prepare or check/apply an exact owner withdrawal notice; no history erasure'} if args.dry_run else getattr(knowledge_withdrawal,cmd.removeprefix('knowledge-withdrawal-'))(app,json.loads(p.read_text()),args.request_key)
        elif cmd.startswith('knowledge-'):
            from . import knowledge
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            payload=json.loads(p.read_text())
            result={'ok':True,'dry_run':True,'validation':'not executed','effects':'Prepare private document or invoke the exact configured Second Brain check/apply route; inspect action first'} if args.dry_run else getattr(knowledge,cmd.split('-',1)[1])(app,payload,args.request_key)
        elif cmd.startswith('research-'):
            from . import research
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            payload=json.loads(p.read_text());action=cmd.split('-',1)[1]
            result={'ok':True,'dry_run':True,'effects':'Persist bounded research control/output only; no provider or worker dispatch'} if args.dry_run else (research.submit(app,payload,args.request_key,checkpoint=True) if action=='checkpoint' else getattr(research,action)(app,payload,args.request_key))
        elif cmd=='agent-work':
            from . import agent_work
            result=agent_work.read(app,args.run_id,args.step)
        elif cmd.startswith('agent-work-'):
            from . import agent_work
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            result={'ok':True,'dry_run':True,'effects':'Named cycle work and local domain outputs; no process/model dispatch'} if args.dry_run else getattr(agent_work,cmd.removeprefix('agent-work-').replace('-','_'))(app,json.loads(p.read_text()),args.request_key)
        elif cmd in {'cycle-prepare','cycle-advance','cycle-control'}:
            from . import cycle
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            result={'ok':True,'dry_run':True,'effects':'Local cycle records, units and existing domain actions only; no native dispatch','schema_validation':'not executed'} if args.dry_run else getattr(cycle,cmd.split('-')[1])(app,json.loads(p.read_text()),args.request_key)
        elif cmd=='watch-schedules':
            from .watches import schedules
            result=schedules()
        elif cmd in {'watch-prepare','watch-check','watch-control','save-record','prepare-card-run','prepare-review','advance-review','control-review','pin-media','pin-message','pin-volume','pin-semantic'}:
            p=Path(args.file)
            if p.stat().st_size>256*1024:raise Refusal('body_limit','Request exceeds 256 KiB.',413)
            payload=json.loads(p.read_text())
            action={'watch-prepare':app.prepare_watch,'watch-check':app.check_watch,'watch-control':app.control_watch,'save-record':app.save_record,'prepare-card-run':app.prepare_card_run,'prepare-review':app.prepare_review,'advance-review':app.advance_review,'control-review':app.control_review,'pin-media':app.pin_media,'pin-message':app.pin_message,'pin-volume':app.pin_volume,'pin-semantic':app.pin_semantic}[cmd]
            result={'ok':True,'dry_run':True,'schema_validation':'not executed','effects':'Write scoped Dreamer records only; no native dispatch'} if args.dry_run else action(payload,args.request_key)
        print(json.dumps(result,ensure_ascii=False))
        return 0 if result.get('ok',True) else 1
    except (Refusal,OSError,ValueError) as e:
        print(json.dumps({'ok':False,'error':e.code if isinstance(e,Refusal) else type(e).__name__,'message':str(e)}))
        return 1

if __name__=='__main__':sys.exit(main())
