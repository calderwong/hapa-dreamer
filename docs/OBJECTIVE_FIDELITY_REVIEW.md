# Why the Hapa overview became a Dreamer activity view

November 6, 2026 · Analysis requested by Calder. The requested-outcome rule was
subsequently adopted at Calder’s explicit instruction in Hapa Protocol Standards
and agent entry guidance. This analysis preserves the rationale and original
proposal below. Protocol adoption does not repair the application or establish
user acceptance. Second Brain publication is verified separately in the current
handoff.

## Finding

The requested subject was Hapa: its conception, intentions, existing work,
capabilities, progress and unfinished work. The implementation centered the new
Dreamer database and its recent runs. Correct counts within that smaller store
were presented inside a page promising an ecosystem overview. This is a failure
to preserve the objective through implementation and acceptance, not an absence
of a stated requirement.

Evidence:

- REQUIREMENTS.md UI-01 explicitly asks what Hapa is trying to do, what changed,
  what exists and works, what Dreamer is doing, and what needs a decision.
  DASHBOARD_DESIGN.md calls for intentions linked to outcomes before counters.
- REQUIREMENTS.md's first usable release uses a real selected slice. That is a
  legitimate implementation milestone; it does not discharge the separate
  whole-ecosystem objective. The delivery process failed to preserve this
  distinction when reporting the integrated overview as delivered.
- OVERVIEW.md qualifies API/CLI consistency, navigation, source expansion and
  passive reads. DASHBOARD_ACCEPTANCE.md's Catch up row demonstrates opening a
  selected synopsis and its source. Neither establishes representative ecosystem
  coverage or that the displayed content actually explains Hapa.
- web/human.js takes headline story/Card/knowledge counts from Dreamer's local
  record_counts, while work counts come from a wider board collection. Its
  workflow arrows describe a designed sequence; the writing chart measures local
  record activity. These different subjects do not form an ecosystem assessment.
- Existing historical collections were connected through readers but absent from
  the main narrative account. The subsequent count table improved discovery;
  it did not reconcile their substantive historical content.
- Direct review also found correctness defects: preview records omit members,
  but the UI reports zero linked sections; the outstanding-run filter omits the
  terminal state `complete`. These are bounded defects, distinct from the larger
  coverage and comprehension failure.

## Causal diagnosis

1. **Available data replaced requested scope.** The convenient local schema drove
   the answer. Existing owners were treated as supporting evidence destinations
   instead of the principal content of an ecosystem overview.
2. **A milestone became the finish line.** A selected integrated example proved
   a mechanism. Component completion accumulated without a corresponding proof
   that the parent user outcome was satisfied.
3. **Acceptance followed the implementation.** Checks followed known working
   records and clicks, rather than asking the original questions against the
   rendered content. Internal agreement can reproduce the same omission in UI,
   API and CLI.
4. **Engineering confidence became product confidence.** Successful checks and
   scoped receipts remained useful, but were overextended in delivery language.
   Repeated qualifiers did not restore the missing content or correct the main
   impression of the page.
5. **Corrections stayed at the symptom level.** More charts, labels and archive
   counts improved presentation while the central task—explaining Hapa from its
   existing substantive work—remained open.

The existing every-cycle rule already says to preserve the full outcome and
avoid acceptance polish. It was not applied effectively. Repeating that general
instruction is insufficient. The missing operational connection is between the
original question, the chosen content scope, and the evidence used for closure.

## Proposed Hapa protocol amendment: preserve the requested outcome

Use this within the existing task brief, milestone and handoff; it adds no new
recurring audit, agent, tracker, approval request or broad test suite.

1. **Name the subject and useful answer before selecting the implementation.**
   Preserve what the user wants to understand or accomplish, the scope and the
   concrete questions the result must answer. An overview of an ecosystem must
   not silently become an overview of the new tool observing it.
2. **Ground the answer in existing substantive work.** Resolve relevant owners
   and prior deliverables through existing retrieval routes. Read enough actual
   content to establish its relevance and limitations. Finding a path, adapter,
   catalog count or title is not integration of the underlying work. Use bounded
   retrieval and existing indexes; exhaustive corpus reading is not a prerequisite.
3. **Keep milestone scope separate from outcome scope.** A selected example may
   qualify a component. Record the remaining parent requirement in the existing
   handoff and keep it open. The agent cannot redefine broad acceptance to match
   the subset it has built. Explicit user scope changes supersede the original.
4. **Review the rendered answer against the original questions.** At the coherent
   delivery boundary, point to the actual content that answers each material
   question, including at least one relevant earlier work product and any known
   counterexample that would change the conclusion. Missing substantive answers
   require integration/content work before more presentation or test refinement.
   This is a focused product review, not a new automated acceptance project.
5. **Match each claim to its population and meaning.** Metrics and summaries
   state their subject, units and relevant time/coverage where interpreted.
   Unknown or unloaded values do not become zero. Activity, stored records,
   declared status and delivered utility remain distinct. Footnotes cannot
   justify a materially misleading headline; disclaimers do not fulfill missing
   scope. Intended flows and observed flows are distinguished.
6. **Qualify evidence at the level it proves.** Transport, schema, navigation,
   rendering and selected-workflow checks establish those properties. Product
   coverage and comprehension require review of the actual answer. Human
   acceptance is separate and must never be inferred from agent-operated checks.
7. **Treat material user correction as invalidation of the affected conclusion.**
   Update the current acceptance statement and handoff, preserve valid technical
   evidence, and identify the causal gap. Repair that gap rather than repeatedly
   changing labels or asking the user to discover the next omission. Do not rerun
   unaffected checks or reopen unrelated work.
8. **Choose work by distance to the user outcome.** Every-cycle priority review
   asks which missing answer or action will be delivered next. Prefer substantive
   coverage and integration over additional counts, controls, receipts or polish
   that leave the same question unanswered. State the remaining scope honestly.

## Application to Dreamer

The current overview remains incomplete against UI-01. Existing source/API and
navigation evidence survives; it does not establish the whole-ecosystem result.
The next product increment should put an actual Hapa account on screen: enduring
intentions, major capability/work areas, meaningful historical developments,
observed outcomes versus plans, consequential open work and useful existing
outputs. Reuse the historical writing and Truth sources already located. Select
for relevance to those questions, not recency of Dreamer record creation.

The archive needs a substantive relevance/coverage reconciliation; the two
creative books and provisional chapter index must not be presumed to be the
complete build history merely because they contain Hapa material. Correct the
known zero-members and completed-work display defects in the same affected UI
work where practical. No full archive regeneration or new monitoring subsystem
is needed to begin delivering the missing overview.

Publication route, if adopted: canonical Wiki Hapa Protocol Standards → front-door
standards and delivery-focused onboarding → repository entry/acceptance pointers
→ scoped Second Brain protocol indexing and readback. Keep one rule, with short
references at pickup points; avoid duplicating this analysis into every document.
