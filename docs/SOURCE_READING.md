# Exact source reading and native history

Dreamer expands only registered sources and exact saved evidence identities. File readers verify the saved source digest before returning more context. Board expansion may verify the exact saved append-only byte prefix after later events arrive; it never substitutes current task state for an old citation. Changed/replaced files refuse exact expansion while the saved bounded observation remains available. Registered paths cannot be supplied by the browser.

Text pages use Unicode code-point offsets, at most 12,000 characters per request. Document ceiling remains 1 MiB; JSON/board ceiling 16 MiB. Native SQL is query-only with the existing two-second bound. Full media is neither opened nor copied. Only the declared projection fields of media and audit JSON are exposed, avoiding unrelated control/configuration fields. All returned source text is inert display data.

Native Ledger messages retain source roles, actor/model uncertainty, source time, placement and branch context. A pinned passage is checked against the owner before expansion. Native reading editions and T/E units remain distinct from Dreamer authored Chapter/Book/Volume collections. Counts of indexed revisions, reading placements, Turn candidates and execution segments remain separate. Paging resolves `latest` once and carries the exact edition thereafter. Loading a view performs no capture, import, enrichment, model call or source write.

These readers use the existing private index; opening them does not renew completed/paused capture or enrichment. Explicit capture uses the qualified native route in [CAPTURE.md](CAPTURE.md), not the Turn Miner skill’s legacy blanket-import command. Source families outside the selected Ledger are explicit acquisition/adapter gaps, not zero-count proof of absence.

The coverage inventory joins the reviewed known-family route catalog to saved native statistics. It reports capture time/account completeness as unknown when the adapter has no corresponding receipt, preserves stale observations, and makes missing Dreamer readers visible. It never interprets a documented importer as a running or authorized capture process.

## Native Volume campaign

The registered `turns-library` adapter reads the existing owner campaign queue and its compact catalog. It reads at most 200 catalog entries/request with a two-second scan allowance, returns at most 20 entries and freezes the catalog watermark for pagination. Exact batch publications are bounded to 128 KiB, their result digests are verified, and frozen input packets are verified by SHA-256 with their native 100,000/120,000-byte ceilings. Only two explicitly registered packet directories are admitted. No copied catalog, raw media, model or native writer is created. Per-request packet reuse is transient; at most 200 bounded packets could be examined (24 MB upper input footprint), within the existing 256 MiB estimated parse envelope. This Volume adapter loads no semantic whole edition. The separate [semantic history reader](SEMANTIC_HISTORY.md) now projects bounded fields inside native SQLite.

The native withhold policy is required and re-read on every Library request and pinned-Volume use. A Volume citing a withheld interpretation is withheld from Dreamer derived views; individual Chapter readers preserve a placeholder for the protected interpretation and retain separately authorized original pointers. Pinned native Volume references recheck this policy and exact content before evidence, authored records, set members or model manifests are exposed. Missing policy or changed packet fails closed; no empty-policy fallback. Source membership counts deduplicate exact ordered message revisions and never count repeated models as independent evidence.

The native campaign library is distinct from semantic Chapter/Topic/Body/Library editions and from Dreamer Narrative Chapter/Book/Volume manifests. A campaign Chapter is an enriched T/E input. Original source review, format validity and human acceptance remain independent. No archived prompt, campaign deadline or author declaration authorizes new execution.


## Captured passage → Lore, Cards and handoff — November 5

From a native reading unit, open a message and pin its exact passage. **Prepare
Lore + Cards from this passage** opens the existing cycle editor with that source
and evidence selected, stage9 co-production, stage10 queue preparation, dashboard
and context actions. The same action is available on saved evidence details.
Selections survive evidence searches even when absent from the first100 results.
Review the scope before saving; this convenience action starts no native worker.
The existing API/CLI `cycle-prepare` contract uses the same `sources`, `source_refs`
and stage actions. No second mining or authoring store is introduced.

The native Ledger now selects each conversation’s current index-observed edition
before expanding its text, preserving the original ranking, policy and immutable
references. Its published November5 edition has209,482 indexed-message watermark,
264,077 selected placements,16,252 provisional Turns and19,186 execution segments
across6,910 conversations. The previous edition and its citations remain intact.
A measured full dry run completed in8.4s after earlier25s timeouts; cold header
scanning alone measured20.579s. Actual publication plus owner readback took48.716s
and added91,959,296 logical bytes of owner metadata. This is a workload observation,
not a guaranteed latency or benchmark speedup. No full source/media copy was made.

One complete new captured user passage was exercised through the live browser:
exact unit → message → pin → authored Lore and six-field Tide Gardener design →
frozen queue → completed local cycle and saved context. A captured auto-review
message was separately verified as an execution segment, not a human Turn.
Publication covers the selected corpus; this authored example covers one passage.
Unattended mining, full candidate-category coverage, remaining source acquisition,
Photos cultivation and live paid artwork qualification remain open.

The selected-evidence action **Mine candidates from this evidence** now carries
that passage into the same cycle with stage 0 mining before reviewed Lore/Card
co-production. See [MINING.md](MINING.md) for the delivered agent-assisted route.
The earlier unattended-mining limitation remains: this does not dispatch a model
or mine the corpus on page load.
