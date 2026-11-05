# Evidence dimensions and review overlays

Ecosystem Truth uses the same projection through UI, authenticated API and CLI.
The adoption map preserves Repository Observatory observations, Productivity
Metrics definitions, Honest Discovery's contract and selected native owner
views. Quest Keeper assessment and Graphify graph readers remain explicitly
unavailable. A readable Graphify board does not stand in for its graph.

`truth-sources`, `truth --query NAME`, and `truth-entity EVIDENCE_ID` correspond
to GET `/v1/dreamer/truth/sources`, `/truth` and `/truth/entity?evidence=…`.
Catalog pagination freezes a source-watermark fingerprint and refuses a changed
scope. The current selection contains 560 root observations; these are not 560
deduplicated, operating capabilities. July registry app counts, September map
rows and October roots use different denominators. No ecosystem completion
percentage is computed.

The entity key binds an exact native source and native ID. Same-name roots
remain separate and visibly unresolved. Cells independently describe declared
direction, inspected source, documentation, tests, deployment, runtime, work
and acceptance. Structural scores stay structural; missing probes, qualified
deployments and user acceptance remain unknown. Unknown dimensions have no
invented observation time. Original observation and Dreamer's read time are
separate. No universal freshness threshold or continuous monitoring is claimed.

An explicit review uses `save-record` / POST `/v1/dreamer/records`, kind
`truth_review`. Its body binds `entity_id`, `evidence_id`, `dimension`, one of
`challenge` / `proposed_correction` / `context`, `text`, `reason` and declared
`author`. The selected observation must be among `source_refs`. Reviews remain
Dreamer overlays, not native corrections, authenticated author identity or
human acceptance. Contradictory reviews stay side by side. A changed source
marks earlier reviews as requiring applicability review. Editing retains an
exact target and previous editions; record kinds cannot change under one ID.

The detail view offers original observation editions and current attributed
reviews together, without rewriting earlier evidence. Restrictions propagate
through the existing cited-record rules. Current native Library restrictions
also apply to other records that cite Library evidence. Cross-owner correction
delivery, impact propagation into graphs/context and general withdrawal/restore
qualification remain open.

Working set: at most 4,000 retained capability observations inspected in the
local control store, at most 50 returned roots per request, 50 observation
editions and 50 current reviews per entity. Oversized retained scopes refuse;
there is no automatic deletion. No new table, owner process, network service,
model, raw corpus or media copy is introduced. The existing aggregate private
store ceiling still governs explicit review writes.

## Incremental maintenance and comparison — November 5

An entity now opens **As observed then → current corrected view**. It compares
its selected historical cells with the latest *published* source membership,
then shows exact-dimension correction proposals and challenges alongside them.
Earlier reviews that target another observation require applicability review;
no later timestamp silently wins a dispute. Follow each review to its immutable
edition and supporting citations. Unpublished refresh batches and inaccessible
current observations cannot become the current projection.

**Check this source for changes** uses the existing explicit refresh action for
one registered source. Source metadata distinguishes last check, last good read,
content-change observation and stale-since times. Unknown legacy change times
stay unknown. A failed read retains the last good snapshot, its original dates
and watermark; a source that has never succeeded remains unavailable even after
repeated failures. Recovery clears stale state without pretending unchanged
content changed. Unprobed runtime has no observation timestamp.

Refresh success and failure append existing-store receipts with old/new
watermarks, change status and check time. Exact request replay preserves the
saved outcome; unchanged evidence is reused. The entity exposes the latest 50
source receipts, explicitly labeled as bounded history. Stale age measures time
since the recorded failure, not the unknown instant an owner became unavailable.
These are finite checks, not a polling schedule or a new native audit.

UI, existing `truth-entity` CLI and `/v1/dreamer/truth/entity` share the added
`maintenance`, `comparison`, `current_observation` and `refresh_receipts` fields.
Original cells and reviews remain available. Dreamer corrections remain local
attributed proposals until owner adoption; there is no fabricated overall score.
Existing lineage readers retain affected authored outputs and source changes.

Qualification: 301 full-suite cases passed in 12.078s, followed by nine focused
Truth cases after the final unavailable-source/unprobed-time refinements. Tests
cover changed intentions, competing proposals, old/current dates, failed and
recovered reads, idempotence, unpublished membership and restricted current data.
The real Graphify example preserves the October 21 Observatory revision and
links a correction to the separately cited November 4 source assessment.
UI/API/CLI/domain agree. A real unchanged-source refresh retains the old source
time and unknown legacy change time. Native audit bytes remain unchanged.
Keyboard correction → supporting assessment and 390px layout passed; no sampled
browser warnings/errors. This does not claim fresh fleet runtime qualification.

Storage/process scope: existing 128 MiB aggregate control ceiling, same SQLite
transaction/event store and reader limits; no new table, worker, scheduler,
media payload or native write. This qualification adds one small local review
and refresh receipt (under 100 KiB combined), reuses source evidence, and retains
Git/immutable records for existing continuity. No restoration run or new backup
copy was performed. Private proof: parent workspace
`outputs/hapa-dreamer/truth-maintenance-acceptance.json` and comparison screenshots.
