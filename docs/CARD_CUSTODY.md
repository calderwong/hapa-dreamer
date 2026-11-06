# Reviewed design → native Card origin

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
This read uploads nothing. Native staging/sending is not yet exposed by Dreamer;
finishing that writer journey remains open under DRM08/40.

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
