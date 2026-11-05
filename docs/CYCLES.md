# Finite dreaming cycles

Version 1 · local composition implemented; native execution and autonomous model
work remain incomplete. This connects existing domain services in one saved run.
It does not replace them with another authoring or execution store.

## Use

Dreaming → Prepare dreaming cycle freezes 1–16 saved source observations,
optional exact intention editions, a purpose, deadline and numbered actions.
All 0–11 stages remain visible, including those outside the selected scope.
Choose existing outputs now or leave an authoring stage pending. Open the cycle,
advance a ready stage, follow its exact output, and compile the context handoff
last. The handoff preserves each stage disposition, source watermark and linked
edition. Its snapshot precedes its own atomic save, so its summary counts prior
actions and labels its own stage `being_compiled`; the readable view identifies
that as this saved handoff. The originating cycle records the accepted save and
current count. The shared run history and overview expose the cycle between actions.

Actions:

- `reuse`: attach 1–8 exact existing output editions. Their earlier authorship
  and review state remain unchanged; this is reuse, not new synthesis.
- `author`: submit 1–8 ordinary domain record payloads in an advance request.
  Existing validators save the records and cycle links in the same transaction.
  Agent/operator authorship is required. Alternatively, the UI can link exact
  outputs authored through the existing views using `outputs` on advance.
- `lore_cards` (stage9): submit `bundle` containing attributed new `narrative`
  (ordinary narrative-entry payload), `actor`, `cards`, and `set_title`.
  Each candidate is either `{design: {concept_id, name, description, flavor_text,
  abilities, parameters, no_parameters_reason, image_prompt}}` or
  `{record: {id, revision, digest}}`. New designs use the Lore's exact evidence,
  selected from frozen cycle evidence. The existing six-field validator applies.
  Lore, new designs, ordered set and stage receipt commit together. New concept
  keys cannot duplicate a saved design: explicitly reuse its exact edition;
  the new set retains the occurrence without editing the prior design. With no
  worthwhile candidate, submit `cards: []` and `no_candidate_reason`; save Lore
  and the decision without manufacturing an empty set. This is agent/operator
  authoring, not an autonomous model or a replacement Hell Week discovery engine.
- `card_queue`: prepare the selected immutable Card set for the named model using
  the existing Card service. Saves its child run and queue items atomically with
  the cycle link. `set_from_stage: 9` instead of `set_id`/`set_revision` freezes
  a dependency on the newly co-produced set; a zero-candidate decision produces
  an explicit no-candidate queue disposition. This is queue preparation, not image execution or native custody.
- `context`: save a readable cycle handoff after other requested actions have
  left pending state. Requested native holds remain explicit in that handoff.
- `dashboard`: commit a link to this cycle's live shared stage/output projection.
- `native`: retain a held request. No pipeline, model or owner write is dispatched.
- `not_requested`: retain an explicit exclusion from this cycle.

The cycle contains typed local actions; an accepted action does not establish
completion of the entire numbered product requirement or human quality review.
Existing research dossiers, narrative review, Second Brain/board acknowledgement,
Card custody and artwork execution keep their separate contracts. The initial
composer does not run a research model or dispatch the native photo/turn lanes.

## Shared UI, API and CLI

POST `/v1/dreamer/cycles/prepare`, `/advance`, `/control` use the existing session
or API authentication and stable `Idempotency-Key`. CLI `cycle-prepare FILE`,
`cycle-advance FILE`, `cycle-control FILE` use the same domain functions and
`--request-key`; `--dry-run` declares effects without validation or writes.
Read through existing `run ID`, `/v1/dreamer/runs/detail?id=ID`, run history,
overview and discovery. There is no additional run store.

Preparation shape:

```json
{
  "purpose": "Cultivate selected work and retain its next-context handoff",
  "sources": ["registered-source-id"],
  "source_refs": ["exact-evidence-id"],
  "goals": [],
  "deadline": "absolute ISO date/time with timezone, within 24 hours",
  "stages": [
    {"step": 9, "action": "author"},
    {"step": 10, "action": "card_queue", "set_id": "exact-set-id", "set_revision": 1, "model": "planned-model", "depends_on": [9]},
    {"step": 11, "action": "dashboard"},
    {"step": 6, "action": "context"}
  ]
}
```

Advance includes `run_id`, optional `step`, and either `records` for authoring or
`outputs` (ID/revision/digest references) for later linking. Newly authored
citations must belong to the frozen `source_refs`; existing linked editions
retain their own checked lineage. Dependencies point only to earlier stages in
order 0,7,1,2,8,3,4,5,9,10,11,6. Context waits for every other pending action;
held native stages do not prevent a truthful context handoff.

## Commit, interruption and bounds

