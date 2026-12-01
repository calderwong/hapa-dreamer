# Dreamer interface routes

## Current contract correction — December 1, 2026

New cycle preparation rejects `execute` and `capture_current`. Those modes in
the historical November 8 sections below are retained legacy behavior, not
current entry points. Capture/media owners run independently; saved outcomes
can be composed into new snapshot dreams. See [native reuse](PIPELINE_REUSE.md).

| Capability | UI | API | CLI | Remaining gap |
| --- | --- | --- | --- | --- |
| Independent lane observation | Execution flow | GET `/v1/dreamer/execution-flow` | `execution-flow` | Current adapter queue counts do not aggregate all native historical work. |
| Manual snapshot dream | Dreaming cycle preparation/continuation | Existing `/cycles/prepare`, `/cycles/continue` | `cycle-prepare`, `cycle-continue` | Reuse saved source editions; no native acquisition dispatch. |
| Native queue controls | Native owner surfaces | Native owner contracts | Raw Library `dreamer_ingest/independent.py`; Ledger capture/enrichment | Dreamer-wide control parity and continuous native handoff remain DRM-64/67. |
| Catch-up-triggered dream | Planned | Planned | Planned | DRM-68; durable watermark and one trigger intent, not a per-batch dream. |
| Standard I/O and desktop shell | Partial/absent | Shared evidence routes still needed | Same | DRM-69; the existing Desktop launcher does not establish shell parity. |

One domain spine serves the local UI, authenticated `/v1/dreamer` API and
`python -B -m dreamer` JSON CLI. The registered native Python runtime is documented
in README; private credentials stay outside browser/source. Table entries are
implemented routes, not claims that every scope or native owner is accepted.

| Requirement | UI | API beneath `/v1/dreamer` | CLI / contract |
| --- | --- | --- | --- |
| 0 Turns and mining | Discussions; evidence → Mine candidates | Capture, history and records routes | `capture-preview`, `capture-execute`, `history-units`, `save-record`; CAPTURE.md, MINING.md |
| 1 History and intentions | Intentions & History | `/records`, `/records/detail` | `records`, `record`, `save-record`; INTENTIONS.md |
| 2 Repository review | Ecosystem Truth; repository findings | `/records`, `/records/detail` | `records`, `record`; REPOSITORY_REVIEW.md |
| 3 Story/gaps/watches | Story & Research | `/records`, `/watches/prepare`, `/watches/check`, `/watches/control` | `save-record`, `watch-prepare/check/control`; STORY_RESEARCH.md, WATCHES.md |
| 4 Research/knowledge | Research brief → finite run → delivery | Research and knowledge routes | `research-prepare/claim/checkpoint/submit/finish`, `knowledge-prepare/advance`; RESEARCH_EXECUTION.md, KNOWLEDGE_DELIVERY.md |
| 5 Work and priorities | Work & Research | Work and board-delivery routes | `work`, `check-proposal`, `board-prepare/advance`; WORK.md, BOARD_DELIVERY.md |
| 6 Context | Prepare context; cycle handoff | `/context`, `/records` | `context`, `save-record`; CONTEXT.md, CYCLES.md |
| 7 Photos/video | Media; acquisition/review/cultivation | Media ingest/review and native search routes | `media-search`, `media-ingest-prepare/advance`, `media-review-prepare/decide`; MEDIA.md |
| 8 Truth | Ecosystem Truth | Truth and lineage routes | `truth-overview` (including `--source`), `truth`, `truth-entity`, `lineage`; TRUTH.md, LINEAGE.md |
| 9 Narrative | Narrative; current synopsis | Narrative and records routes | `narrative`, `narrative-review`, `current-synopsis`; NARRATIVE.md |
| 10 Cards | Cards; queue; comparison; native origin | Queue, Card run and owner routes | `queue`, `queue-control`, `prepare-card-run`, `compare-card-runs`, `card-owner-custody`; CARD_OWNER.md, CARD_CUSTODY.md |
| 11 Dashboard | Overview, Search, Dreaming, paged run events | `/overview`, discovery, `/runs`, `/runs/detail`, `/runs/history` | `status`, `discover`, `runs`, `run`, `run-history`; OVERVIEW.md, DISCOVERY.md, RUN_TELEMETRY.md |

Exact request schemas and limitations live in each linked contract. Cycles reuse
`cycle-prepare/advance/control` and `/cycles/prepare`, `/cycles/advance`,
`/cycles/control`. Passive reads never dispatch native work. Native owner writes
are individually typed, bounded and qualified; design, origin, publication,
artwork and human acceptance remain separate. The [release review](RELEASE_REVIEW.md)
records current limits, including unpublished Cards and no authorized recurrence.

