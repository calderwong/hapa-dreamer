# Correction, interruption and retained-reference qualification

DRM-51 is qualified against its three unchanged criteria. This covers Dreamer's
saved derivatives, finite journals and shared local control allocation. It is not
independent-device backup, whole-owner quota enforcement, complete native fleet
recovery or a restoration exercise. Those states remain separately visible.

| Criterion | Evidence and boundary |
| --- | --- |
| Corrections/withdrawals affect Narrative, Cards, research and context | Retained `test_lineage.py` checks exact source correction through entry/Chapter/Book/Volume, Card/set/run/queue, frozen editions and context qualifiers; changes never silently replace old citations. Research admission holds on changed inputs. `test_cycle.py` verifies withdrawal-safe run/read/search surfaces; `test_knowledge_withdrawal.py` verifies native article/FTS notice with original history retained. `knowledge-withdrawal-cycle-acceptance.json` proves the current withdrawn owner outcome cannot masquerade as satisfied while a historical context remains dated. These destructive/withdrawal cases use synthetic fixtures. |
| Accepted outputs and consumed limits survive two interruptions and replay | `finite-run-acceptance.json`, `test_cycle.py`, `test_knowledge_withdrawal.py` and the accepted delivery tests preserve output identity, request journal, attempts, pauses and deadlines after injected commit/lost-response seams. `request-continuation-process-proof.json` separately exercises actual native media exits91/92/0 with synthetic leaves and retained starts; no claim of arbitrary mid-leaf crash recovery. Real native capture and media continuation receipts remain retained. |
| Shared DB/journal/control caps and complete retained references | `store.py`/`test_storage.py` are unchanged since accepted e860ace: aggregate128MiB, journal/staging/commit reservations, hard SQLite page ceiling, blocked oversized writes preserving earlier receipts, shared writer admission and immutable packet reuse. Current `retained-outputs-acceptance.json` resolves89 exact output references across17 saved cycles and verifies all5 immutable delivery packets across22 selected runs; all references/packets are intact. |

The read-only current reference pass checks exact record edition/digest, linked
run manifest commitment, cycle projection identity and recursive source access.
Packet verification uses each owning delivery module's existing verifier; it
creates no replacement files. All selected cycles' current access checks passed.
The application event chain is unchanged before/after the read.

Current measured control footprint is25,476,864bytes, with24,746,992bytes reserved
for rollback journal,2MiB staging and8MiB commit reserve under134,217,728bytes.
Available database growth was73,506,816bytes. This is a dated local measurement;
mutation admission recalculates under the shared writer lock. It does not certify
an external store or independently protected runtime.

The existing source-suite and focused acceptance evidence is reused: no changed
backend or failing observation invalidated these tests. Current source hashes are
recorded with the reference pass. Synthetic faults were not rerun, real sources
were not withdrawn, and no new worker, model, native write, recovery copy, deletion,
quota increase or restoration occurred. The full finite cycle and final release
remain separate requirements; board/handoff own the next priority.
