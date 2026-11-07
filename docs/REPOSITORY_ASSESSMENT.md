# Repository and node categorization

This view answers Calder's November 6 request for protocol readiness (UI/CLI/API),
Hapa Brewed versus Hapa Forked, and documentation to protocol. It extends the
current filesystem census; it does not reuse old audit verdicts.

## Meaning

- **Hapa Brewed**: explicit original/Owned relationship. **Hapa Brewed · declared**
  means a native manifest declares Hapa ownership; independent authorship is not
  established. A Hapa name or publication remote alone never supplies this label.
- **Hapa Forked**: explicit Adapted relationship, including exact matches to Hapa
  fork URLs in the canonical provenance register.
- **Hapa Integrated**: a wrapper/adapter or adapted design around upstream work.
  This remains distinct from a fork and preserves upstream ownership.
- **Upstream**, **Origin unresolved**, and **Conflicting provenance** preserve
  cases that cannot honestly be forced into the first two buckets.

The canonical vocabulary and attribution register are
`hapa/docs/UPSTREAM_PROVENANCE.md`. Register entries match exact remote URLs,
not similar names. Local README relationship statements and manifest upstream
fields are read anew. Declarations remain declarations; ambiguity stays visible.

Protocol inspection reports individual source indicators for UI, CLI and API,
then documentation indicators, exact file/line references, source digests,
revision, assessment time, and next actions. It distinguishes implemented source
indicators from manifest promises. Client requests do not count as API handlers.
**Source coverage is not a verified Hapa Protocol pass.** Runtime behavior,
authentication enforcement, complete feature parity and human usability still
require current reproducible verification. No inspected app is started or tested.

Documentation covers purpose, status/limits, setup, concrete usage, interface
contract, shared parity, verification, ownership, privacy, navigation, source
references, claim boundaries, writeback routes, README and AGENTS. A matching
section is structural evidence; semantic correctness remains a review obligation.

## Scope and updating

Assess every discovered physical Git checkout/worktree and every current
Hapa-associated/explicitly declared source root. Bare Git history stores, project
components and reference/media stores remain in the census as separate units.
No fixed repository-count limit. Missing assessments remain pending, never zero.

Source inspection reads root source files plus conventional interface directories
and Hapa module entrypoints, and named contract/docs files through five directory
levels. Dependencies, generated/runtime artifacts, archives, tests and upstream
implementation trees are excluded. Each file read is bounded to 512 KiB; every
truncation or access error is exposed. Missing indicators mean **not established
within this inspection**, not proof no implementation exists. This is a current
entrypoint/contract assessment, not an exhaustive semantic code audit.

The existing metadata observer advances assessment and revisits roots every six
hours while enabled. It uses the same census writer lock and SQLite owner; no
native pipeline, extra scheduler, thread, Git process, or external network call.
Completed per-root assessments commit before advancing, so interruptions replay
at most one root. The foreground preparation uses the same function and store.

## Execution and storage receipt

One qualified Python foreground process, no children or threads. Reads only
source/docs and small Git metadata; stores compressed checks and references, never
media, full source copies or raw corpus. Initial target is the union of the
current 474 checkouts and 451 measured-source candidates; exact overlap is counted
from paths at admission. Existing census aggregate allowance remains512MiB,
including DB/WAL/SHM within480MiB; new assessments share that ceiling. Expected
assessment output is tens of KiB per root before compression. Pause/termination
preserves committed roots. No task expiry; process leases yield durable progress.
Per-root inspection cost is measured in the first batch; the entire scope is
continued from that checkpoint, without redoing completed roots.


## Delivered assessment — November 6, 2026

The full current target union was **663 physical checkout/source locations**.
All 663 received a saved assessment; no launcher restriction or top-N sample was
used. The initial pass completed within one 45-second foreground lease. Refinements
added native Swift/Go/Rust detection and required CLI health/capabilities commands;
all saved results were refreshed against those criteria. The resulting
source observations found 42 locations with UI, CLI and API entrypoint evidence,
of which 3 had all 17 inspected interface indicators plus parity documentation.
These remain verification-needed, not certified compliant. 114 locations had all
15 documentation indicators, still subject to semantic accuracy review.

Origin labels are declarations/source associations, not legal ownership findings.
Exact upstream remote relationships and external publication remotes supplement
README declarations, with their limitations included in each result. Changes to
README relationships update classification on the next assessment. Referenced
source hashes cover the bytes actually read; truncation is explicitly disclosed.

Existing Nodes Measure selected source requests refresh through the shared
metadata control; it never starts a native app. API andCLI use the same reader
as UI detail/filter/page controls. Per-node summaries are also retained in the
existing daily metric catalog. Assessment storage stays within the existing
census allocation; no independent dataset or recurring process was created.

Meaningful verification covers declarations/client requests not becoming server
implementation, uncertain provenance, exact upstream matches, conflicting
ownership, current-source corrections, two resumptions preserving completed
roots, and explicit refresh observing changed attribution. Existing inventory
alias/board mapping checks pass. Browser/UI qualification is recorded in the
current handoff separately from human acceptance.

## Brewed versus Forked / Wrapper totals

The execution-flow node counters and Nodes/Boards assessment panel now share
`repository_origins.breakdown` over the same saved node inventory. The headlines
show total known locations, Hapa Brewed, and Forked / Wrapper combined. Brewed
retains its explicit-versus-declared subcounts. The detail table separates forks
from wrappers/integrations and includes unresolved, upstream, conflicting,
unassessed and reference/artifact locations; those mutually exclusive rows sum
to the total. No name-based inference or forced ownership assignment is added.

This uses the node inventory's population, not the larger all-checkout assessment
catalog or a displayed page. Locations still include physical copies, not unique
applications. Reference stores remain included in the location total and are
separate from application repositories. Both UI/API readers calculate this from
the latest saved measurement; the existing observer/assessment cadence and
15-second view refresh remain unchanged. Missing inventory is unknown, not zero.

## Shared status strip

[Node status](NODE_STATUS.md) reuses these source assessments everywhere an inventoried
node is referenced. Its separate read-only Git/GitHub observer supplies publication,
branch comparison and dirty-file state. It does not turn structural source checks
into a compliance certification or replace the six-hour assessment cadence.

## November 7 — recognize actual attribution, not magic wording

Assessment version2 accepts Hapa.ai / Calder Wong, Calder Wong, Hapa and
Hapa-owned node identifiers in native owner fields, including structured names.
Repository prose can declare ownership, a project-level fork or a wrapper/studio
around named upstream work. README variants and root/docs ownership, attribution,
upstream and provenance documents are considered. Source evidence retains the
file, line and digest. An ownership declaration is still labeled declared; it
does not prove every dependency or component was originally written for Hapa.

A studio around an upstream model can be Integrated while containing an adapted
renderer. That component does not make the whole repository a fork. Ordinary
dependency mentions, negated ownership, quoted examples, fenced commands and
shared ecosystem boilerplate do not establish project authorship. Explicit
relationship declarations and exact-register associations retain precedence.

Unresolved origins now distinguish unsupported declarations, hints needing
context/history review, and incomplete file inspection. Detail shows the next
action rather than implying an exhaustive investigation failed. This remains a
declaration scan; source/Git-history investigation underDRM58 remains unfinished.

The classifier-version change requests one refresh through the existing owner.
Per-root commits preserve progress across interruption; completed new-version
roots are not restarted on every pickup. No new scheduler, repository execution,
Git fetch, GUI launch or media copy. Existing census storage ceilings remain.
The deployed maintenance replacement uses one managed background service.
