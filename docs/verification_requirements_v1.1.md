# Verification Requirements — Amendment v1.1

Applies to OpenSpiel strategic demos and any L2/L3 evolution experiments.

## Mandatory practices

1. **Multiple independent evolutionary runs** with distinct optimizer seeds; report distributions, not best-only.
2. **Scenario separation:** training / development validation / sealed final acceptance. Do not feed sealed outcomes back into the optimizer.
3. **Baselines:** always compare against established OpenSpiel algorithms (at minimum CFR+ and DCFR for CFR-track; Uniform/Nash or documented PSRO meta-solvers for PSRO-track).
4. **No real-world transfer claims** from abstract game results.
5. **Human oversight** of game rules, evaluation criteria, and distillation acceptance.

## Explicit documentation required in every experiment report

| Topic | Requirement |
|-------|-------------|
| Computational scaling | Info-state counts, wall time, memory; note ~350k infoset exact-eval limit from Li et al. |
| Generalization | Train vs sealed-test games; within-family vs out-of-family |
| LLM dependence | Model id, prompt template hash, temperature, token/cost |
| Prompt sensitivity | Note if only one prompt family used |
| Evaluation uncertainty | Seeds, run count, intervals or IQM-style aggregates |
| Theoretical guarantees | State absence of formal convergence proofs when applicable |
| Human intervention | Distillation decisions, manual rejections, config freezes |

## Ablation / distillation gates

Simplified artifacts require independent sealed evaluation and human review before registry acceptance. Preserve raw and simplified versions with evidence.
