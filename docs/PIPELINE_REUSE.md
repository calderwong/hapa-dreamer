---
title: Existing pipelines and the remaining Dreamer integration
date: 2026-12-01
owner: hapa-dreamer
status: source-and-owner-readback; integration-incomplete
---

# Reuse the existing acquisition and enrichment engines

Calder asked us to inspect existing capabilities before adding work. The earlier
readiness assessment overstated what was missing by looking mainly at the new
`dreamer_ingest/independent.py` adapter. Its empty backup queue is not an empty
backup library. Its one completed vision job is not the historical enrichment
population. Do not build replacement downloaders, catalogs or Ornith services.

## What already exists

Paths below are relative to the named owner, not this repository.

| Capability | Existing implementation and retained work | Actual remaining connection |
| --- | --- | --- |
| Discover and download Photos originals | Raw Library `scripts/get_current.py`, `scripts/get_current_photos.py`, `scripts/photos_backup.py`; two legacy backup ledgers plus incremental receipts. `docs/GET_CURRENT.md` documents whole-visible-ID comparison, late arrivals, original reuse and an installed daily job. | The original Get Current loop downloads/imports a batch and then indexes it under the same coordinator. Reuse its discovery, downloader and receipts; connect backup-only continuation so indexing cannot hold downloads. Refresh successor census after its finite selection ends; report inaccessible cloud scope. |
| Independent video backup | Raw Library `video_current/queue.py`, `continuation.py`, `download.py`, `importer.py`, archive inventory and journal. `docs/VIDEO_SEMANTIC_QUEUE.md` explicitly removes the old analysis-backpressure gate; code's semantic backup branch bypasses the 16-item ready gate. Backup and analysis already overlap. | Reuse this owner and its original receipts. Reconcile new/changed source IDs and outstanding exceptions without restarting deep video analysis. Existing native controls/deadlines need owner-specific continuation, not reset. |
| Image indexing | Raw Library `rawlib/image_queue.py`, `image_pipeline.py`, `image_overlap.py`: persistent preparation, one model owner, committed OCR/properties/EmbeddingGemma vectors and searchable catalog. The original full-image run had 398,976 selected images. | Keep committed results and identity/revision mappings. OCR/vector coverage is not rich description coverage. Admit only the missing enrichment facet; do not re-index all images to change the model. |
| Local media interpretation | Raw Library `rawlib/descriptions.py` and `video_current/semantic.py`: existing local Qwen3-Omni descriptions, Whisper transcripts, frame context, summaries and publication. `dreamer_ingest/video_frame.py` also supplies saved representative-frame results. | Reuse useful existing results. Route missing photo/frame descriptions through selected Ornith Vision via Hapa Harness. Adapt the existing frame extractor/publication rather than rebuild them. Full-video analysis remains deferred. |
| Ornith text enrichment | Turns Ledger `ornith_daemon.py`, `turn_ledger/ornith_service.py`, `corpus_enrichment.py`: durable queue, resume, checkpoints and semantic publication. | Reuse existing source-bound proposals. This is text enrichment over frozen reading units, not proof of a photo-vision pipeline or automatic new-source admission. New capture editions need incremental eligibility and the requested Harness route without replaying prior work. |
| Capture and Turn derivation | Turns Ledger native capture/importers; Dreamer `docs/CAPTURE.md` and registered-local-source capture/publication. | Extend from native cursors to a current declared source watermark. Remote-only accounts, unavailable exports and Notes attachments remain explicit gaps, not zero. Capture must run independently of paid dreaming. |
| Ornith vision adapter | Hapa Harness `src/vision.mjs`, `vision-models`, `vision-analyze`; Raw Library `dreamer_ingest/independent.py` publishes results into the existing catalog. | The one-photo route is implemented and qualified. Its new queue is integration scaffolding, not a replacement for existing owners. Consume new protected inputs during a backlog drain; extend exact video-frame/occurrence support. |
| Dream synthesis and delivery | Existing Dreamer cycles, agent-work, Narrative, Cards, research, owner delivery, freshness and context. | Add a persistent catch-up trigger over a frozen source watermark. Trigger one dream after required capture/backup/local enrichment catches up, then read back destinations. Preserve manual snapshot dreams. |

