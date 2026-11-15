# Dreamer control storage — full-dream allocation

November 8, 2026. This supersedes the earlier **128 MiB prototype runtime** and
112 MiB database ceilings wherever older feature notes repeat them. Source/test
working sets and native media owners retain their separate limits.

The shared local ceiling is **1 GiB** across Dreamer's database, rollback journal,
prepared packets, logs, checkpoints and other files below `data/`. Database pages
are capped at **448 MiB**; each write also reserves the existing database's complete
rollback image, **2 MiB** for prepared files and **8 MiB** for commit. Files outside
those classes still count in the aggregate. No WAL or temporary SQL spill is enabled.
Admission is serialized under the same writer lock and fails before exceeding the
aggregate. This is a ceiling, not a preallocation or an automatic quota escalator.

The real full dream reached a 60,727,296-byte database and 61,733,906 logical bytes
of runtime files. Its full rollback reservation exhausted the original 128 MiB
pilot envelope. The largest text classes were saved evidence excerpts (16.0 MB),
event payloads (10.8 MB) and idempotent request responses (7.9 MB). This was control
data, not copied images. Existing accepted history is retained.

For the frozen 3,523-media target, allow up to 448 MiB of indexed provenance,
content and control history, another approximately 449 MiB for a worst-case
rollback, and the remaining aggregate headroom for packets/reserves. The forecast
is a bounded engineering allocation, not a measured final size. Full-corpus photos,
models, native catalogs and original conversations are not copied into this store.
New work still holds if this finite allocation is exhausted.

The capacity helper reported **87,355,707,392 strictly free bytes** and
**935,008,855,302 macOS-available bytes**, including reclaimable space. No purge was
forced, and no existing files were deleted or moved. Ordinary metadata remains
local; full media remains with its registered external owner.

To reduce amplification, large agent pickups include the selected batch and most
recent completion, with hash-pinned paged access to the entire retained history.
New completion events store the appended completion, not another copy of every
prior completion. Old event hashes and request receipts remain unchanged. Restart
reuses SQLite transactions and saved request keys; it does not create a new store.

## SQL execution budgets — November 15

Each database statement retains a five-second execution guard. Time spent on
source checks or other Python work between statements no longer expires a later
fast query. The earlier connection-lifetime timer caused `SQLITE_INTERRUPT`
during real cultivation permission checks; the private request diagnostic
identified the exact stack. Cycle leases and commit reserves remain separate.
A timed-out mutation rolls back and returns `query_budget_exceeded`, preserving
prior accepted records. Two focused checks prove long inter-query gaps are
allowed and genuinely over-budget SQL still interrupts and rolls back.

Unexpected request failures retain one private `last-request-error.json` with
exception type, SQLite code and at most sixteen filename/line/function frames.
It contains no exception message, request body, credential, query string or local
variable values. The file replaces its previous diagnostic instead of growing.
