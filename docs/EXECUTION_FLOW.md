# Dreamer execution flow

Status: implemented passive view, November 6, 2026. Open **Execution flow** in
navigation, or **Dreaming → See execution order & flow**.

The capability map explains all twelve requirements: inputs, work, outputs,
execution mode and remaining limits. Execution positions 1–12 differ from original
requirement IDs R0–R11. The order comes directly from `dreamer/cycle.py:ORDER`:

Turns → Photos/videos → History → Repositories → Truth → Story/gaps → Research
→ Boards/priorities → Narrative/Lore → Cards/artwork → Dashboard → Context.

Click a graph node or table row's capability button for the complete explanation
and a link to its working surface. Select a saved cycle to see actual actions,
states, output links, timestamps and holds. **Show saved dependencies** draws the
frozen prerequisites, rather than implying every adjacent stage must finish.
Dashed context arrows represent its different rule: pending actions must finish;
held work may be included in an honest handoff. Independent steps can proceed
when their own prerequisites and current controls allow it. Accepted means the
selected action saved its result, not whole-product or human acceptance.

The view reads state every 15 seconds while open, with manual Refresh flow,
last-success retention and visible errors. It reads the existing run store and
source-guarded run projections. It starts no capture/model/media/research job,
changes no pause or authorization, and adds no background scheduler. The existing
enabled metadata observer remains separate. Cycle listing uses explicit pages;
all saved cycles remain reachable through Load more saved cycles.

Shared read contract: `GET /v1/dreamer/execution-flow?run=ID&after=0&limit=30`;
CLI: `python -m dreamer execution-flow --run ID`. Omitting the run returns the
capability map. Both use `dreamer/execution_flow.py:view`; the UI renders the same
steps, order and saved dependency edges. Existing run detail owns controls,
full histories and source/output readers. This creates no new persisted store.

Verification: targeted tests cover unchanged history on reads, current output
visibility after a real fixture advance, dependency readiness, engine ordering,
and complete paged cycle access. Frontend syntax and live rendered checks are
recorded in the current handoff. No execution-engine behavior was changed.

Deployment uses the existing Desktop launcher: one qualified Python service,
no new children, workers or process topology. Existing durable records and scan
cursors survive replacement of that exact service. Only source/docs and one small
UI screenshot are added locally; no media copies or large writes.

## Reading without prior Hapa context

The flow now opens with a plain-language explanation of Hapa, Dreamer and a saved
cycle. The chart names the job and who starts it. Each capability includes its
purpose, a concrete walkthrough, an explicitly illustrative example, the evidence
that distinguishes preparation from completed work, and where its result goes
next. An automation explanation, saved-state definitions and glossary cover Turn,
mining, node/repository, Truth, Narrative/Lore, Card, Library/Second Brain,
owner/receipt and queue/handoff. No example is presented as a newly executed run.

These notes live in `dreamer/flow_notes.py` and travel through the same UI/API/CLI
execution-flow response. Execution order, dependencies, permissions and records
are unchanged. Existing exact outputs remain accessible when a cycle is selected.

## Visual reading aids

Every capability has a distinct local line icon in the chart and its detail.
Details include a source material → work to perform → intended result diagram,
icons beside explanatory headings, and connected numbered walkthrough cards.
The diagram describes the capability; it does not report completed execution.
Text labels and full explanations remain available, with decorative SVGs hidden
from assistive technology. Narrow screens stack the diagram vertically.

This is a presentation-only addition: saved-cycle states, dependencies, links,
15-second refresh and native controls retain their existing behavior. Verified
in the running app on desktop and at 390px, with no detail overflow; changed
JavaScript syntax and browser console checked. Existing backend checks reused.

## Counters for every step

The chart shows three leading counters per capability; opening a step shows all
its counters, source scope, measurement time and available source date. These
are current known inventories across all dates, separate from a selected cycle's
outputs. The same counters are returned by the execution-flow API and CLI.

| Step | Main counters |
| --- | --- |
| Turns | Captured Turn records, attributed human inputs, unresolved inputs; automation/context and word counts in detail |
| Photos/videos | Sum of the two saved PhotoKit censuses, photos, videos; incremental journal/index states in detail |
| History | Native Library Chapters and Volumes, Dreamer history reviews and intentions |
| Repositories | Known source locations, measured code lines and documentation words |
| Truth | Current adopted root observations, Dreamer reviews, source assessments |
| Story | Second Brain entities, Dreamer story frames, gaps and saved watches |
| Research | Second Brain records, Dreamer findings dossiers and research briefs |
| Boards | Known boards, open tasks, tasks marked Done, Dreamer proposals |
| Narrative | Dreamer narrative entries beside the native Library Chapter/Volume totals; Dreamer collections in detail |
| Cards | Cross-source Card records, all saved Dreamer queue entries, native image/video references and designs |
| Dashboard | Measurement groups with saved readings, current group refresh errors, Wiki articles and Second Brain records |
| Context | Saved handoffs, saved cycles, cycles completed for their selected scope |

`dreamer/flow_metrics.py` reuses saved dashboard aggregates and current Dreamer
record heads, without paginated-list caps. Media reads the identity-bound native
acquisition journals and their latest census through the existing owner readers;
known-item revision windows cannot replace acquisition totals. Census dates are
retained separately from read time, and journaled additions are never substituted
for the known Photos library. Two lane censuses can have different dates. Counts
of image references do not prove file availability; source locations are not
unique applications; cross-store Card duplicates remain unresolved. Dreamer
records include drafts and source-held records, not just accepted work. Historical
revisions do not count twice.

The existing 15-second flow refresh reads new values, including an open detail.
The source observer keeps its existing cadence; reading the map starts no scan or
native operation. Last good values survive a source refresh error; absent values
remain Unknown. Detail labels identify partial, older and failed-refresh readings.
No new storage, scheduler or worker is introduced. Targeted checks cover refreshed
counts, error retention, absent-vs-zero behavior, full-versus-delta media scope,
revision-window exclusion, and preservation of saved history.

Repository step headlines now retain the total and split Hapa Brewed from combined
Forked / Wrapper work. Details keep forks, wrappers, unresolved/upstream/conflicting
origins, unassessed locations and reference stores visible alongside code/docs.
Brewed explicitly includes ownership-declared locations, with the evidence split
in its counting explanation and the Nodes origin summary. The shared origin
partition reconciles to the same total; it does not claim unique-app counts.

R8 now automatically enters every new dream as **Reconcile attention with owning
work**, unless a substantive R8 author/reuse/compose action was selected; those
also save reconciliation when advanced. It compares exact owner tasks, retains
before/after statements and propagates a receipt into context. The live Truth
view reads current board states independently. This maintains the task account;
it does not autonomously verify every runtime claim or dispatch source pipelines.
See [Truth and whole-source coverage](TRUTH.md#task-bound-attention-and-whole-source-coverage--november-6).


Repository-step counters use the shared current origin breakdown, including the
separate explicit, declared and source-reviewed Brewed subcounts. Source reviews
are retained and rechecked; historical cycle results retain their original dates.
See [the origin investigation](audits/2026-11-07-origin-investigation.md).
