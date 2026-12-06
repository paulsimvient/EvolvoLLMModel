# P0 — Scientific integrity (corrective)

**Branch:** `research/unified-openevolve-discovery`  
**Baseline:** `8c9b2b1730a32553c3b11f50837511c8770ca982`  
**Scope:** P0.1–P0.5 only. P1–P3 deferred.

## Design requirements addressed

| ID | Requirement | Implementation |
|----|-------------|----------------|
| P0.1 | Exhaustive correctness dominates compactness | Sorting fitness uses all 256 binary inputs; compactness credit only if `exhaustive_correct` |
| P0.2 | Independent verification + stronger references | `independent_verify.py` reimplements parse/apply/check; seed vs best compactness comparison |
| P0.3 | Separate completion / verification / acceptance | `dispositions.execution_status`, `evidence_verification_status`, `scientific_acceptance` |
| P0.4 | Seal complete experimental records | `sealed/<run_id>.json` via `evidence_integrity.atomic_record` |
| P0.5 | Retain unsuccessful attempts; genuine OE evidence | Existing evaluator ledger retained; sealed record stores `attempt_count`; no fabricated success |

## Explicit non-claims

- Scientific acceptance is **not** granted for seed-equivalent or failed searches.
- Independent verification establishes consistency with the zero-one check, not authenticity of the LLM trajectory.
- General `/api/math/discover` and untrusted policy execution remain HOLD.
- Live Ollama improvement is not claimed by this documentation package alone.

## Files changed

- `experiments/openevolve_sorting_network/evaluator.py`
- `experiments/openevolve_sorting_network/independent_verify.py` (new)
- `experiments/openevolve_sorting_network/config.yaml`
- `src/evostrategy/studio/discovery_evidence.py`
- `src/evostrategy/studio/scalar_openevolve.py`
- `tests/test_sorting_network_discovery.py`
- `docs/design/UNIFIED_DISCOVERY_SLICE.md`
- `docs/design/P0_SCIENTIFIC_INTEGRITY.md`

## Verification executed

| Check | Result |
|-------|--------|
| `tests.test_sorting_network_discovery` (+ related hold/integrity/scalar) | Pass (local) |
| Live native OpenEvolve sorting run | `sort-oe-f0vii89c` · 3 iters · `qwen2.5-coder:7b` · complete |
| Sealed record | Present under `artifacts/studio/sort-oe-f0vii89c/sealed/` |
| Independent agreement | `matched` · 256/256 |
| Scientific acceptance | `not_accepted` (no compactness improvement vs seed) |
| Attempt ledger retained | 4 evaluator records |

## Remaining limitations

- Scalar benchmark still uses trusted-evaluator replay (not a second independent implementation).
- Failed LLM generations that never reach the evaluator are still not claimed in the ledger.
- P1 workspace consolidation and comparative LLM-vs-evolution experiments are not part of P0.
- Live improvement over the 28-comparator seed remains unestablished.
