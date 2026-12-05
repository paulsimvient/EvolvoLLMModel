# Increment 2B — Targeted corrective closure

**Baseline tip:** `b477fb0d90ce037f518498ae108c3b3020d88058`  
**Branch:** `feature/studio-v06-geospatial`  
**Commit SHA:** 9a9053fe698f86bf2851da38dbc76fe38d258cfb

## Scope (narrow)

Observation retention identity; session memory measurement/docs; inspector stale-selection guard; client-paced clock documentation; incomplete competition status; CI Playwright against a live Studio.

## Measured memory (macOS local, `ru_maxrss`)

| Phase | RSS bytes |
|-------|-----------|
| Baseline | ~51.6e6 |
| After session create (pop=80) | ~51.6e6 |
| After 200 steps | ~60.6e6 |
| Growth delta | ~8.96e6 |
| Structural observation payload | 1,800,960 |

## Tests

| Suite | Result |
|-------|--------|
| Unit (HOLD, integrity, retention, session, memory, competition, maritime, analytical) | **52 passed** |
| Playwright live (3) | **3 passed** |
| Screenshot | `artifacts/studio/increment_2b_screenshot.png` |
| Frontend build | **succeeded** |

## Known limitations

- Independent scientific acceptance still pending.
- Structural budget ≠ RSS; RSS is platform-dependent.
- OpenEvolve execution HOLD unchanged.
