# Increment 3 — Evolution Dynamics workspace delivery

**Branch:** `feature/studio-v06-geospatial`  
**Baseline tip (pre-Inc3):** `da10e339d75cded938a635d3b253b27535dd3b19` (Increment 2B)  
**Increment 3 commit:** `0d5e15b1693077dd99384eb678877619b9ed6ae3`

## Scope delivered

First-class **Evolution** workspace inside the existing React Studio (World / Evolution / Program lineage / Analysis navigation).

| Requirement | Status |
|---|---|
| SciPy DE recorded experiments with actual callback generations + terminal population | Done |
| Inventory does not run solver | Done (`execution.inventory_runs_solver: false`) |
| Explicit run via `POST /api/evolution/run` | Done |
| Characteristic histories with documented definitions/units | Done |
| Contour + population overlay, generation timeline, play/pause/step, candidate inspector, export | Done |
| No fabricated per-generation full populations / ancestry | Done |
| Distinct from OpenEvolve program lineage | Done |
| No CoAgentics / main / CUI / new app | Preserved |

## Files changed (this increment)

- `src/evostrategy/studio/evolution_experiments.py` (new)
- `src/evostrategy/studio/evolution_inventory.py`
- `src/evostrategy/studio/math_discovery.py` (scipy baseline → persist recorded experiment; inventory no longer computes)
- `src/evostrategy/studio/app.py` (evolution APIs)
- `frontend/src/App.tsx`, `panels/HeaderBar.tsx`, `styles.css`
- `frontend/src/workspaces/EvolutionWorkspace.tsx` (+ Analysis/Lineage stubs)
- `frontend/tests/studio_smoke.spec.ts`
- `tests/test_evolution_experiments.py`
- `.gitignore` (`artifacts/studio/evolution/`)
- `artifacts/studio/increment_3_evolution_screenshot.png`
- `docs/increment_3_delivery.md`

## Dependency versions (measured)

- numpy **2.5.5**
- scipy **1.18.1**

## Actual computational result (seed=42, maxiter=10, popsize=12)

| Field | Value |
|---|---|
| experiment_id | `20261206T000156Z-07ac1eeb` |
| best objective | −1.5172613749182375 |
| nfev | 264 |
| nit / callback generations | 10 / 10 |
| terminal population size | 24 |
| wall_time_s | 0.0043 |
| termination | success=false — Maximum number of iterations has been exceeded |
| population_dispersion_terminal | 0.3889 (mean pairwise Euclidean distance in (x,y)) |

## Tests executed

| Suite | Result |
|---|---|
| `tests.test_evolution_experiments` | **5 passed**, 0 failed, 0 skipped |
| Playwright `studio_smoke.spec.ts` (live :8765) | **4 passed**, 0 failed, 0 skipped |

## Screenshot

`artifacts/studio/increment_3_evolution_screenshot.png`

## Known limitations

- SciPy DE callback exposes **best vector only** per generation; full population is recorded only at termination when SciPy provides `population` / `population_energies`.
- Candidate identity is scoped to the terminal snapshot — no persistent ancestry is claimed.
- Program lineage workspace is a stub until Increment 4.
- Independent scientific acceptance of the maritime track remains pending (unchanged).
