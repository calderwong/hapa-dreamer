# Reviewed design → native Card origin

## Current publication authorization

An expired import handoff remains expired. The native-origin panel now supports
an **explicit separate publication authorization** for one exact design and one
action (`stage` or `send`). Record the current actor, reason/owner-boundary evidence
and a zoned deadline between90seconds and24hours ahead. This records local authority;
it performs no native operation. The registered owner must independently permit
that action. Registration, source access, queue admission and reconciliation still
apply. Neither this form nor a historical receipt grants authority to an agent.

UI/API/CLI share `card-owner-custody` and POST `/card-owner/custody` with action
`authorize_publication`, `run_id`, exact `source`, `publication_action`, `actor`,
`reason` and `deadline`. `revoke_publication` adds the exact `authorization_id`,
actor and reason. The UI shows the complete saved authorization history.

Each authorization admits one attempt. There are at most8 authorizations per design;
the existing3 lifetime attempts per publication action and12 custody checks never
reset. The original manifest, deadline, native workshop, design/prompt and origin
stay unchanged. A new scope cannot replace an unconsumed current scope: revoke it
first. Revocation or expiry cannot fall back to the original allowance. A fresh
origin check and at least the existing75second lease reserve are required before
dispatch. Consumption commits with the existing durable intent; uncertain work
must reconcile the same event before any further authorized action.

Four targeted authorization cases qualify separate expiry, idempotency, queue/source
selection, owner drift, revocation, deadline reserve, lifetime caps and two lost
results across reopening. Ten affected existing publication/custody cases passed.
No new process path: the existing one-child60second helper and cleanup remain.
At most8 bounded metadata receipts per design use the existing128MiB aggregate
Dreamer store guard. No source/media copies or native mutation are part of granting
or revoking. This is source qualification; live staging remains unperformed.

Scope correction: ING06 and Hapa's Universal Card Plane require a native immutable
outbox commitment for a durable Card. That remains a real missing live outcome.
Actual Overwind acknowledgement is a separately tracked operation; it must not be
invented or forced by uploading unrelated events. The original expired handoff and
the owner's explicit pre-change requirement still hold the selected live staging.

The dated sections below preserve their original scope and evidence.

Dreamer explicitly creates one native Builder Card origin before artwork. Open a
Builder handoff, import and acknowledge the reviewed designs, then choose a design
→ **Check native Card origin** → **Create native Card origin**. The exact design,
prompt and set stay frozen. The queue links the verified native core receipt.

The shared action is POST `/v1/dreamer/card-owner/custody` or CLI
`card-owner-custody FILE --request-key KEY`, with
`{run_id, source: {id, revision, digest}, action: "check" | "create"}`.
Private `data/card-custody.json` registers the exact loopback API and hashes of
Builder's custody service and domain module. Existing owner/executable/profile/
storage registrations remain binding. No alternate native database writer exists.

Builder's supported `/api/cards/custody/ensure` owns Hypercore birth. Creation reads
the exact saved native design through its existing external resolver. Checking an
existing origin uses the frozen packet and local import commitment, then verifies
the core through `/api/cards/custody?cardId=…`. Native identity is the same ID later
artwork registration uses. The compact origin snapshot commits to the exact source
revision/digest and attribution; full six-field content stays in the native design
record. A pre-existing origin with different semantics is a conflict, never silently
adopted or overwritten. The returned record digest is recomputed from the expected
snapshot and returned origin identity, then compared with a separate native read.

Origin verification is distinct from artwork, Items registration, outbox delivery,
Overwind acknowledgement, mint, publication and canon. Check now reads the exact
native outbox through a read-only connection after confirming its path with Builder.
It verifies the Card/core/source and immutable event commitments, then requires an
exact durable acknowledgement with a positive ledger cursor. Missing publication
is **not staged**; unavailable or mismatched evidence is not acknowledged. Earlier
unacknowledged origin events are counted, including the first blocking sequence.
This read uploads nothing. Explicit selected staging/sending now shares this
service, as described below. Live publication acceptance remains open under DRM08.

## Selected staging and delivery — November 5

