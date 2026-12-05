# Delivery report — Increment 2 (sessions + Blue/Red competition)

**Branch:** `feature/studio-v06-geospatial`  
**Base Increments 0–1 commit:** `ac1af56`  
**Parent review tip:** `f8c43f8`  
**Increment 2 commit SHA:** `db7fb54455d89128dd52ae544608670ebe14eee1`

## Scope delivered

1. Quantitative numerical verification document + analytical reference tests (`docs/maritime_numerical_verification.md`, `tests/test_maritime_analytical.py`).
2. Independent simulation sessions (`sessions.py`, `/api/geo/sessions/*`, `tests/test_session_isolation.py`).
3. Blue / Red scientific environmental prediction competition (MAE, RMSE, bias, wall time, completeness).
4. Map layers: authoritative field, Blue/Red predictions, measurements, residuals, tracer trajectories.
5. Temporal prediction-error chart (RMSE vs lead time).
6. Increment 3/4 preparation inventories (SciPy evolution; OpenEvolve lineage read-only).

## Models (documented, conventional)

| Team | Model ID | Form |
|------|----------|------|
| Blue | `blue_persistence_v1` | Persist last observed (u,v) |
| Red | `red_harmonic_residual_v1` | Least-squares mean + M2-like harmonic with sech² shear |

Predictions are scored against the **synthetic** authoritative field. Not physical ocean validation. Not combat.

## Example competition scores (seeded lab, n_obs=20, horizon=1800 s, obs_seed=7)

| Team | MAE (m/s) | RMSE (m/s) | bias_u (m/s) | bias_v (m/s) | wall_time_s |
|------|-----------|------------|--------------|--------------|-------------|
| Blue | 0.10511 | 0.10511 | −0.10511 | 9.31e−5 | ~2.6e−6 |
| Red | 0.13322 | 0.13963 | −0.12865 | 4.66e−5 | ~1.1e−4 |

On this synthetic case at short horizon, persistence beats the underdetermined harmonic fit — expected when tidal phase change over 30 min is small relative to residual structure. Not a claim of physical superiority.

## Tests executed

| Suite | Result |
|-------|--------|
| maritime + analytical + session + competition + HOLD | **33 passed** |
| Frontend production build | **succeeded** |
| Playwright `studio_smoke.spec.ts` (2 tests, live :8765) | **2 passed** |
| Screenshot | `artifacts/studio/increment_2_screenshot.png` |

## Explicit non-claims

- Passing tests ≠ physically validated environment.
- Competition performance ≠ entity control or combat outcome.
- OpenEvolve lineage inventory does **not** execute program source (HOLD).

## Remaining blockers

1. **Session particle history after seek:** seek restores positions/velocities from recorded frames; full `history_lonlat` trail geometry is not reconstructed from frames (positions match inspector; trail lines may reflect post-seek live history until re-advance).
2. **Increment 3 UI workspace** is inventory/API only — full Evolution panel deferred.
3. **Increment 4 lineage UI** is read-only inventory/API — no interactive diff viewer yet; source execution remains HOLD.
4. **No merge to main** until independent review.
