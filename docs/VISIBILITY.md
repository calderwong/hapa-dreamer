# Hidden & Restricted — visibility contract

Calder explicitly requested telemetry and visibility for anything hidden on
November 4, after questioning proposed semantic-history suppression. Dreamer now
exposes current restrictions, their recorded reasons, exact source/output IDs,
rule ownership, attribution gaps, affected saved lineage, native Library impact,
and append-only observed change history. It does not silently infer who approved
an old flag or when it began. It does not change the owner's flags.

The Overview and permanent **Hidden & Restricted** navigation show counts.
The detail view distinguishes:

- Owner policy entries, including the exact reason and native reference.
- Dreamer's conservative whole-Volume and inherited-record rules, explicitly
  attributed to Dreamer rather than described as additional human instructions.
- Source errors, unavailable evidence and integrity/size refusals, separately
  from privacy restrictions.
- Older-snapshot selection, filtering, paging, truncation and context omissions.

Search and Library responses expose excluded IDs/reasons and page scope.
Restricted Library cards remain clickable explanation placeholders. Source text,
credentials and withheld output titles/bodies do not enter telemetry. Old source
records remain owner-held. A reason's uncertainty remains visible, including the
existing policy entry whose sensitivity was unverified.

## Shared surfaces

| Action | UI | Authenticated API | CLI |
|---|---|---|---|
| Current audit | Hidden & Restricted | GET `/v1/dreamer/visibility` | `visibility` |
| Save observation | Record visibility observation | POST `/v1/dreamer/visibility/observe` | `observe-visibility --request-key KEY` |
| Inspect native impact | Start/continue native Library audit | POST `/v1/dreamer/visibility/library` | `inspect-library-visibility --request-key KEY` |
| History | Observed visibility history | GET `/v1/dreamer/visibility/history` | `visibility-history` |
| Exact old observation | Inspect recorded reasons & change details | GET `/v1/dreamer/visibility/observation?seq=N` | `visibility-observation N` |

Writes use stable request keys. The Library action accepts `source_id` and an
explicit `restart` boolean. Every page freezes the catalog watermark and current
policy hash, appends inspected/withheld counts, exact affected references and its
next cursor together, and survives repeated client/process restarts. Replaying a
completed request returns its original receipt without rescanning or advancing.
Changed policy refuses continuation; a new audit retains the old history. GETs
remain passive. Explicit source refresh also records visibility metadata; no
unchanged duplicate event is appended. No background scheduler is installed.

Observation history records what was observed then, not the time a restriction
was imposed. Added/removed/changed identities are relative to the prior saved
observation. Native Library page events are also in the protected local event
chain. An initial baseline must not be reported as new restrictions.

## Bounds and honest coverage

Current-audit bounds: 4,000 saved evidence rows, 1,000 record editions, 1,000 queue
items and 1,000 runs. Totals and inspected counts expose any incomplete audit.
The audit includes prior authored editions and follows exact pinned membership,
including intention references. Missing references and policy-read failures are
unavailable states; they are not converted into new restriction claims.

Native impact census: at most 200 entries per explicit page, 200 pages per census,
existing native query/packet budgets, and a durable frozen rowid watermark.
Only control metadata and affected references are retained. A completed census
covers that frozen catalog and policy hash; later growth needs another census.
It is not a census of unregistered apps, native semantic views, every provider,
or content intentionally excluded by a user's ordinary search filter.

Current metadata responses/events are bounded to 240 KiB inside the existing
128 MiB control allocation. No original media, raw conversations or full native
catalog are mirrored. Unknown restriction author/time fields remain null.

## November 4 qualification

Inspected all 1,844 saved evidence observations, 23 authored editions, one queue
item and two runs: zero currently restricted/unavailable saved outputs.
The owner policy contains 11 flags. A complete native census inspected 2,587
catalog entries in 13 durable pages and found four affected Volumes. Full census
plus baseline/final observations took 0.676 seconds on this machine. Ten reasons
report credential content/prefixes; one reports an unverified key-like value.
These are attributed reports, not a new inspection of the credential values.

64 Python cases passed, including current/inherited visibility, missing policy,
legacy attribution gaps, two reopen/resume boundaries, native-byte preservation,
policy change refusal, immutable history and exact request replay. Six browser
transport cases passed. Live browser verification showed the Overview counts,
all 11 reasons, four affected Volume references and saved observation history.
A repeated UI observation added no duplicate event. Wider native hierarchy and
fine-grained safe-part display remain separate unfinished work; the proposed
blanket semantic-parent suppression was never deployed.

Research run extension: accepted outputs and checkpoints now participate in the
visibility audit. Missing/out-of-audit sources and changed frozen source routes
produce explicit causes. Run list and Overview preserve operational telemetry
while labeling unavailable details and linking to this audit. Source withdrawal
propagates into dossiers and research-derived story references; no hidden titles
or source text are copied into reason receipts.
