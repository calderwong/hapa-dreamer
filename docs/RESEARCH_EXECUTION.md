# Finite research, findings and visibility

Status: implemented **agent-assisted research with local and retained external citations**. The
interactive researcher performs the inspection; Dreamer admits claims, preserves
findings and exposes the run. A claim does not start or prove a live process.
Automatic harness/provider dispatch remains open. Scoped knowledge delivery has
real owner acknowledgement; see KNOWLEDGE_DELIVERY.md. A brief's spending ceiling
grants no spend.

## Human, API and CLI paths

Story & Research → exact brief → Prepare research run → Claim next research pass.
The run exposes the frozen brief, allowance, deadline, attempts, accepted findings,
retained checkpoints, challenges and source links. Record findings or checkpoint
offers structured fields and exact saved evidence selection. Write cited dossier
preserves competing explanations, remaining gaps, implications and recommendations.
Pause, resume, cancel and reconcile retain consumed limits and accepted work.

Authenticated POST `/v1/dreamer/research/{prepare,claim,cite,checkpoint,submit,control,finish}`
uses the same domain functions as CLI `research-prepare`, `research-claim`,
`research-cite`, `research-checkpoint`, `research-submit`, `research-control`, `research-finish`.
Each CLI action accepts a JSON file and stable `--request-key`; `--dry-run` reports
the intended boundary without claiming full validation or execution. Read through
`run ID`, `runs` and `record ID` / their existing authenticated API counterparts.

Prepare selects `brief_id` and exact `brief_revision`. Claim names `run_id`,
`worker` and `lease_seconds`. Checkpoint/submit require the exact `run_id`,
`pass_id`, `lease_id`, source IDs, summary, resolved/remaining uncertainty,
limitations, cited claims and challenge method/result. Claims distinguish original
source observation, source report and inference, and state applicability. Control
names the action and inspection/reconciliation reason. Finish supplies a title
and a structured dossier; run completion and the immutable dossier commit together.

## Bounded work and recovery

- One run per exact brief edition; preparing again cannot reset its allowance.
- One current claim, 1–3 planned passes, at most three attempts per pass.
- Each claim reserves 3–300 seconds including two seconds to commit. The complete
  window is charged without refund, even after interruption. It is an admission
  allowance, **not measured elapsed research time**. Accepted outputs separately
  record time from claim; host conversation cost is outside Dreamer's measurement.
- New claims and submissions stop at the applicable deadline/reserve. This does
  not kill an external agent. Expired claims need explicit reconciliation; no
  automatic retries, deadline extensions, pause override or attempt resets.
- Six checkpoints/pass; each authored output ≤24 KiB, aggregate pass history
  ≤180 KiB, dossier ≤96 KiB, within the shared 128 MiB local metadata ceiling.
  Three pass histories are at most 540 KiB before manifest/events/receipts. No raw
  media or full conversation/atlas copy is admitted. Request/result envelopes
  retain the existing 256 KiB limit; oversize responses roll back their mutation.
- SQLite FULL-synchronous transactions atomically commit unit output, state,
  append-only event and idempotency receipt. Accepted work has zero intentional
  replay; only the current uncommitted claim can be lost. Local durability is not
  independent-device protection. Exact source/config references survive restarts.
- Dossier finalization can preserve accepted work after admission expires. An
  early stop must be inconclusive and list omitted passes. Neither completion nor
  an answered research question automatically closes the knowledge gap or promotes
  canon. Delivery remains `local_dossier_only` until owner acknowledgement exists.

## Visibility and restrictions

Run summaries and Overview expose effective deadline/lease/attempt/budget states,
accepted/planned counts, checkpoint/attempt counts and remaining admission allowance.
No invented liveness or ETA. Saved outputs retain source observation dates, model
declaration, worker attribution, limitations and contrary evidence. Current source
restrictions and route changes produce a reasoned run summary and appear in
Hidden & Restricted, while operational counts remain visible. Restricted payload
text is not copied into telemetry. Pinned briefs and research-derived story links
inherit source restrictions. An out-of-audit-scope source is explicitly unknown.

## Qualification and actual result — November 4, 2026

Five exact Graphify files (180,179 bytes at inspection) were registered as document
sources: `hapa_graphify/api.py`, `hapa_graphify/core.py`, `tests/test_api.py`,
`docs/API.md`, `docs/PERFORMANCE.md`. Whole-file digests and bounded excerpts are
saved; originals remain at their owner. Existing installations add them using
`scripts/configure_local.py --add-research-sources`, which refuses configuration
drift. Native Graphify was neither imported nor started; no broad graph operation,
native tests or endpoint was run. Source inspection does not require an atlas build.

