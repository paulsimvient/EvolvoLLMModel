> **Also amended by [`architecture_amendment_v1.2.md`](architecture_amendment_v1.2.md)** — swarm demonstrator; PettingZoo/MPE2 primary; CoAgentics integration boundary.

> **Amended by [`architecture_amendment_v1.1.md`](architecture_amendment_v1.1.md)** — three adaptation levels; OpenSpiel prioritized for competitive multi-agent demos; algorithm ablation/distillation added.

# Architecture — Phase 0 Proposal

**Status:** Frozen via amendments v1.1–v1.2; Phase 0.1 isolation evidence submitted. No Phase 1 implementation yet.  
**Principle:** Smallest system that can demonstrate persistent adaptive executable agent behavior.  
**Phase 1+ design intent (gated):** [`design_intent_phase1.md`](design_intent_phase1.md) — learning engine ↔ multi-agent simulation; agent≠strategy; three timescales; expressiveness ladder; CoAgentics boundary.

---

## 1. Separation of responsibilities

```
┌─────────────────────────────────────────────────────────────┐
│                     Operator / CLI                          │
└───────────────┬─────────────────────────────┬───────────────┘
                │                             │
        ┌───────▼────────┐           ┌────────▼────────┐
        │ Agent Runtime  │           │ Lifecycle Mgr   │
        │ (no LLM)       │◄─deploy───│ (monitor/accept)│
        └───────┬────────┘           └────────┬────────┘
                │                             │
                │ traces                 ┌────▼────────────┐
                └───────────────────────►│ Evidence Store  │
                                         └────┬────────────┘
                                              │
                ┌─────────────────────────────┼─────────────────────────────┐
                │                             │                             │
        ┌───────▼────────┐           ┌────────▼────────┐           ┌───────▼────────┐
        │ Strategy       │           │ Evolution       │           │ Independent    │
        │ Registry       │◄─cand.────│ Adapter         │──eval────►│ Evaluation     │
        │ (versioned)    │           │ (OpenEvolve)    │           │ Engine         │
        └────────────────┘           └────────┬────────┘           └───────┬────────┘
                                              │                             │
                                       LLM Providers                 Sandbox Exec
                                       (Ollama/API)                  (container)
```

Critical invariants:

1. Runtime never calls an LLM for action selection.
2. Evolution never deploys strategies; Lifecycle Manager does.
3. Candidates never control the evaluator or acceptance thresholds.
4. Optimizer never redefines success metrics.

---

## 2. Components (Phase 1 minimum)

| Component | Phase 1 scope | Reuse |
|-----------|---------------|-------|
| **Agent runtime** | One agent; bounded memory; `select_action`; valid-action filter; failure handling | Custom thin module |
| **Strategy representation** | Restricted Python function in EVOLVE-BLOCK | OpenEvolve markers |
| **Lifecycle manager** | Thresholded learning trigger; accept/reject/rollback stubs that are real, not mocked | Custom |
| **Evolution adapter** | Thin wrapper around OpenEvolve `run_evolution` / Config | OpenEvolve 0.4.1 |
| **Evaluation engine** | Cascade stages 1–5; sealed acceptance seeds | Custom + sandbox |
| **Strategy registry** | Versioned files + JSON metadata; hash; parent ids | Custom (avoid duplicating OpenEvolve DB; link to engine archive ids) |
| **Evidence subsystem** | Episode traces + summaries; retention limits | Custom |
| **Providers** | One real integration: Ollama OpenAI-compatible | OpenEvolve LLM config |
| **Security** | Container or hardened subprocess for candidate + runtime strategy exec | Inspired by AlphaEvolve DockerEvaluator |
| **Environment** | One MiniGrid-based env | `minigrid` + Gymnasium |
| **CLI** | `evolve`, `run-agent`, `accept`, `rollback` | Custom |

Deferred: UI, multi-agent, RL baselines (Phase 3), distributed eval, meta-operator adaptation.

---

## 3. Strategy interface (illustrative)

```python
def select_action(observation, memory, available_actions, rng):
    """Return (action, updated_memory)."""
```

- Explicit schemas for observation/memory/action.
- All randomness via injected `rng` for replay.
- Computational cost measurable (step timeout + instruction/time budget).

See `strategy_interface.md`.

---

## 4. Learning mechanisms (incremental)

| Mechanism | When |
|-----------|------|
| LLM-guided evolution (OpenEvolve) | Phase 1 |
| Random search baseline | Phase 3 |
| Conventional mutation / GP | Phase 3 |
| Numerical param tuning | Phase 3 (Code-to-Control style) |
| Hybrid operator mix | Phase 3 |
| RL (SB3 PPO) baseline | Phase 3 comparison only |

---

## 5. Lifecycle (target behavior)

Observe → Execute → Measure → Detect opportunity → Retrieve repertoire → Generate if needed → Validate → Evaluate independently → Compare → Accept/Reject/Archive → Deploy → Monitor → Rollback.

Phase 1 implements a simplified path with real acceptance gates. Phase 2 adds degradation detection, background learning, and continuity under env change.

---

## 6. Expected computational costs (local Apple Silicon)

| Activity | Estimate |
|----------|----------|
| Agent step (handcrafted / evolved Python) | ≪1 ms–few ms on MiniGrid |
| Candidate eval (short episodes × seeds) | seconds–tens of seconds per candidate |
| LLM mutation (7B local) | ~8–25 s/candidate (observed) |
| Phase 1 demo budget | ≤50 LLM calls, ≤2e5 env steps, ≤30 min wall clock |
| GPU | Not required |

---

## 7. Repository layout (only create modules when implementing)

Proposed under `src/evostrategy/` — **empty until Phase 1 approval**. Docs and `vendor_eval/` exist for Phase 0 only. Vendor trees are evaluation clones, not runtime dependencies until pinned in `pyproject.toml`.


---

## 8. Amendment v1.1 — levels and OpenSpiel (summary)

Operational runtime remains L1 only. Evolution (L2 strategies, L3 learners) is offline/background. First competitive multi-agent demonstration targets **OpenSpiel** small imperfect-information games with exact exploitability where feasible. MiniGrid remains the preferred stack for single-agent continual navigation/collection. See ADRs 009–012.
