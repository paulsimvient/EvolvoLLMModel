# Increment 13 — Performance measurements

## Environment

| Property | Value |
|----------|-------|
| Machine | Apple Silicon (`arm64`) |
| OS | macOS 26.6.2 (Darwin 25) |
| Memory | 96 GiB (`hw.memsize` = 103079215104) |
| Python (local probe) | 3.14.3 |
| NumPy | 2.3.5 |
| SciPy | 1.17.0 |
| Node | v22.23.2 |
| CI Python (workflow) | 3.12 |

Browser version is recorded in Playwright CI artifacts when Chromium runs.

## Before/after architectural change

**Primary demonstrated bottleneck addressed:** duplicate `simulate()` inside non-homogeneous `study()` (ARCH-13-01).  
No broad speculative optimization performed.

## Measured timings (local Apple Silicon)

Sample sizes reported; medians preferred over over-precise means.

| Operation | n | Median / value | Notes |
|-----------|--:|----------------|-------|
| SciPy DE seed=42, maxiter=10, popsize=12 | 5 | **0.054 s** median (first sample 0.237 s cold-ish) | Temporary artifact directory |
| Fixed collective validation protocol (192 trials) | 1 | **0.445 s** | 29,952 agent states; 160,608 checks; max err 2.84e-14 |
| Archive seal load + overview | 1 | **0.098 s** | Report size **1,040,959 bytes** |
| Frontend production build (`npm run build`) | 1 | **~0.81 s** wall (`vite` ~299 ms) | Bundle JS ~2.24 MB / 680 kB gzip |

### Validation protocol scientific outcomes (same run)

- verified_trials: 192 / 192  
- recorded_agent_states: 29952  
- numerical_checks: 160608  
- maximum_abs_recomputation_error: `2.842170943040401e-14`  
- disagreement↓ / group-error↑ cases: 69  

## Accounting separation (not aggregated)

| Cost class | Example |
|------------|---------|
| Solver objective evaluations | SciPy `nfev` |
| Independent scalar verification | `verify_record` recomputations |
| Reference-grid calculations | Campaign reference N² |
| Derived statistics | Population quantiles / dispersion |
| Serialization / persistence | Canonical JSON + atomic publish |
| Browser rendering | Playwright / React |

Wall-clock time is reported separately from operation counts.

## Deferred

- Code-splitting the large frontend bundle (warning only; not a correctness issue).
- Paginated validation overview payloads (PERF-13-01 accepted limitation).
