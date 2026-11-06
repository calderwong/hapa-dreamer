# Optional finite watches

Story & Research → Prepare a bounded watch → Enable local checks → Check saved
views now. Browse saved watches reopens its controls and history. Preparation is
disabled; enabling permits explicit checks, not a schedule. Pause, resume and
cancel persist across application restarts without renewing expiry or allowance.

A watch freezes its subject/decision, literal query over saved titles/excerpts,
1–8 registered source routes, minimum interval, freshness limit, maximum checks,
absolute expiry and local-history destination. Each check compares current saved
membership, exact evidence identities/revisions/restrictions and source availability.
Check timestamps alone do not count as change. Missing/stale/changed routes and
oversized selections remain visible. Restricted payloads are never copied.
The first adverse result, a meaningful change, or completion sets `notify:true`.
Unchanged checks retain an audit receipt and consumed allowance without creating
a notification event. Before the minimum interval, no allowance is consumed.

This watches **saved observations**, not live external pages or all native data.
Use existing explicit source refresh/research routes to obtain new observations;
a watch never resumes a source pipeline or substitutes a heartbeat for freshness.
Changes in saved title/excerpt search are literal, not semantic research conclusions.
A notification is local watch history; no email, chat or system notification is sent.

## UI / API / CLI

Authenticated POST `/v1/dreamer/watches/prepare`, `/check`, `/control` share
`watch-prepare FILE`, `watch-check FILE`, `watch-control FILE`, each with a stable
`--request-key`. Preparation payload: `purpose`, `sources` (IDs), `query`,
`max_checks` (1–96), `interval_seconds` (60–86400), `freshness_seconds`
(60–604800), `deadline` (zoned ISO, at most7days ahead).
Check payload: `run_id`. Control adds `action`: enable, pause, resume or cancel.
Read with `runs --kind watch`, existing `run ID` and `/v1/dreamer/runs/detail?id=ID`; paged history is
shared with other dreaming runs. Dry-run describes effects without validation.

`watch-schedules` and GET `/v1/dreamer/watches/schedules` inventory existing local
Codex schedule IDs/names/states. The UI exposes the same read-only inventory.
It includes paused schedules and marks failures/limits incomplete. Prompts never
leave the reader. It does not establish coverage of other scheduler owners.
Before any separately authorized creation/update, use the scheduler's current
tool and inspect overlapping Narrative/capture/research work. Prefer an existing
schedule. An incomplete inventory is not proof of no overlap.

A scheduler adapter can invoke `watch-check` for an exact existing enabled run
with a stable key per occurrence. It must respect `notify`, current paused/expired/
terminal state, and failed calls, and must not silently create a replacement watch,
renew the allowance or dispatch upstream work. No recurrence is installed or
accepted by this implementation; the recurring end-to-end qualification remains
open pending an authorized scheduler scope. This is an optional later operation,
not a prerequisite to the delivered manual watch controls: STO04 requires disabled
proposals and no duplicate schedule, and the requirements explicitly say manual first.

## Bounds and durability

One synchronous local transaction; no child, thread, network, source refresh,
provider or background timer. Up to8sources ×1000 matching metadata rows per
check; larger results become selection_too_large, never silently truncated.
At most96 admitted checks within7days. SQLite's existing5second guard and shared
128MiB control-store cap apply, including rollback journal,2MiB staging and8MiB
commit reserve. No raw media or corpus is copied; native originals stay owner-held.
A watch stores only query/config commitments, source state/count/digests and bounded
receipts. Baseline/source observation dates are retained. There is no full-source
copy per check. Existing source/event history plus Git b961b9c is the pre-change
recovery point; restoration remains deferred.

Check result, consumption, history and request receipt commit atomically. Lost
responses replay the same key, including across reopening; interruption before
commit may repeat one bounded metadata comparison, never accepted source work.
Time-dependent expiry is derived on reads and enforced before checks/resume.
The scheduler reader caps256entries,16KiB/file and4MiB aggregate read, with no writes.
No new process execution route is introduced. Tests run one Python process, no
children; small temporary SQLite fixtures are removed by the test owner.

## Qualification

Six focused scenarios cover changed/unchanged timestamps, exact replay, budget,
minimum interval, expiry, pause/cancel across reopening, two interrupted
transactions, restricted counts/route changes and bounded scheduler inventory.
These qualify local watch behavior, not unattended recurring execution, source
refresh freshness, external research or independent human acceptance. Current
local inventory found existing Narrative and paused capture/enrichment schedules;
one unreadable entry prevents an all-local-schedules-complete claim.

Live qualification: one real watch of Dreamer's52 saved board entries was prepared,
enabled, checked once unchanged (zero notifications), then explicitly paused. A
further check was refused without consuming allowance. The served UI displayed
1/12 checks, paused state, expiry, source freshness and current schedule inventory.
Existing Card queue digest was unchanged; four watch events were appended and
no native task or schedule started. Evidence: watch-live-acceptance.json and
watch-deployment.json in the workspace output directory. DRM16 remains open for
its DRM29 dependency. The earlier note also made recurring scheduler qualification
a completion gate; that exceeded DRM16's criteria and the manual-first requirement.
No recurring schedule has been created or qualified, and none is required merely
to demonstrate finite controls, quiet unchanged checks and persisted pause.
