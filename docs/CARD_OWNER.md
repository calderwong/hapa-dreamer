# Reviewed Card designs → Builder → Dreamer queue

Status: first-pass integration. Dreamer owns reviewed designs, exact sets,
comparison runs and dated readback. Builder owns the existing Hell Week artwork
engine, external originals, Item registration and Card custody. Native paid
execution and artistic/human acceptance remain separate from design intake.

From Cards, inspect an illustration run and choose **Prepare Builder handoff**.
Select quality and attribution. This freezes all six design fields, source
editions, exact image prompts, model and settings. Inspect the packet, then
**Check Builder progress & receipts**. When the native run does not yet exist,
**Import reviewed designs into Builder** saves it without provider calls.
Check again to acknowledge every design. The native Hell Week workflow handles
explicit artwork execution. Later checks project saved image digests and
registration receipts into the same Dreamer queue, with observation dates.

This route requires an explicit model identifier, exactly 1024×1536 dimensions,
and no seed or unsupported settings. Prepare another model comparison to change
these choices; previous attempts and artifacts remain attached to their original
run. The route currently has no Avatar-reference import. Unsupported inputs
refuse instead of changing the reviewed design or dropping settings.

## Shared interfaces and native contract

- API: explicit POST `/v1/dreamer/card-owner/prepare` and `/advance`.
- CLI: `card-owner-prepare FILE --request-key KEY` and
  `card-owner-advance FILE --request-key KEY`; `--dry-run` describes effects
  without dispatch. Shared run/queue readers expose saved outcomes.
- Prepare: `{illustration_run, author, quality}`. Advance:
  `{run_id, action: "check" | "apply"}`.
- Native owner: `cli/hell-week-designs.cjs`, documented in Builder’s
  `docs/REVIEWED_DESIGN_IMPORT.md`. Its constructor refuses credential reads,
  provider fetches and Card registration; it can only prepare designs/read state.
- Packet `hapa.dreamer.builder-designs.v1`: 1–128 designs, at most 512 KiB.
  Each exact encoded record is verified by its original SHA-256, avoiding
  cross-language number/canonicalization changes. Raw UTF-8 prompt SHA-256 is
  separate from Dreamer’s JSON-string digest. No new discovery quota is imposed.

Ignored `data/card-owner.json` pins the resolved native source modules, Node
identity, existing Builder profile identity and registered storage configuration.
A changed route requires explicit configuration reconciliation. No arbitrary
shell, user-provided program or general URL dispatcher exists.

## Existing journal and process bounds

The shared owner-delivery journal stores intent before dispatch. One handoff per
illustration run retains three import attempts and twelve checks within its
original 24-hour write deadline. An uncertain write requires a new readback;
replaying its request key never repeats dispatch. A fresh check is required
before importing. Acknowledged means exact design intake readback, not artwork
completion, custody proof, canon or publication.

One owned Node child per action; maximum concurrent children one at the Dreamer
boundary. Native storage identity may add one sequential `diskutil` descendant,
maximum depth two. Arguments and environment are explicit (PATH, actual HOME,
role only); parent execution flags/loaders are not inherited. A worker cannot
become an orchestrator. No shell, worker pool or schedule. The child window is
60 seconds, cleanup has two two-second waits, and the saved lease is75 seconds.
The entire owned process group is terminated/reaped on interruption; no automatic
retry. Native import uses45 seconds with15 seconds reserved before admitting the
next Card and saves each cursor. Complete designs and artwork stay reusable.

Local packet/control metadata shares Dreamer’s128 MiB aggregate cap and8 MiB
commit reserve, with2 MiB admission headroom. No images or original conversations
are copied. Builder’s existing registered external store owns raw imports and
artwork; unavailable external storage never falls back to SSD media. At most
128 small design units are admitted, total input512 KiB; native per-unit cursor
preserves work when the lease yields. Full-corpus/model-rate forecasts are not
inferred from these small metadata fixtures. No restoration work is included.

## Qualification

The native source tests cover exact six-field import, no rediscovery, exact prompt
use, a second-model run, two import interruptions, pause preservation, two
image-before-registration interruptions, uncertain paid outcomes, missing storage
and raw lineage through the real Item normalizer. All provider calls there are
synthetic. Dreamer tests cover real native packet validation, journal replay,
readback→queue mapping, changed bytes/config, source withdrawal, two lost
acknowledgements and explicit child options/cleanup.

Whole-app tests, live UI evidence and native import status are recorded in the
current delivery receipt; a source test does not establish live external media,
paid generation or human acceptance. Existing Builder broad Echo/Director
failures remain separately documented by that owner. No clean fleet release or
fully completed Dreamer application is claimed.

Reuse/Lesson candidate: carry a reviewed artifact into its owner’s existing
execution stage. Regenerating a new design from its original source would lose
the very decision the user reviewed. This extends the delivered Lore→Cards→set
workflow and reuses delivery.py; it does not rebuild visibility or restoration.

## Live qualification — November 4

Builder source4731c81 and Dreamer sourcefcb2238 passed30 native focused checks
and175 Dreamer tests. The browser saved a comparison over the existing Sixfold
Lens and Source Lantern, prepared a6,320-byte packet, imported both through the
real owner and acknowledged exact readback. Queue rows now say owner design ready.
Native runhw-316d03cd-3654-8c3c-a719-77629a34e352 is designed with zero artwork,
zero registrations and zero paid attempts. The original undecided-model run
and prior design editions remain unchanged. Model availability is unprobed.

