# EvoStrategy Studio 0.6 — High-Fidelity Evolutionary Simulation Research Workbench

Map-centered computational laboratory preserving the original EvoStrategy architecture:
entity ≠ state ≠ computational model ≠ source artifact ≠ evidence.

## Repository reconciliation (Increment 0)

| Location | Status |
|----------|--------|
| GitHub `main` / `review/phase1a-safety-integrity` | Phase 1A defensive review only — **no geospatial frontend** |
| Local branch `feature/studio-v06-geospatial` | Studio 0.6 frontend + maritime lab (uncommitted / unpushed until requested) |

Historical Phase 0 / 0.1 / 1A evidence is preserved. Generated-code MPE2 HOLD remains in force. CoAgentics is not modified.

## Tracks (independent)

| Track | Clock | Notes |
|-------|-------|-------|
| Geographic Kuroshima Channel lab | simulation timesteps | Synthetic SI-unit passive tracers |
| OpenEvolve math discovery | generations | Independent; not wired to particles |
| SciPy / OpenSpiel reference | independent | Verification-only |

## Maritime environment (Increment 1)

- Fictional **Kuroshima Channel** (cartographic context near Seto Inland Sea: ≈ 133.2°E, 34.4°N)
- Compute CRS: EPSG:32653 local offset; render CRS: EPSG:4326
- Documented synthetic tidal + residual channel flow; constant eddy diffusivity
- Schematic fictional land polygons (not OSM land claims)
- All environmental conditions labeled **SYNTHETIC**

## Single startup path

```bash
cd /path/to/EvoStrategy
./scripts/start.sh
# → http://127.0.0.1:8765/
```

## HOLD

Generated MPE2 candidate evaluation remains closed (`IsolationUnavailableError`). OpenEvolve math discovery is a separate track and does not control geographic entities.
