# Architecture Amendment v1.2 — Multi-Agent Swarm Simulation and Learning

**Date:** 2026-12-04  
**Status:** Phase 0 architectural extension (pending review). Does **not** authorize Phase 1 or CoAgentics integration.  
**Supersedes:** OpenSpiel-as-primary-simulation priority from v1.1 for the **technology demonstrator**. OpenSpiel remains the **game-theoretic verification** stack (v1.1 retained).

---

## 1. Clarified project objective

EvoStrategy is an **independent** multi-agent swarm learning and simulation **component**, intended for **eventual** integration into CoAgentics.

| Is | Is not |
|----|--------|
| Reusable adaptive agent intelligence component | General-purpose evolutionary optimization platform |
| Abstract attack-and-defend / collective-behavior demonstrator | Academic novelty project |
| Executable strategy evolution for swarms | Months spent optimizing poker solvers as the product |
| Independent repo during development | CoAgentics modifications in this phase |

**Hard constraints:** Abstract, non-operational simulations only. No real-world targeting, weapons employment, operational military planning, or autonomous engagement capabilities.

**Runtime invariant (unchanged):** Swarm agents execute validated policies **without** LLM inference. LLMs remain in the separate learning/evolution environment. One shared evolution process serves many agents via strategy versions / group membership—not one LLM per agent.

---

## 2. Environment selection (bounded evaluation)

### Comparison (verified 2026-12-04, Apple Silicon arm64)

| Technology | Role | Priority | License | Apple Silicon | Parallel multi-agent | Fit for abstract spatial swarm | Notes |
|------------|------|----------|---------|---------------|----------------------|--------------------------------|-------|
| **PettingZoo + MPE2** | Simultaneous multi-agent API + small particle attack/defend envs | **Very high (primary sim)** | MIT (Farama) | **Verified** | Parallel API | **Best initial foundation** | MPE moved to `mpe2` package; `simple_tag` / `simple_adversary` match attack–defend demos |
| **MAgent2** | Large-population grid battles | **High (scale track)** | MIT | **Verified** | `parallel_env` | Excellent for large N | `adversarial_pursuit`, `battle`; 75–495 agents in smoke |
| **OpenSpiel** | Exact game-theoretic verification (CFR/PSRO/exploitability) | **High (verification)** | Apache-2.0 | Verified (v1.1) | Simultaneous games exist | Weak as primary swarm grid | Capture-the-flag / laser-tag / Markov soccer exist but exact eval does not scale to swarm N |
| MiniGrid | Single-agent grid benchmarks | Low | Apache-2.0 | OK | No native swarm | Poor for swarm demo | Keep only if needed for tiny unit tests |
| Mesa | General ABM | Evaluate later | Apache-2.0 | OK (`3.5.4`) | Custom | Flexible but more DIY | Avoid as primary unless PZ/MAgent2 fail |
| LEAR / NetLogo | Behavioral evolution patterns | Pattern reuse only | Unclear LICENSE | N/A as core | NetLogo | Wrong runtime for EvoStrategy core | Reuse prompts/verifier ideas, not engine |
| CoAgentics | Future host | Future | — | — | — | — | **Do not modify now** |

### Smoke results (actual)

| Env | Agents | Result |
|-----|--------|--------|
| MPE2 `simple_spread_v4` | 3 | 50 steps ~0.006 s; seed reset deterministic |
| MPE2 `simple_adversary_v3` | 3 | 50 steps ~0.004 s; deterministic |
| MPE2 `simple_tag_v4` | 4 | 50 steps ~0.010 s; deterministic |
| MAgent2 `adversarial_pursuit` | 75 | 40 steps ~0.007 s |
| MAgent2 `battle` | 162 | 40 steps ~0.016 s |
| MAgent2 `battle` map_size=45 | large | 20 steps ~measured in log |
| MAgent2 `gather_v5` | 495 | 40 steps ~0.041 s |

Logs: `artifacts/phase0/pz_magent_smoke.txt`. Versions: PettingZoo 1.28.0, MAgent2 0.3.5, MPE2 1.2.0.

### Decision

| Layer | Choice |
|-------|--------|
| **Primary Phase 1 demonstrator environment** | **PettingZoo Parallel API + MPE2** abstract competitive particle games (`simple_tag` / `simple_adversary` family), optionally a **thin custom ParallelEnv** if team roles / fog-of-war need clearer attack–defend semantics |
| **Scale / large-population track** | **MAgent2** (`adversarial_pursuit`, `battle`) after small-N demo works |
| **Learning-algorithm verification (L3)** | **OpenSpiel** (unchanged from v1.1) |
| **Not selected as primary** | OpenSpiel spatial games, MiniGrid, Mesa, NetLogo |

