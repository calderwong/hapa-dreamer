# Hapa Dreamer application architecture

Version1 · November4,2026 · Implementation design; integration is in progress.
This is the complete target composition for requirements0–11, not a claim that
the entire application already runs. Current user direction defers restoration.

## Product boundary and decisions

Dreamer is one local application for a finite dreaming cycle and its accumulated
outputs. It coordinates existing owners and keeps a useful ecosystem view between
cycles. It is not a new raw conversation archive, Photos exporter, graph database,
Card origin store or scheduler. Use the existing Python standard-library service,
private SQLite control store and browser UI. No new framework or service is needed.

The first integrated project is `hapa-app-hapa-dreamer`. Its historical selection
is April18–24,2025 (California dates) plus the July5,2026 Avatar intention,
assessed against the saved ecosystem observations available on November4,2026.
The April23–24 history review and accepted narrative keep their own narrower
selections and exact citations. New capture is not a prerequisite for this journey.
The broad target remains real incremental turns/media and all0–11 outputs.

Dreamer owns intentions/reviews authored here, story/gap/research proposals,
narrative entries and immutable hierarchy/synopsis editions, Card design candidates,
frozen selections, cycle/run/queue coordination and delivery receipts. Native
source identities remain owner-scoped. Hapa Turns Ledger owns its corpus and
reading/enrichment editions; Raw Library owns media originals/index/results;
Overwatch owns task events; Second Brain owns acknowledged knowledge articles;
Avatar Builder owns durable Card creation/artwork. Overwind owns its acknowledged
subscriber history. Twin-memory retains its own forward-memory records.

**Writer decision:** local integration writes each record through its existing
native owner, never through a new universal turn mirror. The historical htl-005 /
AMP-104 reconciliation remains a separate cross-owner decision; this app neither
declares a new canonical forward mirror nor waits for that decision to read the
existing Ledger or author Dreamer records. Overwind/canon delivery stays held
where its existing authority is unresolved. One writer per record type is explicit.

## Composition

```mermaid
flowchart LR
  UI[Dashboard and detail views] --> API[Authenticated service and CLI]
  API --> Domain[Existing domain services]
  API --> Cycle[Finite cycle coordinator]
  Cycle --> Domain
  Domain --> Store[Dreamer records, events, units and queue]
  Domain --> Readers[Registered native readers]
  Domain --> Delivery[Typed owner delivery adapters]
  Readers --> Owners[Ledger, Raw Library, boards, repository views]
  Delivery --> Writers[Native record owners]
  Store --> Projection[Overview, discovery, lineage and context]
  Projection --> UI
```

`server.py` and `__main__.py` are transport adapters; `service.py` exposes the
shared application operations. Existing domain modules own validation and changes.
`store.py` owns local transactions, idempotency and append-only event integrity.
`sources.py` and domain readers enforce registered owner routes. `delivery.py`
provides durable intent/result handling for typed knowledge/board adapters.
The new cycle coordinator composes these operations; it must not duplicate their
validation, authoring stores or external-write implementations.

## Identity and data contracts

- Evidence: source ID + native ID + exact revision/digest + selector, source time
  and observation time. Preserve exact/proxy/partial distinctions and attribution.
- Authored output: record ID + immutable revision/digest + kind/layer + cited
  evidence, author/model/recipe and review history. A head is a selection, not
  permission to rewrite old editions. Facts, reports, inference and lore differ.
- Cycle: run ID, purpose, exact goals, frozen source/cohort watermarks, selected
  stages, allowed actions, deadlines/budgets, configuration and predecessor.
- Stage unit: cycle/stage/unit identity, dependency refs, input digest, status,
  attempts/lease, output references and reason. Commit accepted output refs and
  cursor together. Reuse matching accepted outputs, not another copied payload.
- Card: design/prompt revisions, ordered set edition, queue item and execution
  attempt are separate. Durable native Card ID/custody and owner acknowledgements
  join only after their real receipts. Artwork is referenced, never embedded in
  every run. A new model or prompt makes a child run; earlier variants survive.
- Delivery: exact output revision, target owner, stable key, before-state where
  needed, durable intent, attempt result and separate acknowledgement/readback.

Reuse `records/heads`, `runs/units`, `queue`, `sources/evidence`, `events/requests`.
Cycle manifests use `kind=dream_cycle`; existing review/research/delivery/art runs
remain their native kinds and can be linked as child runs. A `cycle-output` link
stores the exact record/run/evidence identity and producing unit; an existing
output is not retroactively claimed as newly generated. Add schema only where
these existing containers cannot express a required invariant.

## All0–11 stage contracts