Raw Library root:
`/Users/calderwong/Documents/Codex/2026-06-29/can/hapa-raw-library-intelligence`.
Turns Ledger root:
`/Users/calderwong/Documents/Codex/2026-05-27/can-you-do-a-servey-of/work/hapa-turn-ledger`.
Harness root:
`/Users/calderwong/Documents/Codex/2026-11-23/files-mentioned-by-the-user-hapa/outputs/hapa-harness`.

The source/Second Brain search found an established Ornith **text** pipeline and
Ornith vision use in other applications, but did not establish a separate existing
whole-photo Ornith vision queue. Do not turn that bounded finding into a claim
that no other pipeline exists. A newly found producer should be reconciled by
source revision and result identity before admitting duplicate work.

## Current observations, not population totals

The native Ornith check returned `configured:true`, `active:true`, `alive:false`.
Its designated run `corpus-enrichment:5d7fd5290b874dcf85a6745106fd8b9b`
contains 10,051 `proposed`, 5,562 `proposed_partial`, 13,828 `pending`, and
29 `quarantined` reading-unit work rows. These are attributed proposals, not
human acceptance or a count of unique messages. Other historical runs overlap;
never add their counts together as unique coverage. No worker was resumed.

The shared Get Current/video status files contain mixed or historical cycle
projections and `needs_review` states. They cannot prove current library totals
or an active downloader. Reconciliation must read each owner journal/receipt and
process identity. PhotoKit-visible inventory is not an independent audit of
Apple's server-side synchronization. No fresh census/download/inference was run
for this investigation.

## Selected execution policy and build order

```mermaid
flowchart LR
  I[Current source inventory and watermark] --> B[Existing backup and capture owners]
  B --> P[Protected originals and captured revisions]
  P --> A[Existing local enrichment plus Harness Ornith vision]
  A --> E[Saved descriptions, tags, searchable text]
  I --> G[Catch-up reconciliation]
  P --> G
  E --> G
  G -->|Required scope caught up, once per watermark| D[Existing Dreamer cycle]
  D --> O[Connections, Narrative, Cards, knowledge and context]
```

Backup and enrichment operate concurrently. A protected item becomes eligible
immediately; the backup queue does not wait for its analysis. Later arrivals
advance the next watermark instead of endlessly postponing the current dream.
An item failure leaves a visible gap while unrelated items continue. Deferred
deep video analysis is recorded and excluded from the selected catch-up recipe;
failed required photo/frame/text work is not silently waived. A manual dream may
still use available saved editions with explicit coverage.

| Order | Existing board task | Finish criterion |
| --- | --- | --- |
| 1, parallel source lanes | DRM-62 media; DRM-61 turns/notes | Reconcile native inventories/receipts and drain missing eligible bytes/capture without inference gating. |
| 2, concurrent enrichment | DRM-64 integration; DRM-67 local analysis | One native authority per item; stream protected additions during drain; reuse accepted enrichment; Ornith through Harness; independent stops. |
| 3 | DRM-68 catch-up trigger | Persist watermark, recipe, outstanding required gaps, trigger intent and cycle ID; exactly one automatic dream even after restart. |
| 4 | DRM-65, DRM-63, DRM-66 | Substantive synthesis, delivery and destination readback from saved inputs. |
| 5 | DRM-29 | One full eligible watermark and a later real incremental update, with no duplicate originals or repeated accepted analysis. |

Documentation/registration work remains DRM-30. Newer-standard surface/telemetry
and authoritative-history gaps are DRM-69/70. They must not suspend independent
backup or become a reason to rerun working media tests. See [node adoption](HAPA_NODE.md).

This pass changes planning, registration and documentation. It is not a new
successful dream, a complete backup, or a certification of full protocol parity.
