# Frozen Card run comparison

Delivered comparison preparation, inspection and attributed review through the
existing Dreamer run/record spine. Full Card execution and the application remain
in progress. Reuse this route; do not build another queue, artwork store or
telemetry framework.

## User journey

Cards → open a saved illustration run → Prepare another model comparison.
Choose the planned model/settings and the exact Cards to include. The default
retains the parent's frozen designs and prompts. Save opens a comparison with
model/settings changes, omitted/added identities, design/prompt changes, separate
queue states, dated owner output receipts and explicit unknown monetary cost.
Each Card links to its exact six-field design and sources; each run links to its
independent execution history. A child run also exposes Compare with parent.

Choose Explicit branch using a saved set to change designs/prompts. A reason is
required. Same Card IDs align across revised editions; unrelated IDs remain
added/omitted rather than being presented as the same Card. A subset rerun keeps
that subset by default. Reintroducing an omitted member requires an explicit
set branch. Saving any comparison prepares work; it does not execute a model.

Record comparison review saves the reviewer, reason, preferred run or undecided
state, exact manifest digests and the output receipts being assessed. Later
owner observations do not rewrite that decision. The view marks an older review
when current receipts differ. Preference is an attributed judgment, separate
from native custody, publication, canon, execution authority and human acceptance.

## Contract and parity

- `prepare-card-run FILE --request-key KEY` and POST
  `/v1/dreamer/card-runs/prepare`: existing payload plus optional `parent_run`,
  `member_ids` and `branch_reason`. Preserve exact set/design editions and prompt
  text/digests; save parent digest and explicit differences. All mutations use
  the existing atomic request/event journal.
- `compare-card-runs LEFT RIGHT [--after OFFSET]` and GET
  `/v1/dreamer/card-runs/compare?left=LEFT&right=RIGHT&after=OFFSET`:
  `hapa.dreamer.card-comparison.v1`, two Card identities/page, stable union of
  left then added right identities. Comparison digest covers both complete
  frozen runs and dated queue receipts, independent of page selection.
- `review-card-comparison FILE --request-key KEY [--dry-run]` and POST
  `/v1/dreamer/card-runs/review`: `left_run`, `right_run`, `comparison_digest`,
  `author`, `reason`, nullable `preferred_run`. Typed
  `hapa.dreamer.card-comparison-review.v1` records retain output commitments and
  source-linked frozen set references. A stale digest refuses a new review;
  replay of the same request key returns the prior saved response. Generic
  record writes cannot forge this review kind.

The shared implementation is `dreamer/comparison.py`, existing
`prepare_card_run`, and `web/comparison.js`. Authentication, recursive source
access and UI loading/error handling reuse the existing app contracts. No new
schema migration, provider adapter or owner control is introduced.

## Artwork and history

Only a run's own dated `owner_receipt` can supply its comparison artwork. The
native reader must match native Card identity, image digest and exact Dreamer
design ID/edition/digest. Otherwise display a visible reconciliation message.
Without a receipt, show no artwork. Never borrow the original imported Card's
image to fill an unexecuted new run. Two Cards/page admits at most four lazy
images, within the existing six-image gallery boundary. Reuse [ARTWORK](ARTWORK.md)
for authenticated external-object reads and its bounded process/cleanup contract.

Accepted native assets stay in their owner's store. Comparisons retain references
and review commitments; they neither replace assets nor revise prior run history.
Native receipt claims remain owner-reported. An absent monetary receipt is
unknown cost, not zero cost. Planned model names are unprobed declarations.

## Bounds and verification

No new process path or persistent media. Existing control allocation remains
128 MiB aggregate with 8 MiB reserve. Each frozen manifest is at most 256 KiB;
review body at most 240 KiB; up to 128 exact set members; reviews returned are
bounded to the 20 latest record heads for that ordered pair. An oversized review
refuses with an explicit smaller-subset route. The existing store transaction
rolls back partial saves; retained revisions and owner assets are reused.

Source checks: 195 Python application tests passed in 7.007 seconds. Five
comparison cases cover two Cards across two fixture model outputs, subsets,
explicit prompt branches, attributed receipt preservation and stale rejection,
CLI parity, withdrawal and two precommit interruptions. HTTP acceptance covers
authentication, preparation, comparison and review; its initial missing-evidence
fixture was corrected without relaxing application validation. Seven in-process
JavaScript checks prove exact artwork association and reject changed Card, image,
design identity, edition, digest or absent receipts. JavaScript syntax passed.

Real browser: the existing Source Lantern and Sixfold Lens set was prepared as
an alternate planned model/seed run. Both frozen prompts were retained, the diff
showed zero design changes, both run histories remained available, and an
undecided review was saved with no visual-quality claim. Both actual runs have
no generated artwork. The two-model output proof is synthetic; existing saved
native artwork display was qualified separately in ARTWORK.md. At 390px the page
and scroll width were 390, dialog 356; controls stack without horizontal overflow.

DRM-41's comparison behavior is delivered and fixture-qualified; its DRM-40
execution dependency remains open. Native execution/custody qualification,
full batch controls and remaining dashboard scope are not completed by this
comparison. No provider request, spend, native write, restoration or paused-worker
resumption occurred. Continue with the remaining connected execution/cycle path.

