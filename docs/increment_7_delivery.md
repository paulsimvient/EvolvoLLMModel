# Increment 7 — Simulation Experience and Scientific Visualization

**Branch:** `feature/studio-v06-geospatial`  
**Baseline tip (with Inc 6A/6B):** `c8643512a97e9f98b82280a2976451dd54debb5a`  
**Increment 7 commit:** `861dfc69b391481b0f7a2cc6d01d8b78ae32aedb`  
**Preserved:** Increment 6A `5c562c7`, Increment 6B `c864351` (fast-forward reconciled)

## Objective

Make EvoStrategy understandable as an interactive scientific simulation: coherent cartography, structured inspectors, experiment narratives, selective trajectories, and stale-frontend prevention.

## Frontend build

- Bundle: `frontend/dist/assets/index-CqnkU4y2.js`
- Build ID: `c864351-mxb4r3lx` (git short SHA + build stamp; shown in UI)
- `scripts/start.sh` rebuilds when `frontend/src` is newer than `dist/index.html`

## Key UX changes

- Local dark maritime basemap (no demotiles peach land)
- Design tokens: ocean `#020913`, land `#303B40`, coast `#59686F`, field `#428C9F`, selected `#E9C67E`, Blue/Red predictions
- Map legend; schematic land labeled presentation-only
- Trajectories default to **selected tracer only**
- Competition layers off by default
- Structured World / Evolution / Analysis inspectors (JSON behind diagnostics toggle)
- Research-question narratives on all four workspaces
- Consistent workspace navigation + experiment header

## Tests

| Suite | Result |
|---|---|
| `test_evidence_integrity` + `test_math_verification` + evolution + HOLD | **18 passed** |
| Playwright `studio_smoke.spec.ts` | **8 passed** |

## Screenshots

- `artifacts/studio/increment_7_world_screenshot.png`
- `artifacts/studio/increment_7_evolution_screenshot.png`
- `artifacts/studio/increment_7_lineage_screenshot.png`
- `artifacts/studio/increment_7_analysis_screenshot.png`

## Measured performance (local)

- `GET /api/geo/state` mean ~few–tens of ms (sampled at Studio restart)
- Playwright full suite ~6–7 s (8 tests, live :8765)

## Remaining limitations

- Outstanding Increment 6 campaign/laboratory UI features still incomplete where not present in sealed artifacts
- Canvas fallback remains for environments without MapLibre WebGL
- Independent scientific acceptance is **not** claimed from CI or screenshots
- Demotiles removed by default; external real basemap is not restored in this increment