Completed author steps in an active dream offer **Update this step**. UI,
`POST /cycles/control` and `cycle-control FILE --request-key KEY` use the same
`update_author_stage` action with `run_id`, `step` and `reason`. Existing editions
and attempts remain saved; destination/context readbacks must be refreshed.
[Late-result integration](CYCLES.md#updating-an-already-accepted-author-step--november-30).

## Human reading routes — November 6

| UI | Read-only API beneath `/v1/dreamer` | CLI |
| --- | --- | --- |
| Overview writing history | `/human/history` | `writing-history` |
| Ecosystem work, all boards | `/ecosystem/work` | `ecosystem-work` |
| Search, native content | `/content/search` | `content-search` |
| Article/document reader | `/content/read` | `content-read` |
| Unfinished media items | `/media/open-work` | `media-open-work` |

The conversation reader uses `/secondbrain/conversation?view=human` to show
nonempty user/assistant text; `view=all` retains every imported entry. The response
reports the number of technical/empty entries, and the original reader remains
visible. Search text scans use bounded continuation, not a new corpus mirror.

Attention / coverage: Ecosystem Truth and saved R8/context readers ↔ `truth-overview`, `whole-coverage [--run ID] [--after N]` ↔ `/v1/dreamer/truth/overview`, `/truth/coverage`, `/truth/selection`. All share the native read projections; reconciliation persists through the shared cycle domain.

## Hapa Protocols master inventory

Top-level UI: Hapa Protocols → Find & apply / Inventory & coverage / Redundancy & naming. Shared read-only APIs: `/v1/dreamer/protocols/inventory`, `/families`, `/review`. CLI: `protocols`, `protocols --review`, `protocol-families`. The existing indexed article reader remains available. See [protocol definitions and freshness](PROTOCOL_GUIDE.md).

### Expanded protocol guidance and exact sources — November 7

| Behavior | UI | API | CLI |
| --- | --- | --- | --- |
| Practical guide, steps and worked example | Hapa Protocols → entry | `/v1/dreamer/protocols/families?id=...` | `protocol-families --id ...` |
| Search guide content | Find & apply search | families `q` | `protocol-families --q ...` |
| Read original document/Card text | Read complete source / per-representation reader | `/v1/dreamer/protocols/source` | `protocol-source` |
| Guide coverage and freshness | Practical guides tile; guide/source revision notes | inventory `stats`, `guide_edition` | `protocols` |

Guide text is authored interpretation; examples are illustrative. Source reading
retains original owner authority and digest-guarded continuation. No new native
pipeline or generation action is introduced.

Protocol Card attachments share the existing Hapa Protocols surface, `/protocols/media`
API and `protocol-media` CLI: native images, gallery paging, source-linked Card text,
explicit related teaching associations, coverage/gaps and five-minute metadata
refresh. Images remain owner-resident. Saved video references are visible; this
slice does not add playback or generation. See [protocol reader](PROTOCOL_GUIDE.md#existing-protocol-cards-and-artwork--november-7-2026).

## Protocol history — November 7

The Hapa Protocols family detail, `/v1/dreamer/protocols/history` and
`protocol-history FAMILY` share reviewed history, native associations and exact
Chapter/Volume containment. `/history/mentions` and `--mentions` expose paged
unreviewed name matches. [Contract and trial scope](PROTOCOL_HISTORY.md).

## Ecosystem Card Library — November 7

Cards dashboard/search/detail ↔ `/card-library`, `/card-library/detail`,
`/card-library/image` ↔ `card-library [--q TEXT] [--source SOURCE] [--type TYPE]
[--media image|video|none] [--value description|abilities|prompt]
[--order content|name|newest|oldest|source|type] [--after N] [--limit N]` and
`card-library-detail ID`. Shared counting/reader contract: [CARD_LIBRARY.md](CARD_LIBRARY.md).

Card identity grouping (November 8): Cards Show selector; API card-library
`view=cards|multi|records`; CLI `card-library --view`; shared card_identity module.
All original copies open through the existing detail route. Overview reads the
same distinct-identity, multi-source, collection and source-record totals.

Connected cycle execution (November 8): Dreaming → cycle → Start / continue
connected work ↔ `POST /cycles/continue` ↔ `cycle-continue FILE
--request-key KEY`. Cycle pause/resume/cancel CLI and UI use the existing server
owner. Exact native request selection is available in the cycle editor.
[CYCLES.md](CYCLES.md#connected-execution--november-8-drm-64-in-progress) defines
current execution and remaining full-source/agent/freshness integration.

Current capture planning: the cycle editor's step-0 `capture_current` option,
`POST /cycles/prepare` and `cycle-prepare FILE` all freeze the registered owner;
Continue plans once and then executes the saved scope. Counts and preview links
appear in run detail. Other harnesses and reading publication remain separate.

Native reading publication: capture run detail Publish / Stop / Read back ↔
`POST /capture/publish`, `/capture/stop`, `/capture/publication-reconcile` ↔
`capture-publish`, `capture-stop`, `capture-publication-reconcile`. Each takes a
JSON file and request key. Cycles use `publish_reading` on step0; new current
capture plans default to true. The same server handle owns capture and publication.

## Named cycle agent work

UI: cycle stage → Agent work; source readers, claim/checkpoint/release and typed
result submission. API: GET `/agent-work`, POST `/agent-work/{claim,checkpoint,submit,release}`
under `/v1/dreamer`. CLI: `agent-work` plus matching mutation commands. All share
`dreamer.agent_work` and existing cycle/content validation. No provider dispatch.

Complete Photos edition reading and acquisition→agent handoff share UI/API/CLI:
`media-edition`, `pin-media-edition`, `cycle-media-reading`, and
`agent-work-media-inputs`. See [Media](MEDIA.md#complete-edition-reading-and-acquisition-handoff--november-8)
for selectors, bounds and the distinction between attached inputs and cultivation.

| Cultivation continuation | Acquisition → Continue cultivation → Pick up next unfinished batch | GET `/cycles/cultivation-coverage`, POST existing `/agent-work/media-inputs` | `cycle-cultivation-coverage`, `agent-work-media-inputs` | Stage-specific acquisition/input/output reconciliation; resumes saved inputs; no model dispatch |