Private control data stays within the existing aggregate 128 MiB ceiling and
8 MiB reserve, including DB/journal/control files. No source/media copy, schema
migration, child, worker, scheduler or external request is added. The complete
admitted workload is at most 12 units, 8 records per ordinary authoring unit (up to130 records in one bounded
Lore/Card bundle), 64 explicit
evidence refs, 8 goals and 16 source watermarks. Request size is at most256KiB;
manifest at most32KiB; context body at most24,000 UTF-8 bytes. Card sets retain
the existing128-design bound. Shared store admission applies to every transaction.

Each explicit advance has at most5 seconds, estimated local work0.5 seconds,
commit reserve1 second and cleanup reserve0.25 seconds. The absolute cycle
permission deadline is separate and never extended by resume. SQL retains its
existing5-second bound. These estimates cover bounded local metadata operations,
not corpus/model execution. Fixture timings are recorded in the delivery receipt;
representative native-scale performance is not inferred from those fixtures.

Records/child queue, unit output refs, stage cursor, event and request response
commit atomically in one existing SQLite transaction. A crash before commit
leaves no accepted output or orphaned queue; after commit a repeated stable key
returns the original receipt. Accepted units never intentionally recompute.
The maximum uncommitted replay is one bounded local unit. Failed validation or
rolled-back computation is not reported as accepted work. Attempts count committed
unit executions, not failed HTTP requests or model spending.

Pause/cancel stop admission and preserve outputs. Expiration is distinct from
pause. `waiting_for_owner` retains requested native holds; it cannot become
`completed_for_scope` while a requested stage is held. An unfinished authoring
stage returns `stage_input_required`; unmet dependencies return
`no_eligible_stage`. Both require new input/state, not automatic retry. No timer,
retry loop or watchdog worker is installed. Full native retry/incident budgets
remain part of the open implementation scope.

Current evidence permission is checked on advance, run detail/history, discovery,
context record expansion and visibility audit. Exact output revisions remain
readable after newer editions; source withdrawal shows a reason and retains
history without exposing withdrawn body content. Existing lineage connects
cycle goals, inputs, outputs, child runs and context records.

## Qualification

Targeted tests exercise two interruptions after domain writes but before cycle
commit, lost-ack replay, pause/resume twice, cancel, deadline expiry, insufficient
lease/commit reserve, held native work alongside productive actions, old-edition
links, source withdrawal and CLI/API parity. They simulate transaction faults in
process; they do not claim power-loss, independent restoration, provider ambiguity
or full0–11 acceptance. Those broader board requirements remain open.

Live selected-cycle verification: November4 at20:31PST, Source Lantern lore and
synopsis editions were reused, one exact illustration queue was prepared, the
dashboard stage committed and a handoff saved. Four actions completed in
0.015–0.027seconds each; one Photos request remained held. Pause/keyboard-resume,
exact Card prompt and390px overflow checks passed. This is a small real saved-
evidence workload, not a forecast for native media, provider work or the full corpus.

## Lore → Card authoring journey

In the cycle editor, select saved sources and exact evidence, choose Narrative
→ Author Lore and consider Cards together, then Cards → Prepare saved Card set
for illustration → New set from this cycle's Lore. Open Author Lore + Cards to
write Lore and add zero, one or many candidates. The form supports structured
abilities and typed parameters, as well as exact-edition concept reuse. Commit,
then advance Cards to see the set's designs and frozen prompts in the shared
queue. Card details link back to their originating Lore; sets record additional
occurrences of reused concepts. The handoff includes the same exact editions.

The bundle ceiling is128 candidates within the existing256KiB request limit;
this is an admission bound, not a Card-per-section quota. Larger selections must
be split explicitly; no candidates are silently truncated. Existing shared
128MiB control allocation,8MiB reserve,5-second transaction lease and atomic
rollback apply. There are no new stores, processes, external requests or media
copies. The owner artwork, custody, acknowledgement and model-comparison work
remain open; this change does not claim Step10 complete.

Targeted qualification adds co-production through queue/context, a legitimate
zero-candidate decision, stable-concept reuse with separate occurrences, missing
fields/source mismatch rollback, two transaction interruptions, lost-ack replay,
source withdrawal and identity-preserving edits. Tests use synthetic inputs;
separate real UI evidence is recorded in the delivery receipt.

Live co-production on November4 at20:52PST used the saved DRM-39 requirements
observation: one new Lore entry, The Sixfold Lens design, and an unchanged Source
Lantern edition formed Workshop companions · lantern and lens. The next stage
prepared both exact designs in one illustration queue, followed by dashboard and
context. Cycle `65265131bcf5f5a63371686f` completed its four selected local actions
in0.006–0.017seconds each; it makes no full-corpus or artwork completion claim.
46 focused domain/CLI tests and2 HTTP checks passed. Browser qualification covered
the full connected path, typed integer parameter, exact prompts, originating Lore,
incoming set reference and390px overflow. The128-candidate fixture completed within
the existing lease; it is synthetic throughput, not a native model estimate.
