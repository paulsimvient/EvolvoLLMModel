# EvoStrategy — Research roadmap

**Decision date:** 2026-12-06  
**Accepted scope:** synthetic, abstract computational research only  
**Accepted code baseline:** `6ee3850b1121a00592e8c09999eaade0b32eafba`  
**Acceptance documentation:** `d96536f625e2c7fc01135f0307811e2d168c1d7c`  
**CI:** [47650453785](https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47650453785)  
**Status:** Increment 13 accepted with limitations. Structural-learning 14A and corrected 14B passed CI; IDE revision e5b9b91 passed build/science but 16/17 browser tests. Increment 14C accepted with specific limitations for read-only historical mathematical evidence (108 scientific tests, 18 browser tests; CI 47663687367). Earlier fixed-rule proposal below remains deferred.

**Current design gate:** [ADR-016 — agent-centered structural learning](STRUCTURAL_LEARNING_DESIGN.md). The latest U5 software baseline is `1d9b911ec79c56f42f718abededef42f27a0d1f0`; CI 47675579474 passed all jobs (112 scientific, 25 browser tests). U6–U9 and all earlier unimplemented feature proposals are deferred pending design acceptance. The records below describe historical work and deferred supporting proposals, not the active implementation sequence.

## Priority decision (2026-12-06)

The [structural computational learning design decision](STRUCTURAL_LEARNING_DESIGN.md) is paramount. Research into actual program-structure changes and their recorded benchmark evidence takes precedence over expanding fixed-rule simulation or instrument demonstrations. The immediate proposed step is read-only scientific characterization of the existing historical OpenEvolve mathematical program archive: actual native identities, source differences, recorded parent relationships, evaluation status and benchmark comparability. Use existing lineage and Analysis surfaces; no execution or new program evolution is authorized. Document evidence gaps before drawing conclusions.

The Increment 14 fixed-rule study below and subsequent numbered milestones are preserved as earlier supporting proposals, now deferred pending a decision based on this primary objective. No numbering or implementation is automatically authorized. R0 remains a distinct supporting benchmark, not the governing research direction.

## Original supporting-study rationale

The existing infrastructure is sufficient for substantive synthetic scientific studies. The next question is scientific attribution, not architecture expansion. The existing diversity study contrasts fixed computational rules and a mixed private-noise condition. That condition changes both heterogeneity and average pre-clipping noise variance (360 versus 324). Consequently its outcome cannot be attributed to heterogeneity alone. Preserve the original v1/v2 studies and historical reports without rewriting them.

## Increment 14 — Controlled computational diversity and scientific attribution

### Question and scope

Characterize the effects of fixed mathematical belief-update assumptions and private observation-noise heterogeneity on descriptive outcomes in the existing abstract scalar estimation model. This is not a search for better agent policies, a model-fitting experiment or an intervention-selection system. Do not change any geographic entity behavior or connect the study to generated programs.

### Proposed experimental protocol

Use a new, explicit protocol version. Predeclare the existing fixed ring, 12 agents, 12 rounds, seeds 0–31 and the two existing observation schedules (discussion only; fixed public observations at rounds 1, 5, 9). Keep the same truth and standardized noise draws within each matched seed and schedule. Retain the existing fixed rules rather than optimizing their weights.

| Condition | Fixed computational rules | Private observation noise |
|---|---|---|
| A | Homogeneous balanced rule | Uniform sigma = 18 |
| B | Existing three-rule mix | Uniform sigma = 18 |
| C | Homogeneous balanced rule | Six low-noise and six high-noise observations |
| D | Existing three-rule mix | Same fixed low/high noise assignment as C |

A proposed variance-matched choice is sigma_low = 12 and sigma_high = sqrt(504), approximately 22.45. The average pre-clipping variance is (144 + 504)/2 = 324, matching 18². In D, cross each of the three rule groups with two low- and two high-noise agents. Reuse the same assignment in C. This fixes the average nominal variance, not the realized sample variance or post-clipping error distribution. Record clipping counts, realized initial private observation error and the assignment itself. Do not select conditions, seeds or schedules based on favorable outcomes.

The proposed design has 32 × 4 × 2 = 256 trials and 256 × 13 × 12 = 39,936 agent-state observations if complete. These are planned counts, not measured results.

### Analysis and interpretation

Report each condition's individual absolute error, group absolute error and disagreement separately. Describe matched within-seed contrasts B−A and D−C for rule diversity; C−A and D−B for observation-noise diversity; and (D−C)−(B−A) for the descriptive interaction. Keep schedule strata separate and report sample size, missing/failed pairs, means, medians and IQRs. No ranking, automatic selection, parameter search, or claim about real people. Fixed topology, rule assignment, clipping, seed coverage and shared RNG semantics constrain interpretation. A contrast between these synthetic conditions is not empirical causal identification.

### Implementation sequence and acceptance gates

1. Record a versioned protocol specification and expected counts before execution. Inspect existing code and reuse the fixed mathematical model and evidence infrastructure, avoiding new frameworks or a new top-level workspace.
2. Preserve the original v1/v2 APIs and historical evidence. Keep the new condition identities distinct. Add independent reference calculations and tests of matching, crossed assignments, variance assumptions, observation completeness and aggregate reconciliation.
3. Execute the fixed protocol once as a bounded research experiment. Store original observations, metadata, failures, independently checked results, hashes and limitations. Do not fill absent data or overwrite earlier reports.
4. Present the recorded descriptive results in the existing Analysis surface only if compatible with its current archive contracts. Archive reads must remain read-only. Do not add geographic coupling, evolved entity control, or a mechanism for automatically selecting actions or rules.
5. Report exact commit, code diff, actual trial counts, discrepancy tolerance, failures, CI run and browser evidence if UI changed. All applicable CI jobs must pass; independent mathematical acceptance is distinct from CI. Withhold acceptance if matching, completeness or numerical consistency fails.

## Bounded sensing feasibility (R0)

See [stationary instrument benchmark](robotics_sensing_r0.md). This separately scoped offline synthetic measurement experiment investigates shared sensor error in a stationary laboratory setting, without motion, coordination policies, actuation or hardware. It does not replace or start Increment 14. Acceptance requires recorded evidence and review.

## Subsequent milestones (proposed, gated)

| Milestone | Research objective | Prerequisite |
|---|---|---|
| 15 — Mathematical characterization | Analytical properties of the existing fixed abstract estimation equations; document invariants, limitations and sensitivity to stated assumptions | Accept Increment 14 evidence; no rule optimization |
| 16 — Historical computational structure | Read-only analysis of archived program structure and benchmark provenance; distinguish parse, evaluation, and independently verified evidence | Review existing lineage integrity; generated execution HOLD remains |
| 17 — Research synthesis | Reproducible manuscript, figures, documented experiments and limitations | Review all preceding results and explicitly choose the scope |

Do not automatically proceed from one milestone to the next. Each needs an evidence-based decision.

## Deferred engineering work

Retain the Increment 13 limitations: exhaustive browser race coverage is partial, full reports and frontend bundles remain large, and interrupted campaigns are not automatically resumed. Measure before making performance changes. No new database, distributed job queue, simulation engine or primary workspace. Do not merge to main, modify CoAgentics, execute archived generated source, or change the execution HOLD. No CUI.

## Delivery references

- [Increment 13 delivery](increment_13_delivery.md)
- [Acceptance matrix](increment_13_acceptance_matrix.md)
- [Scientific review](increment_13_scientific_review.md)
- [Performance measurements](increment_13_performance.md)
- [Research vision](RESEARCH_VISION.md)
- [Interactive HTML research documentation](research.html)