| Item | Input → durable output | Component / owner route | User route and acceptance |
|---|---|---|---|
| 0 Turns/mining | Registered delta or saved selection → capture disposition, exact evidence, mined candidates and lore | `coverage`, `capture`, `capture_plan`, Ledger readers; native ingestion adapter; candidate authoring through service | Discussions → original branch/message → mined candidate with citation; unchanged replay adds no accepted duplicate |
| 1 History | Goal editions + exact history → dimensioned history review | `intentions`, `reading`, `semantic`, `library` | Intentions & History → reported versus observed results → exact evidence; old editions still resolve |
| 2 Repositories | Exact roots/revisions + goals/protocols → six-dimension findings | `sources`, `truth`, existing repository review contract | Ecosystem Truth → owner evidence/mismatch; unprobed runtime stays unknown |
| 3 Story/gaps | Reviews + contradictions → layered frame, typed edges, routed gaps/watch proposals | `story`; reuse Graphify via native adapter when qualified | Story & Research → frame/gap → evidence; creative acceptance never changes factual state |
| 4 Research | Frozen gap/brief + allowance → finite cited dossier + knowledge receipt | `research`, `knowledge`, `delivery`; Second Brain owner CLI | Brief → passes/contrary evidence → dossier → acknowledged delivery; an inconclusive run leaves the gap open |
| 5 Work | Board watermark + goals/findings → exact before/after priority proposal | `work`, `board_projection`, `board_delivery`; Overwatch | Work & Research → rationale → diff → permitted apply/readback; changed native state refuses stale apply |
| 6 Context | Exact cycle outputs + current directions → bounded context packet | `context` | Prepare context → why/what changed, caveats, next action and exact expansion; all0–11 dispositions represented |
| 7 Photos | Native still/video selection + controls → delta receipts, searchable media evidence, cultivation dossier | Raw Library adapters via `sources` and future typed media delivery; no second exporter | Media → new occurrence/interval → narrative/Card evidence; missing drive/expired lane visible and saved results usable |
| 8 Truth | Changed owner snapshots + goal/work evidence → current projection + dated corrections | `truth`, `lineage`, source registry | Overview → capability dimensions → as-observed history; no aggregate made-up completion score |
| 9 Narrative | Turns + Library/media + findings → entries, Chapter/Book/Volume, synopsis ≤500 words | `narrative`, `service`; Dreamer owns these editions | Narrative → ordered hierarchy → source; accepted synopsis survives invalid draft, amendments preserve history |
| 10 Cards | Same lore input → A–F designs, frozen sets, queue/runs/variants | `service` design/set/run contracts; typed Builder adapter | Cards → all six fields → queue → model run/variant history; ambiguous provider outcome never blindly repeats |
| 11 Dashboard | All above refs/statuses → coherent overview/discovery/detail projections | `dashboard`, `discovery`, `visibility`, `lineage`, browser views | Synopsis → intention/outcome → attention/next work → recent output → exact source; keyboard/narrow use and loading/error states |

Every stage is present in a cycle manifest even if held, unsupported, excluded
or satisfied from existing evidence. A disposition never fabricates an output.

## Cycle lifecycle and dependencies

Prepare freezes selection, goals, action scope and all stage dispositions; it
starts no work. Explicit advance admits an eligible unit. Acquire/read turns and
media independently; then history/repository/Truth assessments; story/gaps;
bounded research; work proposals and narrative/Card co-production; refresh Truth
and synopsis selections; compile context last. Dashboard projections are readable
throughout. Research may feed a later attributed assessment within the frozen
allowance, never an unbounded self-expanding loop.

Cycle states: prepared, running, partial, waiting_for_owner, paused, cancelled,
failed and completed_for_scope. Unit states distinguish pending, claimed,
accepted, held, failed and not_requested. A held video lane does not block useful
turn/history work. Completion requires every requested stage's disposition and
all mandatory output references; a skipped action is not successful execution.
Quality/review, native delivery and process liveness remain independent states.

Claim/submit/checkpoint operations use current deadlines and retained consumption.
Resume retains IDs and accepted outputs. Pause/cancel stop new admission; expired
authority is never renewed implicitly. Cross-owner writes use the existing
delivery journal, with ambiguity reconciled by owner readback before replay.
Saved-evidence review remains a small coverage operation, not a substitute cycle.

## Shared surfaces and dashboard behavior

Current domain APIs/CLI remain authoritative. Cycle prepare, advance and control now exist under `/v1/dreamer/cycles` with
matching CLI commands; advance atomically creates or links outputs. Status uses
the existing run readers. See [CYCLES](CYCLES.md) for the implemented local scope. An explicit finite
worker can later call the same operations; initial transport requires no new
daemon, scheduler or child pool. Browser reads never dispatch.

Overview leads with the current synopsis, then intentions and scoped outcome
evidence, recent outputs, attention, latest runs/queues and next work. A source
strip retains native observation times and scope. Counts describe their named
selection. An intention without a linked review says no assessment recorded.
An authored observed-result claim remains attributed evidence, not user acceptance.
Work suggestions retain recorded priority and dependencies; no name-only joins.

Every overview item has a direct existing detail/read route. Details put useful
content before technical receipts. Global scope must eventually pin project/goal,
source/time meaning and watermarks consistently across pages; current unsupported
filters are not shown as working. Search uses existing discovery and dedicated
native readers. Output gallery previews remain bounded and metadata remains useful
when artwork/media is unavailable. Existing visibility and lineage are reused.

## Bounds, failures and delivery sequence

Existing private control allocation stays128MiB with8MiB commit reserve. Native
payload stays at its owner; full media remains external. No restore/storage
operation is introduced by this architecture or overview. Existing credentials,
exact-loopback sessions, source restrictions, pauses and spend limits remain.
Failed reads keep last-good dated observations; state changes expose affected
outputs and retry/reconciliation routes. Production hardening is scoped to the
actual operation, not a prerequisite for every saved-evidence user journey.

Finish in this order: architecture/ownership → integrated overview and read-only
review → composed finite cycle/output links and Card queue controls → authorized
native deltas/cultivation/delivery → full0–11 acceptance → optional recurrence.
Architecture design is specified here; cycle composition, media execution, native
Card/artwork delivery and full journey acceptance remain implementation work.

Accept the architecture by tracing each row above through its existing or planned
module, owner, stored identity, transition and UI/API outcome. Accept implementation
with the six journeys in DASHBOARD_DESIGN, including two interruptions, stale
write rejection, withdrawn evidence, retained variants and real/fixture boundaries.
Close each board task only against its full acceptance; documentation is not
runtime evidence. This design resolves Dreamer's local composition without
claiming resolution of held external publication or incomplete native adapters.
