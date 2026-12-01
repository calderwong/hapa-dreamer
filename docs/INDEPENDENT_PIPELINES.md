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

December 1 clarification: Calder selected Ornith Vision through Hapa Harness.
The requested automatic mode starts one dream once required local work catches
up to a frozen source watermark; manual snapshot dreaming remains available.
That persistent trigger is DRM-68, not yet implemented. Existing backup, image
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
pending work; `--follow` discovers new protected photos between drain sweeps.
It currently does not rescan while a long pending sweep is draining; fixing that
live handoff belongs to DRM-64/67. There
is no window launch, recursive dream, automatic restart, or wall-clock expiration
of queue authorization. SIGINT/SIGTERM or a lane's `STOP` prevents new items.
Pausing one lane never pauses the other. An active native backup retains its own
stop mechanism; stopping its observer does not silently terminate that backup.

Backup JSONL items name an already-prepared native `request_id` and typed owner:
`photo-continuation`, `shared-photo`, `photo-recovery`, `video-backup`, or
`video-recovery`. Every manifest must say `backup_only:true`. Stable queue IDs
derive from source/revision/recipe; dispatch uses that ID once. Waiting native
jobs are observed, never restarted by polling. Preparation/census grants and
native storage/stop controls remain native-owned. This adapter does not claim
that a finite native request covers the whole source population.

Analysis configuration is `data/independent-work/config.json`: exact `harness`
root, absolute `node`, selected `profile_id`, and registered `external_roots`.
Discovery streams the whole protected image catalog, without a sample LIMIT.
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
hold, never an SSD mirror. Each lane has a 512 MiB metadata ceiling, including
DB/WAL/SHM, with a 1 MiB operation reserve. Harness text results have a separate
512 MiB ceiling. Aggregate new retained control allocation is at most 1.5 GiB;
these ceilings are not preallocated or permission for extra source copies.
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
