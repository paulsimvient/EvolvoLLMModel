# Increment 14C — Scientific Evidence Core

Baseline e5b9b91: build and scientific unit tests passed, browser 16/17 (responsive inspector hidden). Correct legacy CSS selector scope; retain scientific IDE as default.

## Evidence consistency
GET /api/lineage/snapshot returns inventory and graph from one observed scan. A deterministic content identity covers the unfiltered run scope, checkpoint observation hashes, malformed records, best pointers and recorded mathematical provenance. Detail requests bind scope and identity; a changed observed manifest yields HTTP 409. Program JSON is parsed and hashed from the same bounded byte read, and detail uses the same captured parsed objects within its rescan. Null-versus-present metadata and point artifact differences flag conflicts. Duplicate JSON keys/nonfinite values fail closed. Historical attempt selection refreshes its run and clears status filters; log identity must agree with scan provenance. All rounded numeric fields and error diagnostics in the historical logs, including the baseline, are reconciled against checkpoint metadata. This is an observed content snapshot with revalidation, not an atomic filesystem transaction or authenticity signature. Existing legacy APIs remain for compatibility.

## Scientific scope
Only two preserved standalone mathematical runs receive the new provenance and scalar checks. Provenance lists original log, recorded vendor revision, execution report and partial dependency freeze with byte hashes. Exact executed evaluator bytes and full environment remain unknown. Independent stdlib formula check at archived four-decimal coordinates uses a conservative local gradient rounding bound, never imports or executes source. The two root records share the same reported point: x=-2.0245, y=0.6502, value=-1.4572, independent value approximately -1.4571648974235427. Consistency is not original search reproduction or combined score reproduction. Failed descendants have no successful reported point and no inferred improvement. Duplicate root evidence is not independent replication.

## UI and acceptance
Source/graph/detail snapshot identity shown; selected program evidence includes scalar status, reported/independent values, discrepancy and bound, evaluator path/model/revision and source hashes. No fabricated values. Browser checks cover stale identity, real root result and inspector at 980 and 600 px. New scientific tests cover original records, changed snapshots, null conflict, metric mismatch, malformed JSON and inconsistent points. CI independently confirmed for implementation revision 17819a947f87ee730d0a30a16d8caa5fdf7a9e1a; see acceptance below. Remaining limitations: non-atomic scan across files, missing evaluator provenance, no independent historical execution or structural learning demonstration. No new generated execution, control, policy learning, geographic integration, or changes to archived artifacts. HOLD/main/CoAgentics unchanged.
## Acceptance review — 2026-12-06

**Decision: Accept with specific limitations for read-only historical mathematical evidence.** Reviewed implementation revision `17819a947f87ee730d0a30a16d8caa5fdf7a9e1a`, parent `e5b9b9120b6c9ab8585337f14982f45037d8c0d1`. Implementation diff: 11 files, +375/-81. [CI run 47663687367](https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47663687367): frontend build success; scientific-unit 108 tests passed (5.535 s); Playwright 18/18 passed (20.8 s), including responsive inspector and snapshot/scalar evidence tests. Browser evidence artifact 15993508507. These are CI observations, not an independent local browser run.

| Gate | Disposition |
|---|---|
| Responsive inspector | Pass in CI |
| Observed snapshot identity and stale detail rejection | Pass in CI, subject to non-atomic scan limitation |
| Same captured bytes for valid program parse/hash | Confirmed by source inspection |
| Historical log metric reconciliation | Pass in CI for the preserved logs |
| Recorded scalar point | Consistent with rounding; both root records repeat the same point, not independent replications |
| Evaluator provenance | Partial; executed evaluator bytes and exact environment unknown |
| Historical combined score or original execution reproduced | Not established |
| Structural learning demonstrated | Not established |

Independent review recalculated the objective at (-2.0245, 0.6502) as -1.4571648974235427; absolute difference from -1.4572 is 0.00003510257645733539. No archived program was executed in the review. The reported historical combined score is not independently reproduced.

Remaining integrity limitation: malformed program/best-pointer observations can lack byte hashes, so different malformed contents yielding the same diagnostic can share an observed manifest identity. Unreadable/oversized artifacts also lack a byte identity. Treat snapshot identity as an observed valid-content and diagnostic identity, not a complete filesystem commitment. Further hardening should hash bounded malformed payloads, distinguish unavailable bytes, and test malformed-to-malformed changes. No exhaustive concurrency or adversarial filesystem qualification. The next increment should be narrowly scoped read-only characterization of actual historical mathematical program changes and failure evidence, with this integrity gap addressed first. No new execution authority, adaptive control, geographic coupling or policy learning. Main and review branches remain unchanged.
