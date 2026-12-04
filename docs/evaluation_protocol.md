# Evaluation Protocol — Phase 0 Proposal

## Cascade (adopt AlphaEvolve pattern)

1. Syntax + interface schema validation
2. Sandbox resource / import restrictions
3. Basic behavioral smoke tests (one short episode)
4. Short multi-episode evaluation
5. Multi-seed performance evaluation
6. Robustness / regime-shift evaluation (Phase 2+)
7. Sealed independent acceptance (hidden seeds/configs)

Reject early on failure. Record stage of rejection.

## Acceptance rules

- Compare candidate vs incumbent under matched seeds where applicable
- Require improvement beyond configured statistical / threshold criteria
- Check constraint compliance and cost budgets
- Regression check on previously successful regimes (Phase 2+)
- If insufficient evidence → **retain incumbent** (failed optimization is valid)
- Never accept because code changed

## Scenario separation

| Set | Use |
|-----|-----|
| Development | Guides evolution prompts / fitness |
| Validation | Candidate vs incumbent during selection |
| Sealed acceptance | Final gate; outcomes not fed back to optimizer |

Record thresholds and configs **before** each acceptance run.

## Independence

- Evaluator owned by EvoStrategy, outside candidate boundary
- LLM self-descriptions of expected benefit are hypotheses only
- Candidate-reported scores ignored


## Ablation and distillation protocol (corrected)

1. Freeze a candidate learner/strategy version and its training evidence.
2. Define removable components (modules, flags, update terms) explicitly.
3. Guide simplification using **development** and **validation** sets only.
4. Record IQM or agreed aggregates of log-improvement vs full candidate on those sets (Li et al. style acceptable as a starting metric).
5. Propose a distilled variant only if validation performance is non-degraded (or improved) under pre-registered thresholds **and** complexity/latency improve or stay acceptable.
6. **Sealed acceptance cases are reserved for final independent confirmation.** Do not repeatedly inspect sealed outcomes to choose the next ablation or modification.
7. Human review required before accepting distilled artifact into the validated registry.
8. Keep raw and distilled versions; never overwrite evidence.