## Connected browser acceptance — November 5

The two-Card/two-model journey is now browser-qualified with four distinct,
preserved synthetic PNG outputs. The browser created the child model run from
the original frozen pair. Before child receipts existed, its side correctly
showed no artwork. The isolated fixture then supplied two dated child receipts
through the existing `card_owner.accept_report`; no provider ran. Both original
receipts and the original manifest remained byte-equivalent after the browser
saved its attributed preference. All four authenticated image responses matched
their separate hashes. Comparison API, CLI and domain readback agree exactly.

The journey exposed a navigation gap: opening a design, source or history lost
the comparison. Optional return callbacks now preserve the comparison pair and
page through six-field design → supporting evidence → design → comparison,
native artwork receipt and run history. Review cancellation/saving preserves the
page too. **Refresh comparison outputs** re-reads receipts without starting work.
Existing gallery return behavior is retained; this is no new queue or reader.

Browser checks covered A–F/source, both model receipts, the original history,
four loaded images, keyboard activation, review readback and a390px viewport
(body/scroll390; dialog/scroll343; single-column model panels). Sampled console
had no warnings/errors.357 full application tests passed in15.247s; the existing
seven JavaScript artwork-association checks and changed-script syntax checks
passed. No broad test rerun is needed unless a later change warrants it.

Reproducible isolated harness: `tests/comparison_browser_fixture.py --manifest
/private/tmp/dreamer-comparison-browser.json`; open its printed loopback URL,
prepare exactly one child named `fixture-model-cyan`, then run the same harness
with `--outputs`. Reopen/refresh the comparison and save one review preferring
cyan; `--check` verifies exact parent preservation, four image digests, review,
API/CLI parity and event-chain integrity. Use the qualified Python from README.
Its profile configuration, native receipts and image byte resolver are synthetic;
real descriptor/revision/hash checks and UI/API/domain code remain in use. It
does not qualify paid generation, real custody or real external-drive failure.
This file-based server owns no children/threads, expires after1800seconds and
closes its server and temporary root on exit. The actual working set was below
1MiB, within the declared16MiB aggregate fixture ceiling. No user media was copied.

Evidence: `../outputs/hapa-dreamer/comparison-browser-acceptance.json`,
`comparison-browser-outputs.png`, `comparison-browser-pair.png` and
`comparison-browser-narrow.png`. DRM-41's connected comparison acceptance is
qualified for its explicitly allowed fixture boundary. This proof does not close
the complete six dashboard journeys.

### Acceptance and dependency correction

DRM-41 is now Done with its original three acceptance criteria unchanged.
Its prerequisite list now names the completed six-field contract (DRM-39) and
durable run spine (DRM-25). The previous whole-task DRM-40 dependency blocked
acceptance of a comparison that explicitly allows fixture outputs on unrelated
native write/storage qualification. No readiness waiver was used.

Native queue execution (DRM-40), aggregate storage enforcement (DRM-26) and real
owner delivery (DRM-49) remain open. The complete cycle (DRM-29) still depends
transitively on DRM-26 and DRM-40; this was checked against the actual native
board graph after the change. Existing native limits for Hell Week external
objects, controls, backups and previews are reusable. Qualification of shared
registration stores/outbox remains separate; this does not claim fleet-wide
quota enforcement or authorize a generation/resumption.

Native event/readback evidence: `../outputs/hapa-dreamer/comparison-board-acceptance.json`.
The outcome is a completed comparison feature with a declared fixture boundary,
not a reduced definition of application completion.

## Real Turn/Library/media comparison — November 5

The saved set **Source witnesses · Turn, Library and media** combines the existing
Frame Witness and Source Lantern designs, preserving their exact first editions,
source citations and originating Lore. Baseline `art:6f25979439c84669ee4b1904` and
child `art:a38790a5f801f42c801b3c34` freeze the same two prompts under different
planned model labels. Availability is unprobed; neither run has artwork or a
provider receipt. The earlier four-image synthetic comparison remains the output
qualification and is not relabeled as these real Cards' generated artwork.

Cards → latest Source witnesses run → Compare with parent → Read exact six-field
design now follows originating Lore and returns to the same Card/comparison.
Older designs' explicit co-production Narrative references are visible too.
Pinned set members use the same return mechanism. Returning from Lore restores
the departing Card's scroll and keyboard focus, without editing any saved edition.

The real browser followed Frame Witness → Lore → exact media citation → Lore →
Card → comparison, then Source Lantern → co-produced Narrative → Card → comparison.
Both sides retained identical designs/prompts and four explicit no-artwork states.
Changed-script syntax and the existing navigation behavior check passed. The
served script matched source; the only three new application events were one
saved set and two prepared runs. Read-only navigation appended none. No full
suite repeated for this scoped navigation repair.

Evidence: `cross-source-comparison.json` and `cross-source-browser-acceptance.json`
in the workspace's `outputs/hapa-dreamer/`. An initial readback compared live
elapsed telemetry as if immutable; reconciliation checked durable fields without
replaying mutations. A readback event-name typo was corrected without repeating
application actions. See [dashboard qualification](DASHBOARD_ACCEPTANCE.md) for
the six-journey evidence boundary and remaining release work.