**Rationale:** Smallest stack that gives simultaneous observations/actions, partial observability, heterogeneous roles, cheap local execution, and 2D visualization hooks—without building a new sim engine or centering the product on poker exploitability.

---

## 3. Proposed initial abstract multi-agent environment

**Name (working):** EvoStrategy Swarm Demo v0 — *Abstract Pursuit–Evade / Attack–Defend*

**Base:** MPE2 `simple_tag_v4` (and/or `simple_adversary_v3`) under PettingZoo Parallel API.

**Properties to demonstrate:**

- Two teams (pursuers / evaders or attackers / defenders) — abstract tokens only
- Continuous or discrete 2D space with boundaries
- Local / limited observations per agent
- Simultaneous steps
- Heterogeneous policies by role and/or evolved specialization
- Seeded reset for replay
- Collective metrics: capture rate, survival time, team return, dispersion/cohesion proxies

**Deferred:** Communication channels with bandwidth limits (schema stub only in Phase 1); large MAgent2 maps; fictional crisis overlays.

**Prohibited content:** Real weapons, targeting of real entities, ops planning, engagement autonomy.

---

## 4. Proposed agent representation

```text
Agent
  id: string
  team / group_id: string
  role: enum
  pose / position: bounded state
  local_observation: schema-versioned
  memory: bounded dict (size-capped)
  policy: StrategyRef { strategy_id, version, content_hash }
  performance: rolling metrics (individual)
  history_ref: optional evidence pointer
```

**Execution interface (L1):**

```python
def select_action(observation, memory, available_actions, rng) -> (action, memory)
```

- No network / no LLM in the call path
- Shared strategy versions across many agent instances (swarm-cheap)
- Per-agent memory and identity remain distinct

---

## 5. Revised component architecture

```text
                    ┌─────────────────────────────┐
                    │ Integration boundary (JSON   │
                    │ schemas / events) ───────────│──► future CoAgentics
                    └──────────────▲──────────────┘
                                   │
         ┌─────────────────────────┼─────────────────────────┐
         │                         │                         │
 ┌───────▼────────┐      ┌─────────▼─────────┐     ┌─────────▼────────┐
 │ Swarm Runtime  │      │ Lifecycle /       │     │ Evidence +       │
 │ (PettingZoo/   │◄────►│ Acceptance /      │────►│ Registry         │
 │  MPE2/MAgent2) │      │ Ablation          │     │ (strategies)     │
 └───────┬────────┘      └─────────┬─────────┘     └──────────────────┘
         │ no LLM                  │
         │                 ┌───────▼────────┐
         │                 │ Evolution      │
         │                 │ Adapter        │
         │                 │ (OpenEvolve)   │
         │                 └───────┬────────┘
         │                         │ offline
         │                 ┌───────▼────────┐
         │                 │ Sandboxed      │
         │                 │ Evaluation     │
         │                 └────────────────┘
         │
 ┌───────▼────────┐
 │ OpenSpiel      │  L3 / mathematical verification only
 │ (optional job) │
 └────────────────┘
```

**Still one evolutionary engine:** OpenEvolve. No overlapping engines.

**L1 / L2 / L3** from v1.1 preserved; L2 targets swarm behavioral rules; L3 stays offline OpenSpiel.

---

## 6. CoAgentics integration boundary (design only)

Language-independent schemas (versioned JSON / protobuf-ready):

| Schema | Purpose |
|--------|---------|
| `AgentState` | id, team, pose, strategy_ref, memory digest |
| `Observation` | local view + schema version |
| `SimulationEvent` | step, births/deaths, captures, env changes |
| `StrategyIdentifier` / `StrategyVersion` | id, hash, lineage |
| `ExperimentConfig` | env, seeds, budgets, acceptance thresholds |
| `BehavioralEvidence` | summarized traces, not raw dump by default |
| `EvaluationResult` | metrics, uncertainty, baseline deltas |
| `AcceptanceDecision` | accept/reject/rollback + rationale refs |
| `ReplayMetadata` | seeds, versions, env hash |

Keep PettingZoo/MAgent2/OpenEvolve **behind** this boundary. CoAgentics may later consume events, inspect models, and run independent analysis—**without** importing EvoStrategy internals.

