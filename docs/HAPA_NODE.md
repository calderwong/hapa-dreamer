# Hapa Dreamer — node, operations and standards

Owner: `hapa-dreamer` · reviewed December 1, 2026 · working local prototype.
Source: [private GitHub repository](https://github.com/calderwong/hapa-dreamer).
Canonical checkout: `/Users/calderwong/Documents/Codex/2026-06-29/can/hapa-dreamer`.

Dreamer connects conversations, media, knowledge and work into history,
connections, Narrative, Cards and a readable ecosystem dashboard. It consumes
native source results; it does not replace their download, capture or indexing
engines. [Existing pipelines and remaining integration](PIPELINE_REUSE.md)
is the current execution plan. [Independent lanes](INDEPENDENT_PIPELINES.md)
defines backup, local enrichment and snapshot dreaming.

## Operating and development index

| Need | Existing owner document |
| --- | --- |
| Purpose and original requirements 0–11 | [Requirements](REQUIREMENTS.md), [architecture](ARCHITECTURE.md), [build scope](BUILD_SCOPE.md) |
| Human and agent operation | [README](../README.md), [AGENTS](../AGENTS.md), [feature parity](FEATURE_PARITY.md), [cycles](CYCLES.md) |
| Native owners and persistence | [Ownership](OWNERSHIP.md), [process/storage review](PROCESS_REVIEW.md), [control storage](CONTROL_STORAGE.md) |
| Telemetry, gaps and I/O evidence | [Metrics](METRICS.md), [run telemetry](RUN_TELEMETRY.md), [execution flow](EXECUTION_FLOW.md) |
| Release and evidence boundaries | [Release review](RELEASE_REVIEW.md), [update dreams](UPDATE_DREAM.md), [dashboard acceptance](DASHBOARD_ACCEPTANCE.md) |
| History and corrections | Git history; [delivery review](DELIVERY_REVIEW.md); [objective correction](OBJECTIVE_FIDELITY_REVIEW.md); [pipeline reuse correction](PIPELINE_REUSE.md) |
| Work | [Existing Dreamer Kanban](http://127.0.0.1:5181/?project=hapa-app-hapa-dreamer) |
| Standard target | [Pinned Base Hapa Node 0.1.0-draft.1](standards/base-hapa-node/0.1.0-draft.1/STANDARD.md), [adoption sidecar](../hapa-standard.json), [requirement mapping](STANDARDS_GAPS.md) |

UI: `http://127.0.0.1:8824/`; public `/health`, authenticated `/capabilities`
and `/v1/dreamer`; JSON CLI `python3 -B -m dreamer`. Reuse
`scripts/launch.py` and the exact existing service. The Desktop command opens the
same source-run application; it is not an independently packaged desktop shell.
The service was unreachable at this review; this documentation task did not
restart it or change any worker stop. No runtime-ready claim follows from the
registered URL. Credentials and private state remain ignored under `data/`.

## Registration and adoption

| Destination | Observed state and evidence |
| --- | --- |
| GitHub | Existing private repository; remote main checked directly. Current source changes require a verified push, tracked in the task handoff. |
| Overwatch | Existing `hapa-app-hapa-dreamer`, read and updated through its owner API; append-only history preserved. |
| Quest Keeper | Existing project returned by `GET http://127.0.0.1:8768/v1/projects`, including its canonical node path and board metadata. Reuse this binding. |
| Hapa front door | Existing Desktop symlink, `docs/NODE_MAP.md` and `docs/HAPA_DREAMER_ROUTE.md`. |
| Second Brain | Existing source-owned Dreamer articles; changed docs are indexed through `protocol_catalog.py` with exact revision readback. See `docs/protocol-index.json`. |
| Wiki | Existing Dreamer operational material plus `Operations/Hapa Dreamer Pipeline Integration.md`, linked to this owner. |
| Hapa Telemetry | Domain metrics exist in Dreamer, but no Dreamer entry was found in the local launch registry. Accepted shared telemetry binding remains open under DRM-69; a launcher declaration is not that receipt. |

Dreamer **targets** the pinned November 27 draft. It is **not fully compliant or
certified**. Existing UI/API/CLI and local session checks remain valid in their
documented scope. Gaps include peer-verifiable authoritative history, independent
desktop delivery, standardized I/O Bar, shared telemetry acceptance and durable
automatic documentation/standards reconciliation. None is hidden by a green
aggregate badge. The bundle is `bootstrap_source_only`, not a signed release.

For each meaningful capability, ownership, provider, incident or standards
change: update this source index/manifest and affected docs, append the owning
board event, index only changed approved articles and verify readback. Preserve
pending delivery if an owner is unavailable. This task performs that scoped
writeback; persistent automatic writeback remains DRM-70. Do not install another
scheduler or bulk refresh the entire Second Brain to update one node.