The first import’s10-second drive probe timed out. No design write occurred.
Inspection found no surviving child; direct and identical-environment read-only
probes then verified the expected mounted external volume in0.23 seconds. After
reconciliation, one explicit import succeeded in about2 seconds. Its readback
succeeded; consumed attempts were retained (2 imports,3 checks). The transient
probe cause is unresolved; no timeout, pause, quota or storage-identity rule was
relaxed. The test suite initially exposed cross-test fixture contamination in
HTTP discovery; each HTTP case now gets an empty logical fixture while reusing
one owned server, and all175 checks pass. No assertion was weakened.

Selected batches and cooperative native pause/check now extend this same handoff;
see [Card controls](CARD_CONTROLS.md). Import acknowledgement stays distinct from
a pause flag, worker liveness and paid execution.

## Native identity before artwork — November 5

Imported exact designs now offer a separate **Check/Create native Card origin**
action through Builder's custody API. Queue identity and the root receipt can be
verified without artwork or Items registration. See [Card custody](CARD_CUSTODY.md)
for its finite journal, exact semantic binding, live qualification and remaining
publication/acknowledgement boundary. Existing import and artwork receipts retain
their meanings.

## Browse the saved Card queue — November 5

Cards now opens its queue before the design catalog. Search a Card name or its
saved image prompt; filter exact queue state, model, illustration run and set;
sort by last change, earliest queued, name or state. Continue through bounded
pages instead of silently stopping at the newest 200 items. Open a six-field
design, frozen prompt/run history, Builder receipt or native origin from each row.
The underlying identities, prompt editions and owner journals are unchanged.

UI, authenticated `GET /v1/dreamer/queue` and CLI `queue` share one read-only
reader. Parameters: `q`, `state`, `model`, `run`, `set_id`, `sort` (`updated`,
`queued`, `name`, `state`), `after`, `limit` (1–40), `watermark`. CLI uses
`--set-id`; other parameter names have matching flags. Continuation requires the
returned watermark and unchanged filters. A receipt, source access or local
evidence/review change requires refresh; existing displayed rows remain dated
results if that refresh fails. No read starts providers or resumes native work.

Queued date means frozen illustration-run creation, not source age or execution
time. Updated date means latest queue state/receipt update. Restricted/unavailable
designs retain operational rows and reasons, while private names/prompts/model
facets cannot match or leak through the reader. Missing dates sort last; equal
values use exact queue ID order. Counts distinguish matching from all saved items.

The read admits at most 10,000 queue rows / 8 MiB / five seconds and returns at
most 1 MiB per page. Exceeding scope refuses explicitly; it does not invent complete
coverage. It reuses the existing record-access cache and lineage attachment;
there is no new queue store, background worker or native delivery mechanism.

Qualification: six new queue scenarios plus six affected domain/access/lineage/
custody/HTTP checks passed. The synthetic 205-row case reaches every identity once;
source withdrawal prevents prompt matching; receipt/filter changes reject stale
continuations; reads preserve event history. Full-suite baseline is reused.
Live browser and process/data evidence belongs in `card-queue-live.json`; native
Card outbox staging and acknowledgement remain separate unfinished work.

### Frozen metadata and queue dates

Expand **Concept, source, Lore, review & queued dates** for exact filters over
`concept_id`, `card_type` and `review_state` declared on the frozen design, source
collections, and Lore entry editions. Missing declarations are **Not recorded**
(`__unknown__` in API/CLI); they are never inferred from Card prose or successful
owner import. The original design's Lore and the selected frozen set's occurrence
both participate, so reusing a concept does not lose its later Lore connection.
Later design revisions do not change a queued edition's metadata. An explicit
attributed queue review now takes precedence for the review filter; the original
design declaration remains intact. See [queue decisions](CARD_CONTROLS.md#exact-queue-decisions-and-admission--november-5)
for independent review/admission states, exact batch selection and history.

Additional API parameters: `concept`, `card_type`, `source`, `lore`, `review`,
`queued_from`, `queued_to`; CLI uses corresponding hyphenated flags. Lore filters
use `record-id@revision`; the UI presents the title and edition. Date bounds are
inclusive `YYYY-MM-DD` UTC days of illustration-run creation; unknown dates never
match a date range. Source and Lore labels come only from permitted exact records.
Withdrawal hides their facets and prevents matching while preserving the visible
operational row. The same existing read budget includes fetched record metadata.

Nine queue cases and six other affected cases passed (15 distinct), covering
frozen versus later review declarations, reused Lore occurrences, withdrawal,
UTC day conversion and unknown dates, plus existing paging/lineage/auth parity.
The unchanged 422-case baseline is reused. This adds discovery controls; native
publication and the complete queue-control/release journeys remain separate.
Live concept/source/Lore/review filtering agrees between API and domain reader;
the browser finds the three saved Sixfold Lens occurrences through concept/Lore/
review controls and keyboard submission. At 390px, page and scroll width remain
390px and all new inputs are 311px wide. The 18 queue rows and 656-event history
remain unchanged. See `card-queue-metadata-live.json` in the parent output folder.
