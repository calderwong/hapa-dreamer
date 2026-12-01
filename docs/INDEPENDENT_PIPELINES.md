# Backup, local analysis, and dreaming are independent

Calder's operating decision · November 30, 2026 · supersedes any instruction to
wait for a full backup before starting analysis, to keep a Dreamer cycle running
for either process, or to interleave paid review with every acquisition batch.

```mermaid
flowchart LR
  S[Source inventory] --> B[Backup queue]
  B --> P[Protected originals and receipt catalog]
  P --> A[Local analysis queue via Hapa Harness]
  A --> E[Descriptions, tags and searchable observations]
  P -. available snapshot .-> D[Dream on demand]
  E -. available snapshot .-> D
  T[Saved turns, notes and prior dreams] --> D
  D --> O[Connections, Lore, Cards and one final handoff]
```

The arrows describe data availability, not whole-queue completion dependencies.
One protected item can be analyzed while other items are downloading. A dream
can use all available indexed/enriched material while both workers are busy.
New results belong to a later snapshot; they do not restart the current dream.

December 1 current instruction: Calder selected Ornith Vision through Hapa Harness
and then explicitly held dreaming until backups and enrichment are complete and
completion has been confirmed to Calder. `data/dream-hold.json` persists this hold;
manual advance, coordinator continuation and automatic driver execution all obey
it. Malformed hold controls fail closed. Independent backup/enrichment remain
available. A future catch-up trigger (DRM-68) must honor this hold. Existing backup, image
indexing, video parallel lanes and Ornith text services must be reused; see
[the source-based reuse map](PIPELINE_REUSE.md).

## What each owner does

| Process | Input and completion | Cost and failure behavior |
| --- | --- | --- |
| Backup | Compare source identities/revisions with saved backup receipts. Reuse existing originals; drain missing work through the native owner. Report failures separately from remaining work. | No inference, interpretation, or dream prerequisite. A failed item does not cancel unrelated work. |
| Local analysis | Consume protected revisions that lack the selected enrichment. Save descriptions/tags/uncertainty with model, prompt, input digest and source lineage. | Hapa Harness, local endpoints only. No cloud fallback. Reuse accepted results. A process interruption requires reconciling the saved effect, not starting it twice. |
| Dream | Freeze available source editions and their coverage at start. Generate connections, synthesis and collateral from that snapshot. | API spending belongs here when authorized. It never dispatches backup or local analysis. Produce one consolidated review/handoff after substantive work; partial reports only on explicit request. |

“No work pending” is not “everything backed up.” Coverage needs the source census,
backed-up identities, analyzed identities, and distinct dreamed inputs, plus dream
use counts. Unknown inventory remains unknown. Queued counts are not those totals.
Record deferred deep-video analysis explicitly; one-frame identification is not
full-video understanding. Prior successful analysis remains usable.

## Implemented entry points

Raw Library owns `dreamer_ingest/independent.py`, backed by separate SQLite
journals and worker locks in `data/independent-work/{backup,analysis}`. No Dreamer
run ID or cross-lane lock is read. Status/discovery/enqueue do not start workers.

```sh
python3 dreamer_ingest/independent.py status
python3 dreamer_ingest/independent.py enqueue --lane backup --file prepared-backups.jsonl
python3 dreamer_ingest/independent.py discover --lane analysis
python3 dreamer_ingest/independent.py run --lane backup
python3 dreamer_ingest/independent.py run --lane analysis --follow
python3 dreamer_ingest/independent.py pause --lane analysis
```

Run uses one foreground process suitable for the existing supervisor. It drains
pending work; discovery resumes a persisted catalog cursor in 2,000-row pages
between work windows of approximately one minute (an active inference finishes
before the next window). Pages continue through the entire population; they are
not a corpus cap. Later sweeps pick up new or changed protection/enrichment.
Immediate admission from every native importer remains integration work. There
is no window launch, recursive dream, automatic restart, or wall-clock expiration
of queue authorization. SIGINT/SIGTERM or a lane's `STOP` prevents new items.
Pausing one lane never pauses the other. An active native backup retains its own
stop mechanism; stopping its observer does not silently terminate that backup.

Backup JSONL items name an already-prepared native `request_id` and typed owner:
`photo-backup`, `photo-continuation`, `shared-photo`, `photo-recovery`, `video-backup`, or
`video-recovery`. Every manifest must say `backup_only:true`. Stable queue IDs
derive from source/revision/recipe; dispatch uses that ID once. Waiting native
jobs are observed, never restarted by polling. Preparation/census grants and
native storage/stop controls remain native-owned. This adapter does not claim
that a finite native request covers the whole source population.

