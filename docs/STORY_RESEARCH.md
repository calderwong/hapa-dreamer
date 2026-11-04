# Story framing, knowledge gaps and research briefs

Open **Story & Research** to connect saved source evidence and exact authored
editions, inspect typed relationships, record actionable gaps and prepare finite
research. These are private Dreamer records. Graphify remains the ecosystem graph
compiler; Dreamer adapts its `hapa.graph.fragment.v1` node/edge vocabulary for a
small selected overlay, without copying or recompiling the native atlas.

## One authoring and reading contract

UI forms, authenticated `POST /v1/dreamer/records`, and CLI
`save-record FILE --request-key KEY` use the same validators. Read with
`records --kind story_frame|gap|research_brief`, `record ID --revision N`, or the
corresponding `/records` and `/records/detail` API. Old editions remain readable;
revision writes require the current expected revision and a change reason.
A research brief is immutable: changed scope requires another brief and does not
reset any existing execution allowance. Pass execution is separate upcoming work.

All three kinds carry author, authored_at (zoned ISO time or explicit null),
time_note, exact evidence IDs, authority and canon state. Source reports,
observations, inference and creative relationships remain distinct. These fields
are attributed claims, not independent verification or permission to execute.

### Story frame

Required framing fields: purpose, participants, tensions, causal hypotheses,
milestones, constraints, possible next chapters and 1–8 alternative framings.
Layer is factual, interpretive or lore. Review is draft or accepted_creative;
creative acceptance applies only to lore and never changes factual or canon state.

Nodes contain a local key and exact target: evidence ID, record ID/revision, or
run ID with frozen manifest digest. The server resolves labels, native owner and
kind, and derives identity from the target rather than its display name. Same-name
sources remain distinct. Duplicate exact nodes refuse. Records can include goals,
Truth reviews, narrative Books, Card sets, native message citations and media
observations. Run status remains separate from the frozen manifest identity.

Edges use derived_from, supports, contradicts, qualifies, implements,
advances_goal, depends_on, supersedes, investigates, overlaps or narrative_parallel.
Each carries exact endpoints, layer, evidence basis, citations, author, time and
confidence explanation. Direct observations additionally name verifier, method,
scope and limitations. Derivation cycles refuse; ordinary related links can cycle.
A lore record cannot establish a factual edge. An edge's presence never counts as
independent support for its own source. The UI provides an accessible relationship
table with links to exact targets and edge evidence; unconnected members stay
visible too.

### Knowledge gap

A gap names question, decision served, what is known, closure evidence, owner,
provisional priority/rationale, alternatives and affected exact records. Types:
missing evidence, contradiction, stale claim, untested capability, missing
owner/adapter, unexplained outcome and external development. Routes: ask human,
local inspection, authorized verification, external research or monitor.

Contradictions require both cited sides, retained across revisions; separate IDs
are not automatically independent sources. Open, investigating, inconclusive and
resolved remain different states. Resolution requires a cited explanation and
closure evidence; an inconclusive research outcome cannot silently resolve a gap.
The UI creates/revises open, investigating and inconclusive gaps. Evidence-backed
resolution uses the same API/CLI validator; a review form for closure is still to
be added with research execution. No gap route launches a worker or schedule.

### Research brief

A brief freezes an exact gap edition, question, hypothesis/alternatives, decision,
scope/exclusions, privacy, model declaration, source policy, quality bar, useful
stop conditions, 1–3 passes, elapsed-time ceiling, absolute deadline and USD ceiling.
Each pass identifies the uncertainty it can resolve and when to stop. Local source
IDs must be registered; external research is explicit. Declared ceilings are
planning constraints, not provider authorization. Maximum admitted plan: 86,400
seconds, three passes and $1,000; execution admission may impose stricter current
limits. UI prepares a three-pass plan; API/CLI also support one or two passes.

## Bounds, visibility and ownership

At most 64 selected nodes, 128 edges, 32 affected gap targets, 16 citations per
edge, and the existing 256 KiB request/128 MiB aggregate control-store caps.
Records persist in the existing append-only edition/event transaction with stable
request replay. No schema migration, full-corpus cache, model, child or native
write is introduced. Source 73352f9 plus the existing immutable event prefix is
the pre-change recovery point. Native media remains external and owner-held.

Current restrictions are checked on read through selected evidence, pinned record
members and run inputs. Hidden & Restricted includes this inherited lineage and
reports unavailable sources separately. Story search shows up to 100 latest
editions per kind; it is a scoped title/question/purpose filter, not a global atlas
search. Historical editions remain available by ID/revision.

## Real selection and remaining work

The first real overlay connects 11 exact nodes with six typed edges: the April
2025 history-distillation intention and review, Graphify's contract/implementation
gap and completed registry-design scope, a saved media review hold, a narrative
Book, Card set and prepared illustration run. A narrow contract conflict is
preserved without claiming that registry completion itself was false or that a
live endpoint was exposed. A sourced open gap and three-pass, zero-provider-cost
brief ask which native Graphify route can supply a bounded passive neighborhood.

Six source scenarios test identity/replay, cycles, evidence requirements,
creative/factual separation, conflicting-source retention, closure evidence,
frozen briefs, limits and inherited withdrawal. The full suite contains 75 cases.
Live authoring/navigation evidence is recorded with the final qualification.
Research execution/dossiers, native graph adapter, watches, knowledge-owner
acknowledgement and the complete 0–11 dreaming cycle remain open.

## Live qualification — November 4

The served app displayed the 11-node/six-edge real frame, opened its exact human
intention, and displayed both sides of the gap plus the frozen three-pass brief.
A source-selection defect in the editor was caught by duplicate-identity
validation before mutation, then repaired. A second UI save created frame edition
2 with a more testable comprehension hypothesis; all 11 node identities and every
edge's original citations matched edition 1. Existing editions remained intact.
The 22,666-byte context included all twelve stage dispositions and exact
story/gap/brief revisions. The event chain verified 99 events before the board
refresh. 75 Python cases and six transport cases passed; test temporary paths
returned to baseline. This qualifies authoring/preparation, not research execution.

Follow-up: actual finite agent-assisted execution is now qualified separately in
[Research execution](RESEARCH_EXECUTION.md). The historical preparation evidence
above remains dated; a brief links to its associated current run without changing
its frozen original scope or allowance.
