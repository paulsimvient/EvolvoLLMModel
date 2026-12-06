# Increment 5 — Computational Evolution Dynamics and Scientific Analysis

**Branch:** `feature/studio-v06-geospatial`  
**Baseline tip:** `25824a25a09db93594377d8530220e3ae3e602d6`  
**Baseline CI:** 47587814023  
**Increment 5 commit:** `cc5bd3b9b13de3715bf9416055ac7018b4ef8923`

## Scope

- SciPy `intermediate_result` callback records copied per-generation populations.
- Versioned schema `evo_population_v2`; legacy best-only records remain readable.
- Evolution workspace centered on selected-generation population (no terminal substitution).
- Independent numerical experiment comparison (quality / cost / convergence separated).
- Lineage inspector distinguishes parse, recorded execution, evaluation, improvement, validation.
- Analysis workspace for recorded mathematical comparison with independent clocks.
- HOLD preserved; no CoAgentics / main merge / new app.

## Dependency versions (measured)

- numpy **2.5.5**
- scipy **1.18.1**

## Reference experiment (seed=42, maxiter=10, popsize=12, polish=false)

| Field | Value |
|---|---|
| Final objective | −1.5172613749182375 (unchanged vs prior) |
| nfev | 264 |
| Callback generations | 10 |
| Population snapshots | 10 |
| Candidate observations | 240 |
| Terminal population | 24 |
| callback_mode | `intermediate_result` |
| Native iterations | 1…10 (first completed gen is nit=1, not unevaluated initial) |

## Screenshots

- `artifacts/studio/increment_5_evolution_screenshot.png`
- `artifacts/studio/increment_5_analysis_screenshot.png`

## Known limitations

- SciPy callback arity must be 1 for `intermediate_result`; a 2-arg signature forces legacy best-only.
- Candidate identity remains generation-scoped; no ancestry is invented.
- Independent scientific acceptance is **not** claimed from CI passage.
