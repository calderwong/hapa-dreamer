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
