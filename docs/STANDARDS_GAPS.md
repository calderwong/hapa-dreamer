# Base Hapa Node adoption gaps

Reviewed December 1, 2026 against the byte-pinned `0.1.0-draft.1` bundle.
This is a source/evidence mapping, not a passing conformance report. All 42
requirements remain represented. Existing checks are reused where applicable;
no full test-suite rerun was performed for this documentation change.

## Delivered and pending

- Existing standalone private Git repository, README, AGENTS, architecture,
  requirements and UI/API/CLI are preserved.
- Existing Overwatch and Quest Keeper records were read back. Source-owned
  Second Brain articles and Wiki routes remain the registration path.
- This change pins the complete draft bundle, adds the adoption sidecar and
  updates the node manifest, current capability map and pipeline reuse guidance.
- Peer-authenticated transferable Dreamer history, packaged desktop parity,
  standard I/O Bar, accepted shared telemetry binding and durable automatic
  standards/memory updates remain open. Local hash/history checks do not prove
  peer authentication. A Desktop command is not a packaged shell.
- The new independent queue is partial integration; historical native queues
  and results remain authoritative. Completing standards work must not block
  their authorized backup/capture operations.

## Requirement-to-work mapping

| Requirement | Current assessment | Owning work | Existing evidence route |
| --- | --- | --- | --- |
| HN-PERSIST-01 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-PERSIST-02 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-PERSIST-03 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-PERSIST-04 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-WORK-01 | Existing board/Quest Keeper readback; durable reconciliation remains partial | DRM-30 / DRM-70 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-WORK-02 | Existing board/Quest Keeper readback; durable reconciliation remains partial | DRM-30 / DRM-70 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-WORK-03 | Existing board/Quest Keeper readback; durable reconciliation remains partial | DRM-30 / DRM-70 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-SURFACE-01 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-SURFACE-02 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-SURFACE-03 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-DOCS-01 | Pinned bundle and source index delivered; historical evidence retained, not certification | DRM-30 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-DOCS-02 | Pinned bundle and source index delivered; historical evidence retained, not certification | DRM-30 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-DOCS-03 | Pinned bundle and source index delivered; historical evidence retained, not certification | DRM-30 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-TELEM-01 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-TELEM-02 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-TELEM-03 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-MEMORY-01 | Scoped source-owned articles and Wiki; automatic durable update delivery incomplete | DRM-30 / DRM-70 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-MEMORY-02 | Scoped source-owned articles and Wiki; automatic durable update delivery incomplete | DRM-30 / DRM-70 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-MEMORY-03 | Scoped source-owned articles and Wiki; automatic durable update delivery incomplete | DRM-30 / DRM-70 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-IO-01 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-IO-02 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-IO-03 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-IO-04 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-IO-05 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-IO-06 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-IO-07 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-IO-08 | Existing UI/API/CLI/domain metrics; shell, shared I/O and telemetry adoption incomplete | DRM-69 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-IDENTITY-01 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-IDENTITY-02 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-AUTH-01 | Existing session/idempotency evidence reusable; new interfaces need affected qualification | DRM-69 / DRM-70 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-AUTH-02 | Existing session/idempotency evidence reusable; new interfaces need affected qualification | DRM-69 / DRM-70 | [FEATURE_PARITY.md](FEATURE_PARITY.md) |
| HN-LIFECYCLE-01 | Existing durable native jobs; cross-owner continuous handoff/catch-up remains open | DRM-64 / DRM-68 | [PIPELINE_REUSE.md](PIPELINE_REUSE.md) |
| HN-LIFECYCLE-02 | Existing durable native jobs; cross-owner continuous handoff/catch-up remains open | DRM-64 / DRM-68 | [PIPELINE_REUSE.md](PIPELINE_REUSE.md) |
| HN-LIFECYCLE-03 | Existing durable native jobs; cross-owner continuous handoff/catch-up remains open | DRM-64 / DRM-68 | [PIPELINE_REUSE.md](PIPELINE_REUSE.md) |
| HN-CONNECT-01 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-CONNECT-02 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-PORTABLE-01 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-PORTABLE-02 | Source-run launcher exists; independently packaged desktop journey unqualified | DRM-69 | [README.md](../README.md) |
| HN-UPDATE-01 | Pinned bundle and source index delivered; historical evidence retained, not certification | DRM-30 | [HAPA_NODE.md](HAPA_NODE.md) |
| HN-UPDATE-02 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-UPDATE-03 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |
| HN-UPDATE-04 | Draft requirement not fully demonstrated; retain existing controls/history and implement missing boundary | DRM-70 | [OWNERSHIP.md](OWNERSHIP.md) |

For actual qualification, record the catalog case ID, build, environment, observed
result and limits. These rows are not test results. The standard remains a draft
with bootstrap source publication. Native Card custody/publication is separately
tracked in DRM-08 and cannot certify Dreamer’s own control ledger.
