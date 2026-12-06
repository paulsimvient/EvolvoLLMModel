# Increment 14 — Unified computational learning laboratory (delivery)

## Baseline

| Item | Value |
|------|-------|
| Branch | `feature/studio-v06-geospatial` |
| Prior tip (pre this delivery) | `39398d7` (includes structural IDE / robot lab increments) |
| Final SHA | `5f9541950b68afe1f0d755d2128be5ade5c90b63` |
| ADR | ADR-015 |
| HOLD | intact |
| main / CoAgentics | unchanged |
| CI | https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47672987685 (all three jobs green) |

## Delivered

1. **ADR-015** + [`docs/increment_14_design.md`](increment_14_design.md) + protocol manifest JSON.  
2. **Sealed representation protocol** `representation_structure_v1`: \(A=a+bx\) vs \(B=a+bx^2\) on \(y=x^2\), NumPy fit + stdlib verify, evidence graph, load-time reseal rejection.  
3. **Three perspectives** (Experiment World / Computational Engineering / Experimental Evidence) with protocol picker; legacy `nav-*` ids preserved.  
4. Existing protocols mounted under the shell (collective, geographic, SciPy, lineage IDE, sensing).  
5. Default landing: representation problem World with auto-run sealed comparison.

## Scientific expectations (regression)

| Metric | A | B |
|--------|--:|--:|
| Parameters | 2 | 2 |
| Train RMSE | ≈ 1.673 | ≈ 0 |
| Held-out RMSE | 1.25 | ≈ 0 |

Establishes structure effect under matched parameter count. Does **not** establish evolutionary discovery of B.

## Acceptance

**Accept with limitations** for the synthetic representation demonstrator within the unified lab shell. Historical lineage IDE and robot lab remain supporting protocols, not geographic/robot learning claims.
