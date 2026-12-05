# Increment 2A — Corrective engineering delivery

**Reviewed baseline:** `f69e8bb19458789616ded6c39e2287d4441dccb4`  
**Branch:** `feature/studio-v06-geospatial`  
**Disposition before this increment:** scientific acceptance withheld  
**Corrective tip SHA:** `716938ca5e222cf43a52125e17d2d2b9f39f5963`

## Finding closure matrix (R01–R15)

| ID | Severity | Closure |
|----|----------|---------|
| R01 | Critical | **Closed** — canonical `ParticleObservation` frozen tuples; trails reconstructed; mutation test asserts identity preserved |
| R02 | High | **Closed** — `seek_frame` sets presentation cursor only; live particles/clock unchanged |
| R03 | High | **Closed** — `u_integration_*` vs `u_observed_*` recorded with explicit temporal semantics |
| R04 | High | **Closed** — design-matrix rank reported; underdetermined fits excluded from ranking; `scientifically_interpretable=false` |
| R05 | High | **Closed** — competition samples + truth + field snapshot under `lab._lock`; stable `competition_id` / `observation_frame_index` |
| R06 | High | **Closed** — production integrator tests (constant/zero advection, κ=0) + identity checks labeled separately |
| R07 | High | **Closed** — compact observation store; static boundary/land; `MAX_RECORDED_STEPS`; session byte budget |
| R08 | Medium | **Closed** — docs/API: absorbing clip (not reflection) |
| R09 | Medium | **Closed** — `diffusion_scale_1d_m` / `diffusion_scale_2d_rms_m`; age-0 scale is 0 |
| R10 | Medium | **Closed** — GET `/state` read-only; advance via POST `/tick` or step/play runner |
| R11 | Medium | **Closed** — inspector particle detail refreshed after geo/step/seek |
| R12 | Medium | **Closed** — MapLibre signatures include `experiment_id` + mode + step |
| R13 | Medium | **Closed** — geo epoch guards discard stale async responses |
| R14 | Medium | **Closed** — Playwright asserts session Step increments, Pause blocks tick, reset changes experiment_id |
| R15 | Release | **Closed** — `/api/math/discover` returns 403 HOLD; `start_job` raises; archives remain read-only |

## Numerical verification (production integrator)

| Test | Measured error | Tolerance |
|------|----------------|-----------|
| Constant advection κ=0, 4×30 s | exact (0 within float) | `< 1e-12` m |
| Zero flow κ=0, 10 steps | 0 | exact |
| Constant velocity 150 s | `< 1e-12` m | `< 1e-12` |
| Projection round-trip (center) | ~`1e-9` m | `< 0.05` m |
| RNG Var vs `2κΔt` (N=4000) | rel ~0.016 | `< 0.25` |

**Not claimed:** physical oceanographic validation of the synthetic field.

## Memory (structural observation payload)

Representative benign workload (population=80, 200 steps) — measured:

| Metric | Value |
|--------|-------|
| Recorded steps | 201 |
| Approx observation numeric payload | **1,800,960 bytes (~1.72 MiB)** |
| Session budget | 256 MB total structural estimate |
| Max recorded steps / experiment | 1200 |

## Tests executed (local)

| Suite | Result |
|-------|--------|
| HOLD + observation + session + competition + maritime + analytical | **45 passed** |
| Frontend production build | **succeeded** |
| Playwright live (3 tests) | **3 passed** |
| Screenshot | `artifacts/studio/increment_2a_screenshot.png` |
| `/api/math/discover` | **403 HOLD** |
| GitHub Actions | workflow `studio-corrective.yml` added on feature branch (run refs after push) |

## Competition interpretation revision

Same-time observations make the Red harmonic design matrix rank-1. Red scores may still be computed for transparency but are marked **not scientifically interpretable** and are **excluded from ranking**. Blue persistence remains interpretable under this observation design.

## Remaining scientific limitations

- Synthetic laboratory field only; schematic land not in numerical domain.
- Absorbing clip boundary, not physical coastline.
- Diffusion scales are homogeneous-model scales, not estimated uncertainty.
- Inc 3/4 UI workspaces still preparatory.
- Generated-code / OpenEvolve execution HOLD remains in force.
- Independent acceptance still withheld pending reviewer re-inspection.
