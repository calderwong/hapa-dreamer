# Current filesystem repository census

Calder's November 6 correction authorizes discovery across the filesystem and
mounted drives. Calder then explicitly excluded the external drive from repository
discovery: it holds media/Photos/Library content, whose separate coverage must
remain included. That repository-only exclusion changes no media or Library
collector, source or index. The launcher is a routing source, not the inventory authority.
HAPA_PROTOCOL_STANDARDS puts live source first and front-door routing fourth.
The prior 100-root measurement was complete only for a selected population; it
was not an exact count of Hapa repositories. It is superseded as discovery scope.

`dreamer/repository_census.py` enumerates directory entries starting at `/Users`,
`/Volumes` and `/`, deduplicating device/inode identities. It follows directory
aliases without recursing through cycles. No dependency/cache/build/app/media
folder is pruned from discovery. `.git` object internals and bare repository
objects/refs/logs/hooks are internal Git storage, not additional workspaces;
`/dev` is a virtual-device exclusion. Compressed archives remain files, not
expanded source checkouts. Unmounted volumes and inaccessible subtrees cannot
be asserted empty. All access failures remain explicit.

A filesystem count has a defined unit: Git checkout/worktree, bare repository,
standalone project marker or nested project component. These are not interchangeable
with unique Hapa applications. Separate physical copies/worktrees remain separate;
identical origin/revision is not proof that working files match. Hapa association
is supported by native manifest/package name, directory name, Git remote or a
root README reference, with the exact reasons retained. A mere reference is not
ownership. Context classifications are path-derived aids, not identity authority.

All findings remain in the census SQLite database and authenticated paged reader
`GET /v1/dreamer/repositories`, including non-Hapa dependency/package components.
The bounded publication carries all Git boundaries and Hapa-associated candidates
for dashboard integration. Hapa-associated checkouts and standalone source projects
join the Nodes measurement inventory; bare history stores, nested components and
unresolved Git markers stay separately accessible in the full census. Explicit
Node Map/board declarations are retained even without a discovered marker.
Current native Node Map/board declarations provide
purpose and links; the launcher does not gate eligibility. Source measurement
still has separate generated/dependency/media exclusions and never labels every
filesystem component a unique app. Unknown measurements remain unknown.

## Execution and storage receipt

One explicit qualified Python process; no child, thread, shell dispatch, project
code, Git hooks, network Git access, media parsing or native worker resumption.
Tool-owned foreground leases may end; the work has no arbitrary completion expiry.
A lease returns only after the current directory and durable transaction complete.
Two-second transaction batches retain candidate records and queue/seen changes
atomically. The in-flight replay bound is one transaction; a very large directory
may exceed two seconds. Resume reuses committed work and never starts a new census.
A synthetic test covered two successive resumptions, alias/cycle deduplication,
nested projects and repositories inside dependency directories.

Authoritative metadata lives at the explicitly configured
`repository_census_root` (this installation: sibling outputs/hapa-dreamer/repository-census).
Aggregate allowance revised after measured growth: 512 MiB including at most 480 MiB DB/WAL/SHM, current publication
and temporary replacement up to 12 MiB each, and 8 MiB operational reserve. SQLite
page and actual aggregate checks enforce refusal without deleting completed work.
No source/media/database payload is copied. The existing Dreamer metrics allocation
remains separate and unchanged. This is one retained census, not per-lease copies.

Initial observed throughput: 238,166 directories and 2,006,886 file entries in the
first 40-second lease; one large pending source-artifact frontier brought metadata
to about 135 MB. The second 45-second lease advanced to 548,954 directories.
Whole-filesystem directory count and external-volume latency were unknown at
admission; no completion ETA is claimed from that short sample. Progress, queued
frontier, exceptions and counts are published while work continues. Capacity:
strict APFS free space at admission 87,570,936 KiB; the installed macOS capacity
helper failed to locate its app, so managed available capacity is unknown. No
capacity blocker, cleanup or purge was invoked.

The dashboard must show incomplete census state until enumeration finishes, and
must disclose coverage exceptions even after the queue drains. A successful scan
is an observation interval, not an atomic filesystem snapshot. Counts must remain
labeled by their actual population and cannot establish a complete logical-node
count without resolving identities and classification ambiguities.

After 1,526,385 directories, the first 272 MiB allowance held execution because a
large artifact-directory frontier expanded the WAL. Progress was retained. The
allowance was explicitly revised to 512 MiB, future queued paths are compressed,
and each committed batch checkpoints its WAL. No source scan was restarted.

## Continuing updates

When `repository_census_continuous` is explicitly enabled in the existing metrics
configuration, the existing Dreamer observer continues unfinished discovery and
starts a fresh observation round six hours after completion. It uses the same
single-writer lock as the foreground census and starts no child process. Pausing
the observer pauses automatic discovery; source data is untouched. New rounds
retain last-observed findings while pending reinspection, mark the census
incomplete, then remove no-longer-observed findings at completion. Previous-round
summary and current start/update/finish times remain visible. This is periodic
filesystem discovery, not a claim to notice changes instantly.

The paged reader includes every candidate, directory alias and coverage exception;
50 rows per page is a presentation page size, never an inventory cap. Bare Git
stores are not assigned checked-out source LOC. Hapa association and physical
location are not substitutes for accepted logical application identity.

## November 6 completed observation

The initial directory queue drained at 18:40 Pacific after 4,574,696 directory
identities were inspected (including 11,597 external-drive directories before the
user narrowed repository scope). No external repository/project candidate was
found. The final Git metadata reconciliation distinguishes:

| Discovered population | Count | Hapa-associated |
| --- | ---: | ---: |
| Physical Git checkouts / worktrees | 474 | 262 |
| Bare Git history stores | 1,262 | 959 |
| Unresolved Git markers | 10 | 0 |
| Standalone project-marker directories | 25,834 | 180 |
| Nested project components | 45,730 | 299 |

These are exact discovered counts for this observation, not an exact unique-app
count. Many records are dependencies, test/rehearsal stores or separate copies.
Of the Hapa-associated checkouts, 237 have source/workspace paths and 25 have
build/generated paths; classifications are path-derived and inspectable.
All 73,310 candidates remain searchable. There were 2,499 inaccessible path
records, mainly macOS-protected locations; these prevent claiming complete
machine visibility. The full current exception list is accessible in the app.
No unreadable subtree was treated as empty.

The old 560-entry audit was compared only after discovery: 554 paths match a
fresh candidate; six still exist but have no supported project/Git marker (skill
or nested source directories). Current Node Map/board declarations still retain
explicitly declared locations. Old audit membership no longer gates discovery.
The reconciliation and exact paths are retained beside the census database.

Verification: resumptions and symlink cycles preserve progress and deduplicate
physical identities; repositories under dependency directories remain discoverable;
invalid `.git` cache markers remain unresolved; a second round sees a new source.
One writer lock prevents foreground/observer overlap. Existing inventory tests
remain valid. Separate source LOC/docs measurement is still advancing through the
expanded roots; completing discovery does not mean all new footprints are measured.