Real run `research:32ce4599d99c2293ab241592` accepted all three passes and one
checkpoint. Three 240-second windows consumed 720 of 900 admitted seconds;
measured claim-to-result durations were 20.779, 28.541 and 35.581 seconds. The
local dossier `record:1b4aeb37aba431346c279c66` edition 1 preserves ten cited claims.
The original open gap is unchanged. The earlier, narrower brief remains preserved.

Findings: an existing sidecar-based group-neighborhood route is reusable, but
response slicing does not cap input reads. Combined overview and selected-report
neighborhood semantics differ. Proposed adapter limits and runtime qualification
remain future work, with no claim of a current data defect or measured latency.

All 82 Python cases passed in the final complete-slice run (1.574 seconds).
An earlier context assertion was updated to the implemented local-dossier state.
Six transport cases passed. Research proof includes two independent child
exits after commit and before acknowledgement, reopening/replay without duplicate
outputs or budget reset, expired checkpoints, provider refusal, source withdrawal,
route changes, oversized outputs and atomic finalization. All owned fixture
children were reaped and test temporary paths returned to zero. Live dossier →
run → exact evidence navigation and checkpoint visibility were verified.

DRM-18 remains in progress: its full dispatch/external-source scope and prerequisites
DRM-25/26 are not complete. This slice is a real finite research outcome, not full
Dreamer or native knowledge-base delivery acceptance.

Final live checks: the brief links to its completed run; exact claim evidence
opens its original owner/source identity and saved date. Collapsed pass details
keep the summary readable. Keyboard focus reached the brief control; the 390 px
layout had no horizontal dialog overflow. Saved preview: workspace
`outputs/hapa-dreamer/RESEARCH_EXECUTION_PREVIEW.jpg`. The all-stage context was
23,663 UTF-8 bytes; 117 local events verified before final board synchronization.
Private runtime footprint was 7,401,472 bytes under the 128 MiB ceiling.


## External citations and exact admission — November 5

An externally enabled frozen brief now exposes **Retain external research citation**
in an active pass. Supply the URL, title, publisher, author, publication date/version
(or unknown), retrieval time, exact location, retained material, retention basis,
primary-source basis, common-origin group, applicability and limitations. Distinguish
quotation, researcher summary and availability metadata; record retracted/unavailable
observations explicitly. The source picker includes this run's retained citations.
The exact citations remain expandable after the pass expires. Knowledge delivery
includes their locators and attribution, without copying retained source text.

POST `research/cite` / CLI `research-cite FILE --request-key KEY` use the same
transaction as the form. An exact active pass/lease and frozen external-source
policy are required. No URL fetch, automatic crawler, worker or provider is launched.
These are attributed collector observations, not independent verification by Dreamer.
Another brief's citations are not silently admitted. Exact repeated input reuses
its evidence identity; changed title/content/metadata creates a new observation.
A later observation of the same URL/section replaces the current source pointer,
while the earlier edition remains readable and its derivatives require review.

At most 32 observations per run, including revisions; each serialized observation
is capped at 32 KiB. The maximum retained citation payload is 1 MiB, plus bounded
row metadata/events/request receipts and commit journal under the shared 128 MiB
control-store admission. No full page, video, original photo or media mirror is
created. The two-source real proof adds a 7,147-byte prepared dossier. Source
rollback uses commit 283ad37 and retained append-only records, with no copied DB.

The production store exceeded the global 4,000-evidence overview. New-work checks
now traverse exact dependencies and saved same-native-identity observations, capped
at 1,024 metadata rows and 4 MiB. They do not raise the global overview cap. Exact
review/detail and admission share causes and review digests; descendant discovery
separately reports global coverage. Missing, oversized or corrected dependencies
still prevent an unsupported clean-state claim. No schema or native store changes.

Real research `research:ddbb188fb8b487dffaa1c929` accepted two documentation passes.
Dossier `record:ff04c9341b21c26348b9857b` edition 1 was acknowledged through
`knowledge:4ec31f15fd586be37e815520`, with exact owner article/FTS checks. The question
was whether persistent PhotoKit change history can replace known-ID sweeps. The
recommendation retains reconciliation and separates discovery from backup/index
completion. Two Apple sources share one publisher; no independent corroboration
or PhotoKit host experiment is claimed. Native adapter implementation remains open.
The 600 seconds are reserved admission windows, not measured total research time;
source browsing preceded claim submission. No paid execution or paused worker ran.


Verification: 407 full app tests passed in 18.575 seconds with owned process
baseline restored. Browser fixture completed citation → finding → dossier → exact
source detail; UI-created output matched API/CLI/domain reads. At 390px the page
had no horizontal overflow and the detail measured 356px. No console errors.
The temporary server exited and its fixture root was removed. See
`outputs/hapa-dreamer/external-research-{app-tests,ui-acceptance,acceptance}.json`
at the workspace parent. Browser proof is synthetic; the separately acknowledged
PhotoKit dossier uses real public sources.
