# Design Intent — Computational Learning Engine + Multi-Agent Simulation

**Status:** Design intent for Phase 1+, recorded 2026-12-04.  
**Gate:** Subject to closing the Phase 0.1 independent-review verification gate. **Phase 1 not started.**  
**Scope:** Abstract, non-operational multi-agent benchmarks only.  
**Relation to freeze:** Compatible with architecture freeze v1.2 (PettingZoo/MPE2 `simple_tag`, OpenEvolve provisional, OpenSpiel verification-only, Colima/Docker isolation, CoAgentics deferred). This document does **not** reopen ADRs.

**Core principle:** Intelligence is a persistent, inspectable computational artifact. The LLM discovers candidate logic; the evaluator establishes usefulness; the simulation executes it; the registry preserves it; CoAgentics may eventually consume and analyze it.

---

## 1. System architecture

EvoStrategy is a **computational learning engine coupled to a multi-agent simulation**, with clear separation between:

| Subsystem | Role |
|-----------|------|
| **Execution** | Run validated policies in simulation (no LLM) |
| **Learning / evolution** | Generate and propose candidate programs in bounded experiments |
| **Evaluation / validation** | Independently assess behavioral evidence and accept/reject |

Subsystems connect through **versioned computational artifacts** (policies, observations, actions, evidence), not through shared mutable world state owned by the learning loop.

---

## 2. Agent design

Agents are lightweight computational entities. Intelligence resides in **executable strategies**, not in per-agent LLM instances.

| Component | Responsibility |
|-----------|----------------|
| Identity | Persistent agent identifier |
| State | Current simulated condition |
| Observations | Information available to the agent |
| Memory | Previous observations and internal state |
| Strategy | Executable computational logic |
| Action interface | Valid environment interactions |
| Evidence | Recorded behavior and outcomes |

**Invariant:** Agent instance ≠ strategy artifact. Multiple agents may share one executable strategy while retaining independent internal state. This distinction is required for eventual CoAgentics integration.

Stable interface (Phase 0/0.1):

```python
def select_action(observation, memory, available_actions, rng) -> (action, memory)
```

---

## 3. Three computational timescales

Do **not** evolve code at every simulation timestep.

| Loop | Frequency | Responsibility |
|------|-----------|----------------|
| Execution | Every simulation step | Execute validated policies |
| Evaluation | Across episodes | Collect and assess behavioral evidence |
| Evolution | Separate bounded experiments | Generate and evaluate candidate programs |

These are **illustrative computational timescales**, not measured wall-clock frequencies. Separation keeps simulation independent of LLM inference and allows subsystem testing in isolation (demonstrated in Phase 0.1 for evolution↔isolated evaluation on MPE2).

---

## 4. Strategy representation (expressiveness ladder)

Support increasingly expressive representations; do not jump immediately to unrestricted generated programs.

| Representation | Complexity | Interpretability |
|----------------|------------|------------------|
| Numerical parameters | Low | High |
| Mathematical expressions | Low | High |
| Conditional rules | Moderate | High |
| Decision trees | Moderate | High |
| Restricted executable functions | Higher | Moderate–high |
| Neural policies | Higher | Variable |

**Phase 1 start:** one restricted executable representation (`select_action` / EVOLVE-BLOCK) and a stable interface. Introduce richer forms only with evidence that simpler ones are insufficient.

Retain: original strategy, candidate modifications, measured outcomes, and simplified versions (lineage + ablation).

---

## 5. User interface (scientific workbench)

Design for **computational understanding**, not a chatbot-centric UX.

Proposed regions (illustrative layout; no experimental results implied):

| Region | Content |
|--------|---------|
| Center | Live multi-agent simulation |
| Left | Environment and experiment configuration |
| Right | Agent inspector, policy source, internal state |
| Bottom | Timeline, replay, evaluation history |
| Separate learning view | Candidates, diffs, lineage, measured performance, acceptance decisions |

**Technology note:** React / TypeScript, Canvas 2D, and SQLite are **proposed design choices**, not Phase 0.1 or immediate Phase 1 requirements. Introduce them only when implementation needs them.

---

## 6. Technology choices

| Layer | Technology | Binding |
|-------|------------|---------|
| Initial environment | PettingZoo / MPE2 | **Frozen** |
| Evolutionary search | OpenEvolve | **Provisional / frozen selection** |
| Mathematical verification | OpenSpiel | **Frozen** (verification-only) |
| Local model inference | Ollama | Verified in Phase 0/0.1 |
| Execution isolation | Colima / Docker | **Supported** on Apple Silicon (Phase 0.1) |
| Implementation language | Python initially | Current |
| API (when needed) | FastAPI | Prospective |
| Web interface | React / TypeScript | Prospective (optional) |
| Initial visualization | Canvas 2D | Prospective (optional) |
| Persistence | Local artifacts; SQLite if needed | Prospective |
| Future high-performance runtime | C++ | Deferred |
| Future system integration | CoAgentics | Deferred |

---

## 7. Eventual CoAgentics integration

Do **not** recreate CoAgentics’ computational kernel, simulation event ledger, or analytical infrastructure inside EvoStrategy.

| EvoStrategy | CoAgentics |
|-------------|------------|
| Executable policies | World state |
| Learning mechanisms | Simulation runtime |
| Strategy registry | Counterfactual analysis |
| Candidate evaluation | Human interpretation |

**Versioned integration contract (schemas already drafted):** Policies · Observations · Actions · Evidence.

Target end-state: EvoStrategy as an **optional learning component** that CoAgentics can use for abstract behavioral modeling, simulation analysis, and experimental validation. No CoAgentics modifications until that gate is explicitly opened.

---

## 8. Implementation priorities (after Phase 0.1 acceptance)

| Order | Component | Notes |
|-------|-----------|-------|
| 1 | Executable policy runtime | Shared strategy, per-agent memory/state |
| 2 | Independent evaluation | Trusted env metrics; sealed acceptance |
| 3 | Evolution engine integration | OpenEvolve adapter; fail-closed isolation |
| 4 | Strategy registry | Versioned artifacts, lineage, hashes |
| 5 | Basic visualization | Only when needed; workbench layout above |
| 6 | Algorithmic simplification | Retain originals + simplified forms |
| 7 | Continual learning | Background/offline evolution loops |
| 8 | Large-population performance | MAgent2 scale track (deferred) |
| 9 | CoAgentics integration | Last; contract-first |

Priorities 1–3 were partially exercised in Phase 0.1 as a **bounded interoperability experiment**, not as a full runtime product.

---

## 9. Stop conditions

- Do not begin general Phase 1 development until Phase 0.1 independent review accepts the corrective closure package.
- Do not expand into operational/military functionality.
- Do not introduce additional container runtimes or infrastructure without a concrete limitation.
- Do not treat UI stack choices as mandatory until a visualization milestone is scheduled.