Analysis configuration is `data/independent-work/config.json`: exact `harness`
root, absolute `node`, selected `profile_id`, and registered `external_roots`.
Discovery streams protected image and video catalog occurrences using resumable pages. Only source revisions with existing backup hash receipts are eligible. The registered external-volume scope includes manual archives as well as the Photos backup subfolder; it is not a general filesystem scan.
Existing rich descriptions are reused; OCR alone does not count as description.
Per-item results are published to Raw Library observations and search; the queue
stores the Harness result reference. Existing turns/notes and deep-video owners
are not silently migrated or resumed by this command.

Hapa Harness exposes `vision-models` and `vision-analyze --file request.json` in
its CLI and `/v1/harness/vision-models`, `/v1/harness/vision-analyze` in its server
source. Private profiles live in `.runtime/private/vision.json`. A profile names
an exact model, loopback endpoint and adapter (`lmstudio`, `openai-chat` or `ollama`). There
is no fixed Qwen preference, remote provider, autonomous tool loop or fallback.
Existing server processes need their normal owner-managed deployment before new
HTTP routes are available; CLI uses the same implementation without a restart.

## Storage and resource budgets

Originals remain on registered external storage; absent drive means an explicit
hold, never an SSD mirror. The December 1 whole-corpus allocation is 2 GiB for
analysis queue DB/WAL/SHM/control, 512 MiB for backup queue metadata, and 2 GiB
for Harness saved text/results/accounting. Aggregate logical allocation is
4.5 GiB plus <=5 MiB preview/request scratch; allow another 4 GiB for filesystem
allocation overhead. Native catalog growth remains separately accounted. See
Raw Library `docs/INDEPENDENT_PIPELINE_BUDGET_20261201.md` for measured workload,
capacity and the remaining limits of combined enforcement. No source copies
are authorized by these allocations. Harness accounts results under its worker
lock instead of rescanning every saved result before each inference.
One analysis at a time uses a <=2 MiB, <=1024px JPEG and <=2.8 MiB request file,
removed after the call. No full-size per-stage/per-retry copies. Raw Library retains searchable text under its existing catalog allocation; these control ceilings do not replace its catalog budget. Native backup
original-byte budgets remain in force. Model weights/RAM are existing model-server
resources; local profile selection must fit those resources.

## Benchmark and selection

Use one identical source revision, identical bounded image, prompt and 512-token
output allowance across eligible installed vision profiles. Serial calls only;
save results and timings once. Record load state: cold-load latency and warm
inference are not directly comparable. Judge factual description, useful search
tags, visible-text handling and unsupported claims in one consolidated review.
Schema validity alone is not quality. Pick a provisional route based on useful
quality and throughput, retain alternatives, and do not infer a population-wide
winner from one image. No bulk run follows automatically.

## Migration status and remaining boundaries

The old photo-analysis continuation is retired; its STOP and historical receipts
remain. The backup continuation no longer requires a running Dreamer parent.
New dreams reject embedded capture/backup dispatch; legacy saved cycles remain
readable. The Execution Flow API/UI explains the independent lanes and reports
their saved states. Old native analysis endpoints and fixed historical requests
retain their original controls; the new queue does not silently reset them.
Whole-source admission still requires current inventories from each source owner.
This implementation/benchmark is not a claim of a new complete backup or dream.

## December 1 running integration

Native rich image descriptions use `scene_description_proposal`; these and
existing `video_frame_analysis` observations are reused at the exact source
revision. Reuse is checked again immediately before inference, including work
already admitted to the queue. OCR alone remains insufficient. Representative
video frames now reuse the native bounded decoder, feed one temporary JPEG
through the same Ornith/Harness path, and publish explicitly frame-only coverage.
Audio, motion and deep video analysis remain deferred. Historical source capture,
legacy media coverage and full queue completion remain separate open work.

The December1 photo additions pass completed157originals and video additions
pass completed6originals. These are dated increments, not full-library totals.
Fourteen older videos with native MPEG-4 type but extensionless names completed
recovery: thirteen native imports and one current-revision backup/import. The
blanket shared-video refusal is also repaired; all664saved failures are admitted
to11native backup-only recovery requests. Successful receipts explicitly label
`shared_album_copy`; this does not establish pre-sharing camera-original quality. Existing
backup/index failure states must be interpreted by facet:763historical photo
index failures already contain backup receipts, so replaying downloads is wrong.