**Performance note:** Python is acceptable for Phase 1–2 demos. Preserve the option to move validated hot execution paths to C++ when profiling justifies it (aligns with CoAgentics kernel)—do not rewrite preemptively.

**This phase:** do not modify CoAgentics.

---

## 7. Expected computational requirements (local Apple Silicon)

| Workload | Expectation |
|----------|-------------|
| MPE2 swarm step (few agents) | Sub-millisecond–few ms class (smoke ~0.005–0.01 s / 50 steps) |
| MAgent2 hundreds of agents | Tens of ms per tens of steps (smoke: 495 agents, 40 steps ~0.04 s) |
| Policy execution | Must stay cheap; shared code, per-agent state |
| LLM evolution | Offline; budget-capped (same as Phase 0 OpenEvolve experience) |
| OpenSpiel L3 | Separate jobs; small games only for exact exploitability |
| GPU | Not required for initial demonstrator |

---

## 8. Known limitations

1. MPE2/MAgent2 are abstract; results do not transfer to real-world domains.
2. PettingZoo MPE relocated to **MPE2**—docs/code must track package split.
3. MAgent2 agent counts and episode endings can zero out mid-run (combat attrition)—metrics must handle dynamic agent sets.
4. Collective metrics (emergence, cohesion) require EvoStrategy definitions; envs do not provide them fully.
5. Communication constraints not native in MPE2 tag—must be added carefully or deferred.
6. Future CoAgentics C++ kernel integration is designed, not implemented.
7. Visualization deferred until core lifecycle works (spec §19 still applies).
8. Prior OpenSpiel-primary recommendation from v1.1 is **narrowed** to verification—do not confuse tracks.

---

## 9. Missing technologies / literature (notify, bounded)

| Item | Why it matters |
|------|----------------|
| **CSRO** (arXiv:2603.10098) | Code policies as PSRO oracles—explainable multi-agent strategies |
| **Melting Pot** | Substrate suite for multi-agent social dilemmas / CTF-like grids (evaluate later if MPE2 insufficient) |
| **JaxMARL / other vectorized MARL** | Speed only if profiling demands; avoid premature adoption |
| **Mutation Without Variation** | Diversity collapse under LLM-only mutation—keep hybrid operators |
| LEAR collective fitness gap | Still no team-level evolution in LEAR—EvoStrategy must measure collective outcomes independently |

Do **not** expand Phase 0 into open-ended survey beyond these.

---

## 10. Revised Phase 1 acceptance criteria

Phase 1 is accepted only if **all** of the following are demonstrated with **actual** runs (no fabricated charts):

1. **Independent repo** still outside CoAgentics; no CoAgentics code changes.
2. **One** PettingZoo/MPE2 (or thin ParallelEnv) abstract attack–defend/pursuit scenario running on Apple Silicon.
3. **≥2 teams**, multiple agents, simultaneous steps, local observations.
4. Handcrafted **competent** baseline policies (not intentionally weak).
5. Agents execute **without** LLM access (verified by offline/no-key run).
6. OpenEvolve (or adapter) produces ≥1 candidate behavioral strategy that is **environment-evaluated**; improvement not required.
7. Independent evaluation + acceptance gate; incumbent retained if evidence insufficient.
8. Strategy registry stores version, hash, lineage, evidence pointers.
9. At least one **collective** metric reported alongside individual metrics.
10. Machine-readable experiment config + results artifact.
11. Basic CLI: run episode, evolve (bounded), show acceptance decision.
12. Explicit statement of abstract/non-operational scope in README.

**Out of Phase 1:** CoAgentics wiring, MAgent2 scale-up (may be stretch), L3 CFR evolution, polished UI, combat-ops content.

---

## 11. Smallest functional technology stack (summary)

| Piece | Pick |
|-------|------|
| Swarm sim | PettingZoo Parallel + MPE2 (`simple_tag` / adversary) |
| Scale later | MAgent2 |
| Verify learners | OpenSpiel |
| Evolve code | OpenEvolve (single engine) |
| Patterns | LEAR prompts/verify; Li et al. ablation; AlphaEvolve blocks |
| EvoStrategy | Runtime, lifecycle, sandbox, registry, schemas, CLI |
| Host later | CoAgentics via stable schemas only |

**Sufficiency:** Yes—this stack is sufficient for the first swarm technology demonstration without a new simulation engine.
