# Increment 13 — Scientific review

**Baseline tip:** `98258f2c3e6ac306ff085885aea0c28fb5ed0803`  
**Environment (local audit host):** Darwin arm64, Python 3.14.3, NumPy 2.3.5, SciPy 1.17.0

## Collective models (13D)

### Homogeneous `collective_estimation_fixed_v1`

- Synchronous updates; fixed 12-agent ring; persistent identities `A01`–`A12`.
- Convex weights on prior belief, neighbor mean, private observation, optional public clue.
- Beliefs clipped to [0, 100]; private/public observations clipped similarly.
- Replay: same seed + action prefix ⇒ identical frames (`tests.test_collective_game`).

### Homogeneous discussion invariant

When actions are discuss-only, initial beliefs equal private observations, and the network is the specified symmetric ring, the group mean is analytically conserved under the balanced update.

**Independent check (this increment):** seeds `0..31`, actions `["discuss"]×12` → **32/32** conserved within `1e-10`.

### Diversity study `collective_estimation_diversity_v2`

- Matched RNG draws across conditions for seed/action prefix.
- Homogeneous control still bit-matches v1 via `simulate()`.
- Diverse conditions no longer re-run the full v1 simulator (ARCH-13-01).
- **Limitation retained:** `diverse_quality` changes average pre-clipping observation variance *and* heterogeneity — do not interpret that contrast as pure heterogeneity isolation.

### Metric distinctions (do not conflate)

| Quantity | Meaning |
|----------|---------|
| Mean individual absolute error | Average |belief − truth| |
| Group absolute error | |mean(belief) − truth| |
| Disagreement | Spread of beliefs |
| Computational model diversity | Fixed rule heterogeneity |
| Observation-quality mix | Heterogeneous private noise scales |

Reduced disagreement is **not** improved accuracy. Increment 11 recorded **69** cases where disagreement decreased while group error increased (tolerance `1e-10`).

## Independent validation protocol (13E)

Fixed protocol reference expectations (not hard-coded into runtime results):

| Quantity | Reference |
|----------|-----------|
| Seeds | 32 predefined |
| Conditions | 3 |
| Observation schedules | 2 |
| Trials | 192 |
| Agent-state observations | 29,952 |
| Numerical checks | 160,608 |
| Max abs discrepancy | ~2.84e-14 (≪ 1e-10) |
| Counterexamples (↓ disagreement, ↑ group error) | 69 |

**RNG limitation:** production models and the independent reference share Python `random.Random` semantics. Mathematical update recomputation is independent of the NumPy solver path; random generation is not independently reimplemented. Documented, preserved.

## Mathematical evolution (13H)

Objective `fm_sin_cos_quad_v1`:

\[ f(x,y)=\sin x\cos y+\sin(xy)+(x^2+y^2)/20 \]

Bounds \(x,y\in[-5,5]\). Reference config: seed 42, maxiter 10, popsize 12, polish false.

**Reproduced this increment (temporary artifact dir):**

| Observation | Value |
|-------------|------:|
| Final objective | `-1.5172613749182375` |
| Solver evaluations (`nfev`) | 264 |
| Recorded generations | 10 |
| Candidates/generation | 24 |
| Generation candidate observations | 240 |
| Terminal candidate observations | 24 |
| `verify_record` status | `verified` |
| Max abs objective recompute error | `0.0` |
| Wall time (local) | ~0.24 s |

Legacy best-only records remain readable without inventing populations (`load_time_numerical_check=not_applicable`).

## Evidence integrity (13F)

Distinctions enforced:

1. **Content integrity** — SHA-256 of canonical JSON excluding the hash field.
2. **Schema validity** — `evo_evidence_v1` + `evo_population_v2` requirements.
3. **Numerical consistency** — independent scalar recomputation on load (EVID-13-01).
4. **Observation completeness** — missing populations → partial/failed verification.
5. **Historical authenticity** — not claimed by hash.
6. **Empirical validity** — not claimed by synthetic models.

New adversarial regressions: resealed inconsistent objectives rejected; missing `evidence_schema` on population-bearing records rejected (no silent legacy downgrade).

## Validation archive (13G)

`collective_archive` reconciles trial inventory, frame metrics, aggregates, and counterexample counts **without** simulation. UI layers:

1. Verified when originally recorded.
2. Checked while loading the archive.
3. Still unverified (authenticity / empirical scope).

## Geographic benchmark (13J)

Maritime Kuroshima laboratory remains a **passive synthetic** environmental verification benchmark. Schematic basemap geometry ≠ physically modeled terrain. No coupling to evolved or generated programs.

## OpenEvolve lineage (13K)

Archived programs are inert text. Parse status ≠ execution. Successful historical evaluation ≠ Studio scientific validation. **HOLD** on `/api/math/discover` (403) remains.

## Campaigns (13I)

Protocols sealed before execution; budgets enforced; duplicate execution prevented; failed trials inspectable; interrupted campaigns not auto-resumed (documented). Read paths do not launch solvers. Accounting separates solver nfev, scalar checks, reference-grid evaluations, and wall time.
