# Exact source reading and native history

Dreamer expands only registered sources and exact saved evidence identities. File readers verify the saved source digest before returning more context. Board expansion may verify the exact saved append-only byte prefix after later events arrive; it never substitutes current task state for an old citation. Changed/replaced files refuse exact expansion while the saved bounded observation remains available. Registered paths cannot be supplied by the browser.

Text pages use Unicode code-point offsets, at most 12,000 characters per request. Document ceiling remains 1 MiB; JSON/board ceiling 16 MiB. Native SQL is query-only with the existing two-second bound. Full media is neither opened nor copied. Only the declared projection fields of media and audit JSON are exposed, avoiding unrelated control/configuration fields. All returned source text is inert display data.

Native Ledger messages retain source roles, actor/model uncertainty, source time, placement and branch context. A pinned passage is checked against the owner before expansion. Native reading editions and T/E units remain distinct from Dreamer authored Chapter/Book/Volume collections. Counts of indexed revisions, reading placements, Turn candidates and execution segments remain separate. Paging resolves `latest` once and carries the exact edition thereafter. Loading a view performs no capture, import, enrichment, model call or source write.

These readers use the existing private index; opening them does not renew completed/paused capture or enrichment. Explicit capture uses the qualified native route in [CAPTURE.md](CAPTURE.md), not the Turn Miner skill’s legacy blanket-import command. Source families outside the selected Ledger are explicit acquisition/adapter gaps, not zero-count proof of absence.

The coverage inventory joins the reviewed known-family route catalog to saved native statistics. It reports capture time/account completeness as unknown when the adapter has no corresponding receipt, preserves stale observations, and makes missing Dreamer readers visible. It never interprets a documented importer as a running or authorized capture process.

## Captured Second Brain conversations

Discussions → **Second Brain captured conversations** reads existing NotebookLM
exports and Antigravity artifacts from the registered native database. Choose a
family, optionally search conversation titles, open a thread and read an exact
message. **Save this source passage** enters the same evidence, mining, Lore/Card
and context workflow as Ledger and media citations. It does not import new data
or manufacture a new Turn from adjacent messages.

The qualified owner selection contains 13 NotebookLM threads (2,100 declared
messages) and 21 Antigravity threads (429 declared messages), including empty
metadata-only trajectories. These are native thread declarations, not remote
account totals or independently recounted messages. Gemini has no captured rows
in this selection; its empty reader is not a new capture adapter. Coverage now
recognizes nine of the twelve known families across the selected owners.

Keep source meanings intact:

- NotebookLM's importer assigns notebook creation time plus sequence seconds.
  These are **not observed message timestamps**. The reader shows the warning
  alongside the native value; citations leave event time unknown and retain the
  recorded value and its basis in provenance.
- Antigravity artifacts are conservatively labeled task-artifact proxies. Native
  role/author fields remain visible, but task text does not establish an absent
  exact human prompt. No opaque trajectory is decoded into invented text.
- Native ingestion order, export position, parent identity, author, model,
  source file/hash and import time remain separate. Thread titles are searchable;
  this reader does not claim full-content search or reconstruct branch chronology.

One feature spine serves the browser, authenticated API and CLI:

| Operation | API under `/v1/dreamer/secondbrain` | CLI |
| --- | --- | --- |
| Title discovery | `GET /threads?platform=notebooklm&q=Hapa&after=…` | `secondbrain-threads --platform notebooklm --query Hapa --after …` |
| Thread page | `GET /conversation?id=…&after=…` | `secondbrain-conversation ID --after ROW_ID` |
| Exact message page | `GET /message?id=…&offset=0&limit=10000` | `secondbrain-message ID --offset 0 --limit 10000` |
| Save inspected passage | `POST /pin` | `secondbrain-pin FILE --request-key KEY [--dry-run]` |

Pin input contains `message_id`, `offset`, `limit` and the exact reader `digest`.
The shared expansion route rechecks that inspected revision before opening more
source. Changed text or attribution refuses expansion while preserving the saved
citation; this is not automatic whole-corpus correction propagation. Accepted
request replay returns its durable receipt even if the native source is offline.
Dry-run describes effects; full pin validation occurs on apply.

Registration is the explicit additive `scripts/configure_local.py
--add-secondbrain-chats` migration, bound to the existing knowledge owner's DB
device/inode. Native SQL stays query-only with the existing deadline. Pages admit
at most 50 threads/messages, 10,000 Unicode characters/message and 8,192 metadata
characters per message/thread; combined message provenance is capped at 96 KiB.
No process, thread, model, corpus copy or native write is introduced. Compact
citations use Dreamer's existing 128 MiB aggregate control ceiling and 8 MiB
reserve. Original evidence stays with Second Brain; no additional media cache.

Qualification: eight focused scenarios cover proxy/empty/unknown-time behavior,
native IDs and paging, Unicode pins, source immutability, attribution drift,
two interrupted transactions with replay, binding/size guards, and shared cycle
continuation. The real Hapa notebook citation completed mining → attributed review
→ narrative → context in `cycle:66b213fe6f4972b3364f41bf`, recorded in
`outputs/hapa-dreamer/secondbrain-cultivation-receipt.json`. Its empty Card output
explicitly avoids manufacturing a duplicate concept. Browser verification covered
title filtering, empty-filter family switching, exact text, source pinning, seeded
mining, Antigravity proxy labels and 390px layout; sampled console errors were
empty. This proves the saved-source journey, not all-source capture or unattended
mining. Existing capture controls and media holds remain unchanged.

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
