# Architecture Amendment v1.1 — Multi-Agent Learning and Strategic Gaming

**Date:** 2026-12-04  
**Status:** Phase 0 amendment (pending review). Supersedes environment priority for the **first competitive multi-agent demonstration**; does not cancel single-agent adaptive navigation work.

## Mandatory foundational reference (added)

| Field | Value |
|-------|-------|
| Title | Discovering Multiagent Learning Algorithms with Large Language Models |
| Authors | Zun Li, John Schultz, Daniel Hennes, Marc Lanctot (Google DeepMind) |
| Identifier | arXiv:2602.16928v3 (submitted 2026-02-18; v3 2026-05-07) |
| Status | **Preprint** (not treated as peer-reviewed journal evidence) |
| Framework used | OpenSpiel (Lanctot et al., 2019) |
| Evolutionary system | AlphaEvolve + Gemini 2.5 Pro (**paper claim**; internal AlphaEvolve, not the public `/src` minimal repo alone) |

### What the paper evolves

Bounded **learning-algorithm components**, not only behavioral policies:

- **CFR search space:** `RegretAccumulator`, `PolicyFromRegretAccumulator`, `PolicyAccumulator`
- **PSRO search space:** `TrainMetaStrategySolver`, `EvalMetaStrategySolver` (asymmetric train vs eval meta-solvers)

### Reported discoveries (authors’ results; not reproduced by EvoStrategy)

| Algorithm | Role | Author-reported ranking note |
|-----------|------|------------------------------|
| VAD-CFR | Raw evolved CFR | Lowest exploitability on **15/18** games vs their tabular baselines |
| WOP-CFR | Distilled CFR | Lowest on **14/18**; better test IQM than raw VAD after ablation |
| SHOR-PSRO | Raw evolved PSRO | Competitive; **12/18** lowest in authors’ tables (user summary) |
| PM-PSRO | Distilled PSRO | Competitive; **12/18** lowest (user summary); improved generalization vs raw |

**EvoStrategy did not reproduce these experiments.** Treat rankings as author-reported against selected tabular baselines only.

### Critical finding for EvoStrategy

LLMs **overcomplicate** algorithms that fit training games. Systematic ablation + distillation produced simpler solvers with better aggregate **test** generalization. Distillation in the paper remains **human-in-the-loop**, not fully autonomous.

→ **Strategy / algorithm simplification is a first-class EvoStrategy capability**, with independent evaluation and human review initially required.

### Author limitations (paper §6, verified in text)

1. Single AlphaEvolve trajectory — no multi-run search variance
2. Train/test largely within related game families; out-of-family scoped to appendix
3. Human-assisted distillation
4. No formal convergence guarantees
5. No Deep CFR / neural PSRO baselines
6. Exact exploitability limited to games with **< ~350k information states**; LLM/prompt dependence open

## Three levels of adaptation

| Level | What evolves / runs | Relation to runtime | Phase |
|-------|---------------------|---------------------|-------|
| **L1 — Strategy execution** | Validated executable policies | Operational; **no LLM** | Phase 1+ |
| **L2 — Strategy evolution** | Decision mechanisms / policies (LEAR-like; CSRO-like code oracles) | Offline or background; deploy via lifecycle | Phase 1–4 |
| **L3 — Learning-algorithm evolution** | CFR/PSRO (or similar) update components | **Offline experimentation only**; never in action loop | Later; after L1/L2 demos |

L3 must not interrupt operational agents. Acceptance of evolved learners uses sealed games and baselines, same independence rules as strategies.

## Environment priority amendment

| Demo goal | Primary environment stack |
|-----------|---------------------------|
| First **competitive / imperfect-info multi-agent** demo | **OpenSpiel** abstract games (Kuhn/Leduc/Goofspiel/LiarsDice-scale) |
| Single-agent adaptive navigation / collection under change | MiniGrid (retained from v1.0; secondary track) |
| Fictional crisis / resource / negotiation exercises | Thin OpenSpiel-compatible or custom games later; **no combat/ops systems** |

Prefer existing OpenSpiel games and solvers over new infrastructure.

## Stack amendment

| Technology | Responsibility |
|------------|----------------|
| OpenSpiel | Strategic games, info states, exploitability, CFR/PSRO baselines |
| OpenEvolve (primary engine) | Evolutionary code optimization adapter |
| LEAR patterns | Behavioral mutation/verify/retry prompts |
| CFR / CFR+ / DCFR / (paper variants when reimplemented) | Imperfect-info learning |
| PSRO (OpenSpiel `psro_v2`) | Population-based strategic learning |
| DEAP / scipy / pyribs | Conventional GP / numerical ops as needed (still minimal set) |
| EvoStrategy | Lifecycle, acceptance, ablation/distillation, sandbox, registry |

## Sufficiency judgment (Phase 0)

**Yes, with gaps:** OpenSpiel + OpenEvolve + a thin EvoStrategy layer is **sufficient for a first demonstration** of L1 execution + L2/L3 *offline* evolution on small OpenSpiel games, provided EvoStrategy supplies:

- Independent evaluation / sealed acceptance
- Sandbox for evolved code
- Ablation/distillation workflow (human-reviewed)
- Strategy/learner registry with evidence
- Hard budgets and multi-seed reporting

Missing for L3 out of the box: verified public implementations of VAD/WOP/SHOR/PM (paper listings only; unofficial GitHub stub rejected); DeepMind’s internal AlphaEvolve; automated distillation.


## Supporting Phase 0 documents (v1.1)

- [`openspiel_assessment.md`](openspiel_assessment.md) — criterion-by-criterion OpenSpiel evaluation
- [`verification_requirements_v1.1.md`](verification_requirements_v1.1.md) — multi-run / sealed-eval / documentation mandates
- [`component_evaluation.md`](component_evaluation.md) §8 — algorithm availability matrix
- [`architecture_decisions.md`](architecture_decisions.md) — ADR-009 through ADR-012
