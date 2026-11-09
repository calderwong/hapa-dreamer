# Current scope amendment — November 8, 2026

Calder requested reassessment and re-prioritization of the native Dreamer board,
then a goal to drain it to a working full-dream MVP. Implementation remains
explicitly authorized. [MVP_DREAM.md](MVP_DREAM.md) defines the current execution
order and completion boundary; older read-only-first sequencing below is historical.
Reuse the existing application and native owners. Do not replace full-source work
with a selected demonstration or another visibility-only milestone. Manual start
and disclosed agent-assisted work are valid MVP operation; autonomous model calls,
new schedules, spending, publication and paused-worker resumption require their
actual applicable scope. Existing grants persist; no new blanket approval gate.

The November 8 board update changes priorities and acceptance only. It starts no
pipeline and closes no implementation card. DRM-57 stays active; DRM-64 is the next
implementation unit. Presentation and full release work remain after execution.

---

# Build scope — November 4, 2026

Direct current user instruction: “task out the kanban board with the requirements for everything and the dashboard if they are behind, then set a goal to drain the board and create the Hapa Dreamer app.” Original message ID is not exposed; authority is the directly visible user message. Goal is active in the current Codex chat. Previous scope was planning-only; this is an explicit implementation amendment.

Mode: inspect native owners, prepare and write Dreamer app/source/private records, append scoped Dreamer board progress. Exact root: `/Users/calderwong/Documents/Codex/2026-06-29/can/hapa-dreamer`; future Desktop entry points to this owner. Native pipeline controls/records remain owner-written. No inferred resumption of expired Raw Library video work or provider spending.

Standards read: shared grounding, Agent Start, HAPA_PROTOCOL_STANDARDS, process-boundary, storage placement and durable work (including canonical requirements), authorization continuity, prototype lifecycle and scoped Second Brain continuity. Exact source hashes are retained in the planning manifest; fresh gates apply at execution.

Build order: source/owner registration and secure feature spine → real read-only dashboard over existing owners → durable bounded review runs and authored records → native integration/qualification → live UX and delivery. The 45 existing tasks already cover 0–11; additional implementation/qualification gaps are tracked explicitly rather than hiding them in a scaffold-complete claim.

Initial aggregate authoring/test working-set ceiling: 128 MiB source/docs/fixtures/Git plus 128 MiB private test/runtime data, no model weights or media downloads. Admission ceilings will be enforced for persistent runtime separately; no native owner database size is charged as if it were copied into Dreamer. Temporary tests use bounded synthetic data and cleaned task-only paths. Whole-corpus forecasts are required before any large native execution.

Recovery: new repository starts from no prior Dreamer runtime; Git commits protect source stages. Native board config is recoverable from commit 9db55d3; append-only event prefixes preserve prior task state. No repeated full owner snapshot or media copy is created.

Process design: Python standard-library domain/SQLite with a single-process single-request loopback HTTP server, no automatic workers/threads/subprocesses, no startup scans or dispatch. Explicit artwork allocation now owns one finite native Electron helper through the existing event loop; see `CARD_EXECUTION.md` for its process, permit and shutdown boundary. A separate bounded file-based integration harness may launch one server child at depth one and always terminate/wait for it. No recurring scheduler is installed. Future owner dispatches require individual process-boundary review.

## Every-cycle delivery efficiency — 2026-11-05

Calder requires priority/dependency review and self-critique every build cycle.
Follow [the repository rule](../AGENTS.md#every-cycle-delivery-efficiency--2026-11-05): finish missing behavior, avoid
premature acceptance polish, reuse locked verification and justify reruns with
changed evidence. Use the current handoff for changing priorities; dated sequences
above do not mandate repeating completed work. This documentation change adds no
application behavior and closes no implementation card.

November 8 full-dream runtime revision: the initial 128 MiB prototype control
allocation is superseded by [Control storage](CONTROL_STORAGE.md): 1 GiB shared
metadata/journal/packet ceiling, 448 MiB database ceiling, unchanged native media
placement. This follows observed full-run growth and removes repeated history
copies from new pickup/event responses. Source/test scope remains separate.
