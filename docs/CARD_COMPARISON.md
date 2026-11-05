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
