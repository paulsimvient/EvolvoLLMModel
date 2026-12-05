# Increment 3 & 4 preparation inventory

## Increment 3 — Evolution Dynamics (numerical)

**Source of truth:** `scipy.optimize.differential_evolution` via `/api/math/scipy-baseline` and `/api/math/evolution-inventory`.

**Objective (preserved):**
`f(x,y) = sin(x)·cos(y) + sin(x·y) + (x²+y²)/20` on `[-5,5]²`.

**Recovered fields (live baseline):**
- `generation_history` (callback best objective / convergence)
- `candidate_population` + energies (when SciPy exposes `population`)
- `best_objective`, `median_objective`, `population_diversity`, `nfev`

**Separation:** numerical solver population ≠ OpenEvolve program lineage ≠ maritime competition.

**Planned Evolution workspace UI:** candidate population, generation timeline, objective distributions, best/median, diversity, characteristics, evaluation counts.

## Increment 4 — Executable model lineage (OpenEvolve)

**Source of truth:** `artifacts/phase0/openevolve_*_run/checkpoints/**` via `/api/math/lineage-inventory`.

**Read-only fields recovered:**
- program identity, parent identity, iteration/generation
- code length + `code_sha256`, artifact hash
- recorded metrics; `failed_evaluation` when `runs_successfully < 1`
- structural `complexity` / `diversity` when present

**HOLD:** imported program source is **not** executed.

**Separation:** OpenEvolve artifacts ≠ SciPy DE populations ≠ geographic entity control.
