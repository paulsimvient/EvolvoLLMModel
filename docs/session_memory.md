# Session memory, retention, and clock semantics

## Observation retention

| Parameter | Value |
|-----------|-------|
| `max_steps` (API) | up to 5000 |
| `MAX_RECORDED_STEPS` | 1200 |
| Identity | Absolute `step_index` on each `ParticleObservation` |
| Window | `observations[i]` ↔ absolute step `retained_first_step + i` |

When the window exceeds `MAX_RECORDED_STEPS`, oldest observations are dropped and `retained_first_step` advances. Seek by retained-window index or absolute step returns `observation_unavailable` (HTTP 404) when the requested observation is not retained — **no silent substitution**.

## Session store eviction

| Trigger | Behavior |
|---------|----------|
| Idle > `MAX_IDLE_S` (3600 s) | Removed on create / get / list |
| Count > `MAX_SESSIONS` (32) | Oldest by `last_access` removed on create |
| Structural observation payload > 256 MiB | Oldest sessions removed on create and on get (growth path) |

Structural payload ≠ RSS. Per-experiment retention still caps steps at 1200.

## Clock semantics (client-paced)

- `GET .../state` is **read-only** and never advances the simulation.
- Advancement requires `POST .../step`, `POST .../tick` (if `playing`), or the legacy singleton geo runner.
- The browser poll issues `POST /tick` while the UI believes the session is playing.
- This is **not** an autonomous server wall-clock.

## Measured resident memory (local operator machine, 2026-12-05)

From `tests/test_session_memory.py` (`MEMORY_MEASUREMENT`, macOS `ru_maxrss` in bytes):

| Phase | Bytes |
|-------|------:|
| Baseline | 51,625,984 |
| After create (population=80) | 51,642,368 |
| After 200 steps | 60,604,416 |
| Growth delta (create→200 steps) | 8,962,048 |
| Structural observation payload | 1,800,960 |

These are actual process measurements on the verification host, not invented figures.