The same UI/API/CLI action accepts `stage` and `send`. Both require a fresh
successful origin check, current source/queue admission, the original handoff
deadline or a separate current publication authorization described above, pinned
owner code and an enabled `card-publication.json` registration.
Each design retains at most three staging and three sending attempts. Intent
commits before dispatch; an interrupted action requires a new exact check.
Neither action resumes Hell Week or generates artwork. Existing origins, designs,
prompts, illustration plans and previous attempts retain their identities.

Stage verifies the exact native core against the frozen design and calls Builder's
`AvatarOverwindOrigin.stageCustodiedDesign` with private visibility and the saved
six-field design. It creates one native event without changing Items. Send freezes
the observed event ID/digest, checks them again in the child and calls only
`uploadExact`. Earlier unacknowledged events hold selected sending. The global
sync method is never called. A separate native outbox read verifies the resulting
event/core/source/digests and acknowledgement before the queue projects it.

The controls show registration holds even while disabled. Publication attempts
remain visible alongside custody attempts, including lost responses and exact
reconciliation. A successful action response means its readback was obtained;
only `publication.durableAcknowledgement` proves delivery. A pending or failed
transport does not become an acknowledgement.

`scripts/configure_card_publication.py` prepares the hash-pinned registration;
default actions are empty. `--apply` saves it without native writes. `--permit`
is for a separately established owner scope, not permission granted by the tool.
An existing differing registration refuses replacement; reconcile it explicitly
with its prior attempts rather than silently changing a frozen route. Current
live scope remains held by the existing native pre-change requirement and ordered
backlog. No restoration, backlog drain or API restart is a prerequisite for
completing this source integration.

Static process review: reuse Dreamer's one `card-custody` Node child, no new
children/workers or shell, no inherited Node options. Existing parent60s timeout,
75s lease and TERM2s/KILL2s cleanup apply. Stage/send use the frozen packet and
metadata-only core API; no external disk probe. API calls remain5s, selected
upload10s and32KiB response, with15s reserved after initial validation. One event
at most per action, three attempts per kind, no automatic retry. Existing native
and queue transactions preserve results; interrupted sends reconcile that same
event, never manufacture a replacement Card or sequence.

Working set remains Dreamer's128MiB aggregate admission; packets are reused,
event payload512KiB maximum, publication record256KiB, receipt32KiB. This adds no
media bytes or native quota retrofit. Tests use one disposable native outbox and
the existing synthetic custody fixture, under2MiB. Native live writes remain
disabled until its existing change boundary is qualified. Scope is one selected
design, not a backlog forecast. Prior live metadata checks took0.282–0.795s;
send timing is not yet measured live. The unchanged owner ordered-delivery tests
are reused; targeted integration checks cover the new caller and journal.

Qualification: three publication-journal cases and seven affected custody cases
pass, including the real native synthetic import/core/outbox fixture. The new
caller stages one private event, preserves two failed sends, acknowledges that
same event, and refuses changed event selection; already acknowledged delivery
sends nothing. Parent tests cover lost stage/send responses, required readback,
queue projection, pause, expired admission and the earlier-event hold. JavaScript
syntax checks pass. No unchanged broad suite was repeated.

The updated app is served at8824. Browser Cards → Inspect native Card origin
shows the actual Sixfold Lens receipt, disabled selected stage/send controls and
the explicit owner hold. Read-only current native inspection still reports
head2948 / acknowledged1513 /1435 earlier unacknowledged events, first1514;
the selected Card remains `not_staged`. Queue digest and699-event head stayed
unchanged through deployment and observation; no native attempt was consumed.
The first replacement launch encountered an occupied bind with no listener found;
after inspection and elapsed release time, the same launcher succeeded. No
native service was restarted. Evidence: `card-publication-integration.json`.
This is source/fixture integration and a served held-state UI, not live staging,
subscriber acknowledgement, human acceptance or DRM08 completion.

## Bounded execution and interruption

