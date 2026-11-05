# Native Hell Week designs → reviewed Dreamer Cards

Contract `hapa.dreamer.thor-six-fields.v1` · November 4, 2026.
Owned: Dreamer review records, editions and queue. Integrated: Builder's saved
Hell Week v1/v2 structured output. Native source, artwork and custody remain
Builder-owned. This adapter reads existing output; it never runs Thor or an
image model. The separate [Builder handoff](CARD_OWNER.md) is already delivered.

## Connected workflow

Cards → Browse native Hell Week designs → choose run/design → Pin for six-field
review → complete fields → Save reviewed design → Create Card set → Prepare
illustration run. Original native output and the review decision remain linked
from the final design. Previously imported Dreamer designs link back to their
original exact edition, avoiding a second candidate for the same forward import.

| Dreamer field | Native starting point | Review requirement |
| --- | --- | --- |
| A Name | title | Nonempty name |
| B Description | summary | Nonempty description |
| C Flavor text | explicit flavor_text only | Author explicitly; native Lore stays separate |
| D Abilities | skills names and effect/description | Complete purpose, trigger, effect, limits and implementation status for every ability |
| E Parameters | explicit native parameters | Typed values, domain, constraints and purpose; explicit reason if none apply |
| F Image prompt | image_prompt, unchanged by the adapter | Nonempty prompt; edits remain an attributed reviewed edition |

Native facts, desires, uncertainties, Lore, quotations, unverified quotations,
validation warnings, visual thesis and unknown structured fields survive intact.
They are native model output, not independently verified facts. Source spans,
source/plan commitments, run/Card identities and selected model configuration
are retained. A native feedback or skill proposal is not an executable capability.
Removing all native skills requires a review explanation.

A pinned candidate cannot enter a Card set. The typed review route creates the
validated `card_design` used by existing sets and queues. Its provenance references
one retained native evidence capsule; each subsequent review does not duplicate
that capsule. Native output changes require a new candidate; prior candidate and
review editions stay readable. Artwork-only state changes do not manufacture a
new design revision. Generic record edits cannot strip this provenance contract.
Review is attributed design adaptation, not human acceptance, canon, artwork or
Card-origin custody. Queue execution states retain the existing queue contract.

## UI / API / CLI

Authenticated GET `/v1/dreamer/native-cards/runs`, `/designs?run_id=…&after=0`,
`/design?run_id=…&ordinal=0`; POST `/pin` and `/review` under that same prefix.
CLI `native-card-runs [--after ID]`, `native-card-designs RUN [--after N]`,
`native-card-design RUN ORDINAL`, `native-card-pin FILE --request-key KEY`,
`native-card-review FILE --request-key KEY`. Mutations also support `--dry-run`.
Pin input: run_id, ordinal, exact observed revision, author. Review input:
candidate_id, candidate_revision, expected_revision (0 for first design), author,
reason, six-field design, optional omitted_skills_reason. UI uses these routes.

The exact additive local configuration migration is
`python3 -B scripts/configure_local.py --add-builder-cards`. It refuses unrelated
configuration changes. One registered source identifies Builder's controls and
external storage configuration. No arbitrary path or provider argument is accepted.

## Bounds, durability and evidence

No new process/thread/worker, scheduler, native write or schema migration. Catalog
inspects at most 1,000 control-directory names, returns 25 runs/page, and explicitly
refuses a larger directory. Designs page in groups of 12. V1 reads each run/source
file once per page (16 MiB ceiling each), rather than rereading for every Card.
V2 reads selected ≤256 KiB Card metadata from the registered external store;
missing storage produces an explicit unavailable result, with no local fallback.
The configured canonical path and store marker are checked. This is saved metadata
inspection, not fresh OS volume attestation or an artwork resolver.

One pinned structured output plus provenance is capped at 128 KiB without field
truncation. Original source documents, raw provider response bytes and media stay
with their owners; the adapter preserves the decoded structured native design,
not a claimed byte-identical copy of the provider transport. Whole source files
are hash-referenced. Dreamer's existing 128 MiB aggregate control-store cap and
8 MiB reserve cover database, journal and controls. At qualification the local
footprint was 11,739,136 bytes. No media copy or independent backup was created.

Review uses the existing atomic record/event transaction, optimistic editions
and idempotency keys. Repeated pinning reuses the exact candidate; previously
accepted output stays immutable. Explicit pin/review checks the current native
design revision. Reading pinned history does not rescan the native corpus.
The original structured capsule can be expanded through the evidence reader.

Verification: 166 non-HTTP tests and 17 HTTP tests passed, then the added reuse
regression passed with all eight native-adapter tests. The ordinary HTTP setup
could not bind its local test port; a separately authorized bounded run passed.
The existing single owned test child was reaped. Cases cover zero/multiple output,
missing fields, invalid typed parameters, preserved unknown fields/source spans,
changed output, atomic failure, exact-edition reuse, missing external storage,
oversize refusal, provenance protection and design → set → queue integration.

Real UI qualification selected Whispers of the Heart from the existing 85-design
Italian run, retained its warnings and original prompt, completed two proposed
abilities with explicit non-executable limits and authored flavor text, then
saved a set and illustration run with model undecided. Native source was unchanged.
Candidate `record:8a38a2772a7958765e03c7db` → design
`record:92148edf1018869d3c90c42f/r1` → set
`record:5af0c955be9ee7fdfc140c32/r1` → run `art:52daed54a1dde196dbd61372`.
Receipt/screenshot: sibling `outputs/hapa-dreamer/native-card-delivery-receipt.json`
and `native-card-queue.png`. No paid model call or native write occurred.

## Future-context pickup

DRM-39's adaptation gap is delivered; reuse this workflow and CARD_OWNER.md.
Do not rebuild the review/visibility/queue layers or repeat their acceptance notes.
Keep the full 0–11 app goal. Read the current handoff for the next unfinished user
journey; qualify native artwork/custody and remaining cycle/dashboard behavior
within current owner controls. Restoration is outside the current sequence.
Only report a new outcome when a user-visible workflow advances.
