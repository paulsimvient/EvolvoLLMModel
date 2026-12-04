# Known Limitations — Phase 0

## Verified / observed

1. OpenEvolve (and most open engines) lack strong execution isolation.
2. Local `qwen2.5-coder:7b` failed SEARCH/REPLACE discipline (0/3 valid diffs); full rewrite produced invalid `basinhopping` calls — no fitness improvement under 3-iteration budget.
3. Public AlphaEvolve `/src` is Gemini-only and minimal vs paper system.
4. OpenAlpha_Evolve is lightly tested and maintenance-stale relative to OpenEvolve/Shinka.
5. LEAR team-level evolution is not implemented; NetLogo runtime not portable.
6. EvoControl repo does not contain the evolution engine (depends on `evotoolkit`).
7. Docker daemon unavailable during Phase 0 — container security paths unexecuted.
8. Commercial LLM APIs unavailable — remote model quality not measured.
9. CodeEvolve matched bake-off vs OpenEvolve **not** executed on EvoStrategy tasks.
10. Mutation Without Variation: LLM-only mutation tends to collapse structural diversity — hybrid operators required later.

## Engineering assumptions (unverified)

- MiniGrid wrappers will satisfy resource-collection requirements with minimal custom code.
- Ollama + stronger coder models (or remote APIs) will produce valid diffs at useful rates for Phase 1.
- Hardened Docker on Apple Silicon Desktop will be acceptable latency-wise.

## Deferred functionality

UI, multi-agent, continual learning demos, RL baselines, meta-operator adaptation, distributed evaluation.


## Amendment v1.1 additions

11. Li et al. results are single-trajectory, human-distilled, tabular-baseline-only, and limited to <~350k info-state games.
12. VAD/WOP/SHOR/PM are **not** available as verified OpenSpiel packages; unofficial GitHub stub is unusable.
13. Exact exploitability does not scale to large wargames; claims must stay scoped.
14. CSRO is highly relevant but not yet assessed at source-implementation depth equal to OpenSpiel/OpenEvolve.
15. Predictive CFR+ / DPCFR+ / HS-PCFR+: no dedicated OpenSpiel modules found; unavailable unless separately sourced/reimplemented.


## Amendment v1.2

16. Demonstrator centers on abstract swarm games; OpenSpiel-primary product path from v1.1 is narrowed to verification.
17. MPE package split (PettingZoo → MPE2) adds dependency tracking burden.
18. CoAgentics integration is interface-designed only; runtime bridge unbuilt.