One explicit action owns one Node child through the existing delivery process
group, with allowlisted PATH/HOME/role and no inherited Node flags. The helper has
no fork, worker or provider path. The native external resolver may make its existing
one bounded disk identity probe; all descendants belong to the same group. Parent
timeout60s, TERM2s/KILL2s cleanup, saved lease75s. HTTP requests have5s timeouts,
32KiB streamed response bounds, no redirects/retries. Creation requires at least
15s of the helper's45s admission window for session/write/readback. One design per
action; never a128-Card network loop. Measured timing is recorded after qualification.

The existing immutable packet is reused; no additional media or full source copy.
Each selected Card has at most3 creation attempts and12 checks under the original
handoff deadline. Metadata/attempts/receipts use Dreamer's existing128MiB aggregate
guard and commit reserve. Native origin storage remains native-owned; this feature
does not claim to retrofit whole-owner quotas. Initial fixture scope is one native
origin, under2MiB temporary control/core storage, removed with the fixture. Live
qualification is bounded to the existing two-design workshop, no bulk migration.

Write intent commits before native dispatch. A lost result or interruption retains
the consumed attempt and blocks another creation until exact readback. A fresh
check, no older than60s, must observe absence before creation. Checks do not resume
the workshop or generate images. The owner ensure operation reuses an existing
matching core; unregistered partial native storage stays a visible owner failure.
Accepted origins are never deleted during cleanup. Source withdrawal and changed
lineage are checked before creation. No restoration project or backup duplication
is introduced by this action.

## Qualification — November 5, 2026

Live Sixfold Lens revision1 now has native origin
`hw-316d03cd-3654-8c3c-a719-77629a34e352-card-034196d8a6971ea958e6`,
root revision `created-ad76ecd5df74bb47`. Independent API readback verified the
record/core commitments and saved queue link. Browser Cards → Inspect native Card
origin shows the verified receipt, one creation attempt, and separate unverified
publication status. Native run/source/pause files and the original Dreamer manifest
were unchanged; no helper child remained. No artwork, provider spend or Items/outbox
write occurred. Source-applicability review retained the historical six-field
requirement: DRM39 status/evidence changed, its requirement did not.

The first native read failed in10.057s before creation. Its underlying reason was
not retained by the initial generic error handler; this was repaired, not asserted
as a proven drive diagnosis. The next exact read succeeded in0.795s, the fresh
pre-write read in0.468s, origin creation/readback in0.833s and independent readback
in0.511s. These are one-design measurements, not a full-queue throughput claim.
Native cold/outage paths retain the60s ceiling and consumed checks.

Six focused tests include real native import and Hypercore creation, two lost
responses, reuse of the same origin, semantic/digest conflicts, source/owner holds,
CLI parity and unchanged pause/no-provider state. The source suite had398 passing
checks plus two loopback permission failures; rerunning only the23 HTTP cases and
one responsiveness case with local-port permission passed:422 distinct cases in
all. No broad repeat was needed. Evidence: `../outputs/hapa-dreamer/`
`card-custody-live.json` and `card-custody-lineage.json`.

## Exact publication readback — November 5, 19:00

The live Sixfold Lens is not staged in the native outbox.1,435 earlier Builder
origin events await acknowledgement, starting at sequence1514; native head2948,
acknowledged head1513. Overwind is responsive. This is an origin-order dependency,
not permission to publish the unrelated backlog or create another origin namespace.
The browser shows this exact count/sequence beside the verified native Card origin.

An initial publication check hit the native external disk identity probe's10s
failure. The check path was corrected to use the origin's exact frozen source
commitment and native core, without accessing artwork storage. The real read then
finished in0.282s; native workshop controls and helper-process baseline remained
unchanged. Creation still verifies the external native design. Artwork is reported
as not inspected on a metadata-only check, not falsely missing or freshly verified.

Reader payload bounds are512KiB per exact event and32KiB per receipt, checked by
SQL byte lengths before materialization. Node SQLite uses readOnly; no replacement
store, migration, queue writer or upload is invoked. Pending/acknowledged fixtures
verify exact source binding, durable cursor, wrong-owner refusal and unchanged
native state. Six affected application cases pass; the earlier422-case source
result remains reused. Native selected-delivery primitives are separately qualified
by five focused tests in Builder commit3acc6db, with no live writer deployment.