The local source refresh completed eight registered source families and added
6,434 messages on December1. This is configured local-source freshness, not a
fresh export of every remote account. Notes has1,734current text/HTML/metadata
records reconciled to external backup;103separate attachments remain unavailable
at their source export. Those exceptions are not renamed complete.

Discovery commits a whole page in one transaction. Backup observation waits on
the same native owner even when later requests are pending; it does not busy-loop
or relaunch. New protected inputs are found during backlog processing. A persisted cursor now tails newly committed native backup receipts independently
of that historical sweep. New receipts enter priority1; the single model worker
alternates new arrivals with priority0 history, so neither starves the other.
The initial cursor baseline does not claim older receipts are covered: the full
catalog sweep retains that responsibility. No backup/importer waits for this
consumer. Full visible-ID reconciliation, full completion and held catch-up
acceptance remain open.


December1 live integration evidence: a newly recovered shared video entered the
receipt feed, passed through midpoint-frame extraction and local Ornith, and
published analysis7dec7271fdc386729d93e7b8223c4c235f9942c2ea158bc18f1fbb252c1f0a2e
for the exact backed-up revision. Its saved coverage explicitly defers audio,
motion and deep-video analysis. This proves the connected production path, not
full-corpus completion. Saved malformed model outputs remain for consolidated
format review; they do not stop other items and are not automatically retried.
## December 1 remaining video recovery integration

The existing native metadata owner also supports `inventory_only`: a full visible
identity census against legacy, catalog, occurrence-edition and native backup
receipts. It does not advance the metadata comparison round, download media or
run models. The committed report includes exact gaps and an identity-set digest;
its native request binds the report path/hash and clean child exit. Latest photo
result: 411,297 visible, 411,278 protected, 19 newly arrived IDs missing. Those
additions are prioritized in the same backup queue; new receipts flow to Ornith.
This receipt coverage is not a new byte-for-byte hash of every protected original
or an independent server-side iCloud census.

All 661 missing identities in the later reconciliation of the saved December 1
video census now have queued native recovery requests: 27,158 of 27,819 have
accepted protection receipts. This is queue coverage, not completed backup.
The revision path adds an explicit one-video 64 GiB profile for the 49 size-limit
and 11 timeout failures, while retaining the existing aggregate native budget.
Nine comparison failures and two other native failures also have exact-ID
requests. Source-level transfer failures settle their partial-byte accounting
and do not cancel unrelated occurrences. The running shared-video jobs keep
their original source pins and configuration. See Raw Library's dated budget
contract for measured capacity and profile limits.

The independent backup dispatcher now accepts the existing native video revision
and network recovery owners. A queued request can carry its exact known UUIDs
and purpose; the native owner prepares it when the dispatcher reaches it. This
keeps a request from consuming its execution allocation while waiting behind
other backups. Existing prepared requests retain their original deadline,
attempt history, source pins and controls. Observation never prepares or launches
work. Every dispatched manifest must declare backup-only operation.

The December 1 saved video census contains 27,819 identities. A reconciliation
at 10:54 UTC found 27,128 with accepted protection receipts and 691 remaining;
these are dated counts, not live completion. It includes occurrence-edition
receipts and distinct Photos identities that reuse an existing catalog asset.
All 1,317 such reused-file identities inspected had protected catalog assets;
they require no duplicate download or inference solely to repair UUID counts.

The earlier queue included 44 changed-metadata videos and 14 explicit network-error
recoveries after the 664 shared-video recovery population. The later recovery
requests described above complete admission of the saved remaining video IDs;
actual transfer completion remains open. Local Ornith continues independently;
dreaming remains held.


## Live backup coverage in Dreamer

Execution Flow now reads the full native Photos census and reconciles its exact
identities against accepted backup receipts every 60 seconds. Its table separates
known identities, backed-up identities, remaining backup gaps, source-count time
and receipt-check time. Queue totals label native requests separately from media
items. These reads never launch capture, inference or dreaming. A failed read
preserves the last good value as stale; unavailable data stays unknown.

At December 1, 03:31:59 Pacific, the photo census was fully protected:
411,297 of 411,297 identities, including all 19 newly arrived photos. Video
coverage was 27,252 of 27,819, with 567 remaining. These dated results are not
a claim about arrivals after the source census. Ornith remains incomplete and
the explicit dreaming hold remains in force. The rendered table and its source
counts were checked; targeted reconciliation tests cover new receipts, duplicate
aliases and failed-read retention.
