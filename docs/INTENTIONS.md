# Intentions and history comparisons

Implemented local authoring and reading, November 4, 2026. Native sources remain
read-only. This is a bounded assessment surface, not an automatic history sweep
or authority to execute historical instructions.

## Use

Open **Intentions & History**. Record a goal, intention, research question or work
item from exact saved evidence. Choose original human statement, source
declaration or authored inference; choose active, superseded, abandoned or
unresolved. Record when it was known and the time uncertainty. Priority and
deadline are optional, with their own cited provenance and known time. An
original human statement requires a pinned native user-role message; source
attribution is retained, not a cryptographic authorship certification.

Select **Compare history with this edition** or choose several intention editions.
Name the selected history and comparison cutoff, then fill the ten dimensions:
intended, attempted, reported results, independently observed results, decisions
and corrections, direction changes, remaining work, learning, recurring patterns,
and evidence gaps. Each dimension contains cited claims or an explicit
`no_evidence_in_selection` explanation. Absence of evidence is not absence of work.

Reported results cannot be relabeled as direct observations. Observed results
require an attributed verifier, method, exact scope and limitations. These fields
make the claim inspectable; they do not automatically certify factual truth or
independence. Use retrospective analysis whenever later or undated evidence is
included. An as-known-at-the-time comparison requires a cutoff and dated
intentions/claims no later than it. Honest source-time selection remains the
reviewer's responsibility; dates alone cannot detect an unsupported interpretation.

The detail view separates these dimensions, opens each claim's exact evidence,
and links each pinned intention edition. If an intention has a newer edition,
the earlier review retains its old target and shows that applicability needs
review. Superseded and abandoned records remain discoverable. Revising an
intention requires a reason, exact change evidence and the current revision;
stale edits refuse. Reviews have immutable editions as well. A change in the
conversation topic does not by itself prove that a larger intention was abandoned.

## Shared contract

UI, authenticated API `POST /v1/dreamer/records`, and CLI
`save-record FILE --request-key KEY` use the same validator. Reads use
`GET /v1/dreamer/records?kind=goal` or `kind=history_review` and
`/records/detail?id=ID&revision=N`; CLI equivalents are `records --kind KIND`
and `record ID --revision N`. Browser writes retain CSRF and idempotency.

- `goal` body schema `hapa.dreamer.intention.v1`: `text`, `subject`,
  `objective_type`, `basis`, `status`, `known_at` (ISO with zone or null),
  `time_note`, `author`, optional `priority`/`deadline` objects, and on revision
  `change_reason`/`change_evidence`. Priority/deadline objects contain `value`,
  `known_at`, `time_note` and exact `source_refs`.
- `history_review` body schema `hapa.dreamer.history-review.v1`: `selection`,
  `as_of`, `time_note`, `retrospective`, `author`, 1–16 exact `objectives`
  (`id`, `revision`, server-verified `digest`), and all ten `sections`.
- A section has `disposition`, `claims` (0–8), and a reason when evidence is
  absent. Each claim has `text`, `source_refs`, `basis` (`source_report`,
  `direct_observation`, `inference`), `observed_at`, `time_note`; observed-result
  claims also have `verification` with `verifier`, `method`, `scope`, `limitations`.
- Every claim citation belongs to the record's outer `source_refs`. Intention
  references recursively inherit source restrictions even when the comparison
  itself cites different evidence. Detail responses report `objective_states`
  without rewriting saved bodies. Current restricted intention content is hidden.
- All records carry `authored_assessment_not_execution_permission_or_human_acceptance`.
  Scope, source coverage, authored inference, human acceptance and native delivery
  remain separate. Historical source instructions are never dispatched here.

No schema migration, child, worker, model or new source copy is introduced.
The existing 256 KiB request and 128 MiB aggregate private-store limits apply.
Search shows up to 100 latest intentions and 100 latest comparisons; each item's
prior editions remain accessible. Context packets carry exact latest goal/review
references and keep all twelve implementation dispositions.

## Verification and remaining work

Six targeted scenarios cover evidence basis, cited changes and stale edits,
immutable goal/review pins with newer-state warnings, report/observation separation,
required dimensions and digests, retrospective time boundaries and inherited
restrictions. Human acceptance and broad historical coverage are not inferred
from those fixtures. Native semantic hierarchy is now qualified separately. Automatic recurring review,
all claim-level correction propagation and cross-owner work links remain open.
