# Increment 13 — Architecture audit

**Baseline tip:** `98258f2c3e6ac306ff085885aea0c28fb5ed0803` (`feature/studio-v06-geospatial`)  
**Machine-readable inventory:** `artifacts/studio/increment_13_inventory.json`  
**Issue register:** `docs/increment_13_issues.json`

## Scope

Consolidate twelve increments into a coherent research platform. No sixth workspace, no new simulation engine, no CoAgentics changes, generated-code HOLD intact, `main` untouched.

## Inventory summary (measured)

| Area | Count | Source lines |
|------|------:|-------------:|
| Python modules under `src/evostrategy` | 37 | 7010 |
| TypeScript/React under `frontend/src` | 20 | 3694 |
| Documented FastAPI route bindings | 56 | — |

Largest studio modules (LOC):

| Module | Lines | Responsibility |
|--------|------:|----------------|
| `evolution_experiments.py` | ~660 | SciPy DE run/record/load/compare |
| `lineage_inventory.py` | ~592 | Historical OpenEvolve inventory (inert) |
| `app.py` | ~371 | FastAPI composition / HOLD gate |
| `math_discovery.py` | ~303 | HOLD + disabled discovery |
| `collective_validation.py` | ~218 | Fixed 192-trial protocol |
| `evidence_integrity.py` | ~206 | Hash, seal, schema |
| `collective_archive.py` | ~197 | Read-only validation archive |
| `collective_diversity.py` | ~181 | Diversity study + compare |

Frontend workspaces: Agents (`CollectiveWorkspace`), World (`MapWorkbench` + panels), Evolution, Program lineage, Analysis (comparison / campaigns / validation surfaces).

## Dependency notes (13B)

- **No circular Python imports** among `collective_*`, `campaigns`, `evolution_experiments`, `evidence_integrity`, `math_verification`.
- `collective_diversity` → `collective_game.simulate` only for homogeneous control (post-fix).
- `campaigns` → `evolution_experiments` + `math_verification` for sealed trial execution and inspection.
- `collective_archive` imports evidence primitives only; patches in tests confirm it never calls `run_protocol` or `study`.
- Frontend Analysis surfaces share one workspace; World/Evolution/Lineage remain independent clocks.

### Duplication findings

| Finding | Decision |
|---------|----------|
| ARCH-13-01: `study()` always called `simulate()` | Fixed — diverse conditions skip duplicate v1 loop |
| Scalar objective in NumPy (solver) vs stdlib (verifier) | **Preserve** — independent recomputation requires separate implementation |
| Campaign vs evolution inventory listing | Intentional separation (campaign lifecycle vs free experiments) |

### Speculative refactors deferred

- Splitting `evolution_experiments.py` further without a demonstrated defect.
- Introducing a new model-registry framework (metadata consolidated in inventory JSON + this audit).
- Distributed campaign resume / job queue.

## Model registry (13C) — consolidated identities

| Stable identity | Version | Implementation |
|-----------------|---------|----------------|
| `collective_estimation_fixed_v1` | v1 | `collective_game.py` |
| `collective_estimation_diversity_v2` | v2 | `collective_diversity.py` |
| `collective_validation_protocol_v1` | v1 | `collective_validation.py` |
| `synthetic_kuroshima_channel_tracer_v1` | v1 | `geo/maritime_lab.py` |
| `blue_persistence_v1` / `red_harmonic_residual_v1` | v1 | `geo/competition.py` |
| `fm_sin_cos_quad_v1` | v1 | evolution + `math_verification.scalar_objective` |
| SciPy DE population records | `evo_population_v2` / `evo_evidence_v1` | `evolution_experiments.py` |
| OpenEvolve historical families | archive | `lineage_inventory.py` |

Model identity ≠ experiment_id ≠ artifact content hash ≠ git revision.

## State ownership

| Domain | Owner | Persistence |
|--------|-------|-------------|
| Geographic session | `sim_control` / maritime lab | In-memory session with retention limits |
| Numerical experiment | `evolution_experiments` | `artifacts/studio/evolution/*.json` sealed |
| Campaign | `campaigns` | Per-campaign directory sealed children |
| Collective live study | `collective_routes` | Ephemeral request/response |
| Validation archive | `collective_archive` | Read-only sealed reports |
| Program lineage | `lineage_inventory` | Historical filesystem artifacts |

## Historical artifacts retained

OpenEvolve program trees, prior evolution best-only records, maritime analytical notes, and sealed validation reports remain. Nothing deleted for “cleanup.”

## Remaining architectural complexity

`app.py` still composes many routers; Analysis hosts three scientific surfaces; lineage parsing is intentionally structural-only. Complexity is documented rather than eliminated where semantics would risk silent change.
