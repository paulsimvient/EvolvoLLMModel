# MPE2 `simple_tag` — Environment Integrity Notes

**Selected for Phase 1:** `mpe2.simple_tag_v4` via PettingZoo Parallel API.  
**Do not modify underlying mechanics** for initial learning experiments.

## What it is

Abstract **pursuit-and-evasion** particle environment (not a comprehensive attack-and-defend model).

Default roles (verified in integration smoke):

| Agent id pattern | Obs dim | Action space | Role (env-defined) |
|------------------|---------|--------------|--------------------|
| `adversary_*` | 16 | Discrete(5) | Pursuers / “adversaries” |
| `agent_*` | 14 | Discrete(5) | Evader(s) |

Asymmetry is **environment configuration**, not evidence of learned intelligence.

## Configurable (use carefully)

Populations, obstacles, episode length (`max_cycles`), observation-related parameters (see MPE2 docs). Document any non-default config in experiment artifacts **before** runs.

## Semantics to document per experiment

1. Observation vector meaning (relative entity features; **not** realistic sensing)
2. Action meanings (discrete move / noop style; not physical actuation)
3. Reward: relatively simple capture/collision-style signals — higher score ≠ sophisticated collective behavior
4. Termination / truncation (`max_cycles`, captures as implemented by MPE2)
5. Seed handling (`reset(seed=...)`)
6. Known limitations (below)

## Limitations (must remain visible in results interpretation)

- Pursuit-evasion, not full attack-defend doctrine
- Asymmetric capabilities by design
- Observability is configurable; defaults must not be sold as realistic limited sensing
- Simple rewards
- **No real-world applicability**
- No native rich communication / bandwidth model

## Modification boundary

Environment + evaluator are **immutable** to evolutionary edits. Only designated strategy artifacts / EVOLVE-BLOCK regions may change.
