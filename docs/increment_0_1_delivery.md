# Delivery report — Increments 0 & 1

**Date:** 2026-12-05  
**Branch:** `feature/studio-v06-geospatial`  
**Base:** `review/phase1a-safety-integrity` @ `f8c43f8`  
**Commit SHA:** (local uncommitted work — SHA after first commit on this branch)

## Git reconciliation

- GitHub visible branches still lack the geospatial frontend.
- Local uncommitted Studio 0.4→0.6 work consolidated on `feature/studio-v06-geospatial`.
- CoAgentics not modified.
- Historical artifacts under `artifacts/phase0*` preserved.
- Generated-code HOLD preserved.

## Components implemented

### Increment 0
- Identified local application: `src/evostrategy/studio/` + `frontend/`
- Blank-screen defect addressed (MapLibre demotiles + canvas fallback + layout/resize)
- Single startup: `./scripts/start.sh`
- Playwright smoke against live backend

### Increment 1
- Dark maritime aesthetic (directive color tokens)
- Fictional Kuroshima Channel maritime lab (`maritime_lab.py`)
- SI units, documented synthetic flow, uncertainty field
- Schematic landmask + study boundary GeoJSON
- Authoritative backend state; frontend renders only
- Projection roundtrip + deterministic seed + replay tests

## Dependency versions (verified imports)

| Package | Version |
|---------|---------|
| Python | 3.12.13 |
| openevolve | 0.4.1 |
| numpy | 2.5.5 |
| scipy | 1.18.1 |
| pyproj | 3.8.0 |
| pettingzoo | 1.28.0 |
| mpe2 | 1.2.0 |
| fastapi | 0.165.2 |
| maplibre-gl | 4.7.1 |
| react | 19.x |
| vite | 8.x |
| zustand | 5.x |
| echarts | 6.x |
| Node | 22.23.2 |

## Tests

## Tests executed (2026-12-05)

| Suite | Result |
|-------|--------|
| `tests/test_maritime_lab.py` + estuary + execution_hold | **16 passed** |
| Playwright `frontend/tests/studio_smoke.spec.ts` | **1 passed** |
| Frontend production build | **succeeded** |

## Browser evidence

Screenshot: `artifacts/studio/increment_0_1_screenshot.png`

## Numerical verification highlights

- Projection roundtrip error < 0.05 m (acceptance tolerance)
- Deterministic seed reproducibility: positions match across independent labs
- Replay seek restores recorded frame coordinates
- Field velocity finite; centerline residual matches documented RESIDUAL_M_S
- Particles carry no source_code; `coupled_to_openevolve=false`


## Known limitations

- Global lab singleton still shared across browser clients (session isolation deferred).
- Blue/Red scientific competition not yet implemented (Increment 2).
- Evolution Dynamics / OpenEvolve lineage UI not yet implemented (Increments 3–4).
- Demotiles basemap is cartographic context only; fictional land is schematic.
- OpenEvolve live discovery is available via API but not claimed as continuous background evolution.
- Generated MPE2 HOLD unchanged.

## Remaining blockers

- Unpushed local frontend (requires explicit push authorization).
- Independent OpenPGP / G10 review outstanding (Phase 1A).
- Generated-code execution HOLD.
