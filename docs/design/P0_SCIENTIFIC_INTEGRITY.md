# P0 — Scientific integrity (corrective)

**Branch:** `research/unified-openevolve-discovery`  
**Baseline (P0.1–P0.5):** `082a9eb27317012ee0f609a344fe904580a4acbc`  
**P0.6–P0.10 tip:** `beaf0bb82f30d4577b78962477a780fb847b51db`  
**Scope:** P0 closed after terminal-publication corrective. P1 may proceed.

## Design requirements addressed

| ID | Requirement | Implementation |
|----|-------------|----------------|
| P0.1 | Exhaustive correctness dominates compactness | Sorting fitness uses all 256 binary inputs; compactness credit only if `exhaustive_correct` |
| P0.2 | Independent verification + stronger references | `independent_verify.py`; seed vs best vs known reference |
| P0.3 | Separate completion / verification / acceptance | Extended dispositions (see P0.7) |
| P0.4 | Seal complete experimental records | Terminal seal via `evidence_integrity.atomic_record` |
| P0.5 | Retain unsuccessful attempts; genuine OE evidence | Evaluator ledger retained; no fabricated success |
| P0.6 | Complete immutable evidence sealing | Inventory of relative paths/sizes/SHA-256; no `replace=True`; assessments stored separately; reload verification |
| P0.7 | Enforce disposition semantics | Execution, computational correctness, evidence completeness, recorded improvement, scientific acceptance are distinct; incomplete evidence is never `verified` |
| P0.8 | Stronger references | `reference_network.py` — Batcher 19-CE literature construction, exhaustively verified, not an evolutionary discovery |
| P0.9 | Correct unified workspace | `DiscoveryWorkbench` shows exhaustive fitness objective and separate dispositions |
| P0.10 | Preserve genuine native evidence | Export `artifacts/review/sort-oe-f0vii89c/` without rewriting the original seal |

## Disposition semantics

| Field | Meaning |
|-------|---------|
| `execution_status` | Process reached a terminal software state |
| `computational_correctness` | Independent exhaustive zero-one result for the candidate |
| `evidence_completeness` | Ledger, metrics, evaluator pin, seal/inventory integrity |
| `evidence_verification_status` | `verified` only when evidence is complete and consistent |
| `recorded_improvement` | Separate `vs_seed` and `vs_known_reference` |
| `scientific_acceptance` | Never inferred from the native best pointer alone |

## Explicit non-claims

- Scientific acceptance is **not** granted for seed-equivalent or failed searches.
- The 19-comparator reference is a literature construction, not an evolutionary discovery.
- Independent verification establishes consistency with the zero-one check, not authenticity of the LLM trajectory.
- General `/api/math/discover` and untrusted policy execution remain HOLD.
- Live OpenEvolve compactness improvement over the 28-comparator seed remains **unestablished**.

## Files changed (P0.6–P0.10)

- `experiments/openevolve_sorting_network/reference_network.py` (new)
- `experiments/openevolve_sorting_network/evaluator.py`
- `src/evostrategy/studio/discovery_evidence.py`
- `src/evostrategy/studio/scalar_openevolve.py`
- `frontend/src/lab/DiscoveryWorkbench.tsx`
- `tests/test_sorting_network_discovery.py`
- `scripts/export_sort_oe_f0vii89c.py`
- `artifacts/review/sort-oe-f0vii89c/` (export bundle)
- `docs/design/UNIFIED_DISCOVERY_SLICE.md`
- `docs/design/P0_SCIENTIFIC_INTEGRITY.md`

## Live experiment `sort-oe-f0vii89c` (preserved)

| Quantity | Value |
|----------|-------|
| Iterations | 3 |
| Model | `qwen2.5-coder:7b` |
| Evaluator attempts | 4 |
| Valid / invalid evaluations | 3 / 1 |
| Unique native IDs | 4 |
| Fitness trajectory (`combined_score`) | `[1.5625, 0.3125, 0.0, 0.3125]` |
| Seed / known reference / native best CE | 28 / 19 / 28 |
| Scientific acceptance | `not_accepted` |
| Evolutionary improvement claimed | **No** |

Export: `artifacts/review/sort-oe-f0vii89c/`. Original terminal seal was not rewritten.

## P0 close corrective (terminal publication)

| Fix | Result |
|-----|--------|
| Manifest finalized before seal; no `sealed_content_sha256` in inventored manifest | Circular manifest↔seal hashing eliminated |
| `inspect_run_gates` + inventory verify replace optimistic flags | Actual ledger, candidate identity and required-file checks |
| Exact numeric metric agreement | No `int()` truncation |
| Unexpected checkpoint `*.json` detection | Inventory reload reports `unexpected` |
| Integration test `test_terminal_publication_sequence_manifest_stable` | Covers publish sequence |
| Diagnostic native run | `sort-oe-r4hs7u92` · seal intact immediately and after in-memory restart |

Historical records (`sort-oe-f0vii89c` and earlier) remain untouched.

## Remaining limitations

- Scalar benchmark still uses trusted-evaluator replay (not a second independent implementation).
- Failed LLM generations that never reach the evaluator are still not claimed in the ledger.
- Historical seals without `evidence_inventory` report incomplete inventory on reload; new runs seal the full inventory.
- Live OpenEvolve compactness improvement over the 28-comparator seed remains **unestablished**.
- P0 is closed for this slice; P1 architectural consolidation is next.
