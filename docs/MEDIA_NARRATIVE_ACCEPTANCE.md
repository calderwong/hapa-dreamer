# Finite media and maintained Narrative acceptance

This records acceptance against DRM-33/34/37/38, not completion of the whole
application. Evidence files are under the workspace's `outputs/hapa-dreamer/`.
Native owners retain original media, indexing, controls and history. No full
library drain, independent backup, native Card publication, paid artwork or
independent human quality acceptance is implied.

| Task / unchanged criterion | Evidence and qualification |
| --- | --- |
| DRM-33: late/backdated/revised arrivals, stable identities and watermarks | Real new still/video acquisition, two still discovery pages, a detected metadata change carried through exact original verification and indexing, and two video discovery pages. `media-ingest-live-acceptance.json`, `video-ingest-live-acceptance.json`, `delta-{live,continuation,revision,surface}-acceptance.json`, `video-delta-fixed-page{1,2}-acceptance.json`. Frozen-round late-arrival semantics and changed-byte revisions are additionally fixture-qualified in native `test_deltas.py` and `test_revisions.py`. Metadata matches never certify identical bytes. |
| DRM-33: separate verified originals, indexing and independent recovery | Existing owner receipts and cycle outcome checks preserve these distinctions. A discovery page cannot satisfy media backup/index delivery. Independent protection remains unproven where no qualifying receipt exists; it is not silently inferred from external originals. |
| DRM-33: repeated deltas and two interruptions preserve work and limits | Real page continuation reuses the round/cursor; native launchd proof exits 91/92/0 with three consumed starts and one observation/backup/index invocation each. Media leaves in that interruption proof are synthetic. `request-continuation-process-proof.json`; retained 388-case application result and native continuation checks. Unclean or missing leaf receipts stay held. No generic mid-leaf crash or whole-library recovery claim. |
| DRM-34: exact selectors and frozen owner selection | Real Frame Witness cultivation retains video observation, source revision and selected text/interval provenance. `media-cultivation-receipt.json`; original-to-search-to-cultivation proofs above. Native observations remain distinct from originals and their source times. |
| DRM-34: discussion/thought hypotheses without invented intent or chronology | The real mixed-source cycles carry attributed interpretation, unknown chronology, sampled video limits and shared-source caveats. Screenshot/chat content does not automatically count as independent corroboration. Selection is reviewable agent-assisted cultivation. |
| DRM-34: cited knowledge, Narrative and Card candidates | Frame Witness finding/review → Lore → six-field design/set → saved queue → context is retained. `media-narrative-current-readback.json` checks these exact editions. `review-cultivation-acceptance.json` separately qualifies saved-review continuation and UI/API/CLI parity using fixtures; it is not presented as a real media review session. |
| DRM-37: Turns and Library seeds with explicit layers | `narrative-cycle-real-acceptance.json` pins real Turn, Library and video sources to factual and Lore siblings, collections and synopsis. Current readback confirms source kinds and exact commitments. Interpretive source material and creative Lore never become independent fact by repetition. |
| DRM-37: frozen Chapter → Book → Volume and native-level mapping | Saved manifests name exact ordered member editions. Native Ledger levels remain explicit references, not renamed or migrated objects. Retained hierarchy/seal/overlap tests and live narrative review/export establish the mapping and navigation; current member editions remain readable. |
| DRM-37: corrections, omissions and privacy-aware expansion | `current-ecosystem-acceptance.json` adds corrected Truth/Narrative editions while retaining earlier ones. Source-aware expansion and withdrawal tests remain valid. Actual source withdrawal is fixture-qualified; no real private source was withdrawn to manufacture acceptance. |
| DRM-38: versioned synopsis and rendered word counter | The current selected edition is 380 Unicode-whitespace words; prior 358-word edition remains readable. Text digest/counter recipe and exact citations are retained. `media-narrative-current-readback.json`. |
| DRM-38: 500/501 boundary and last accepted edition | Retained `test_last_accepted_synopsis_survives_draft_and_501_word_failure` covers non-ASCII whitespace, draft selection, invalid replacement and later acceptance. No rerun for unchanged Narrative code. |
| DRM-38: intentions, progress, uncertainty and sources without critical caveat loss | The 380-word edition explicitly separates historical intentions, selected delivery, unfinished application work, source dependence, uncertain video interpretation and unproven protection. Ten attributed source-fidelity checks are retained in `current-ecosystem-acceptance.json`. This is a reviewed sample, not independent human acceptance or complete ecosystem coverage. |

## Video discovery integration repair

The first live video discovery request stopped with `unowned_control_unit`
before PhotoKit leaf execution. Its failed attempt, manifest and original limits
remain preserved; the exited launch job was released. The adapter had used a
request-local call directory, while Video Current's storage accountant admits
`state/calls/<unit>`. New video manifests now select that existing native layout.
Older manifests retain their original receipt path; no receipt migration or
native accountant relaxation was needed. Only the two discovery registrations'
`delta.py` hash changed. The application process did not need restarting.

Thirteen focused owner/continuation checks passed, including the real accountant
with a synthetic leaf, idempotent replay, historical layout, pause and interrupted
request boundaries. Existing broad application and media tests were reused.
Corrected real requests retain their own finite scope; the failed request was
not reset or silently requeued.

The native scheduled owner can update an expired historical cycle's `updated`
timestamp independently. First-page full-row history comparison therefore did
not pass and is reported as such. Item/call/original-usage history and native
configuration/controls match their preflight hashes; the second page additionally
compares every cycle field except that timestamp. Neither proof claims an
unchanged entire database. Harness corrections affected only readback comparisons
and receipt paths; they did not repeat media execution.

## Remaining application work

These acceptances remove the media-to-Narrative dependency chain. Finish the
remaining capture/execution/correction/context-quality and full dashboard/release
criteria. Native Card publication still has its own writer/order dependency.
Restoration remains deferred. Current board and handoff own priority; this
document is retained acceptance evidence, not a recurring audit assignment.
