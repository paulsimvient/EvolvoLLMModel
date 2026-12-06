# Conceptual domain model

**Status:** Design-only (ADR-016).  
**Governing sources:** [`STRUCTURAL_LEARNING_DESIGN.md`](../STRUCTURAL_LEARNING_DESIGN.md), [`design_intent_phase1.md`](../design_intent_phase1.md), [`RESEARCH_VISION.md`](../RESEARCH_VISION.md).  
**Review tip:** `4493b3f6ea983b3b4789167d8dd31c810ad49917`.

## 1. Core objects

| Object | Conceptual responsibility | Not to be confused with |
|--------|---------------------------|-------------------------|
| **Agent** | Persistent computational identity in an experiment | Its source file; its model; a UI robot mesh |
| **Agent state** | Current internal condition (memory, belief, last observation/action) | Fixed computational structure |
| **Observation** | Information associated with an experiment (sensor reading, private clue, particle sample, training point) | Ground truth; evaluation score |
| **Computational model** | Representation of information or relationships (update rule, formula family, field model) | Necessarily a behavioral policy |
| **Policy** | Representation of behavior (`select_action` / action choice) | Any mathematical formula; any program text |
| **Program artifact** | Versioned source representation (bytes + identity + metadata) | An agent; a successful evaluation; learning |
| **Program lineage** | Recorded relationships between source versions (parent, generation, checkpoint) | Invented ancestry; causal proof of improvement |
| **Environment** | Defined experimental conditions (MPE2 tag, synthetic estuary, abstract ring, OLS grid) | The Studio UI shell |
| **Experiment** | Scientific context: protocol, assumptions, seeds, applicable evidence | A workspace tab; a screenshot |
| **Evaluation record** | Recorded measurements and outcomes for a defined scope | Independent verification; authenticity |
| **Evidence** | Provenance and support for a scientific claim (hash, checks, limitations) | The claim itself |

## 2. Identity separation (mandatory)

Keep these identifiers distinct in all future design work:

1. Agent id  
2. Model id / policy id  
3. Program id / content hash  
4. Experiment / protocol id  
5. Evaluation record id  
6. Evidence / artifact content hash  
7. Software revision (git SHA)  
8. Temporal axis (simulation step, solver iteration, round, sample index, OpenEvolve `iteration_found`)

Multiple agents may reference one program or model without sharing state. One program may appear in many evaluation records. A hash establishes content integrity, not authenticity or scientific correctness.

## 3. Forms of computational change

| Form | Definition | Established by |
|------|------------|----------------|
| **State change** | Internal information changes; representation fixed | Agent-state trajectories under fixed rules |
| **Parameter change** | Numerical coefficients change within a fixed structure | SciPy populations; OLS fits of fixed formulas |
| **Structural change** | The computational representation itself changes | Diffable source / AST / EVOLVE-BLOCK edits |
| **Behavioral change** | Observable outcomes differ across recorded conditions | Metrics under matched protocols |
| **Learning** | Evidence supports a claim that computational *capability* changed | Requires attribution + comparable evaluation — **not** established by a diff alone |

No arrow among these is automatic. Structural change ↛ learning. Parameter search ↛ program evolution. Agreement ↛ accuracy.

## 4. Multi-agent vs shared representation

```text
ProgramArtifact ──referenced by──► Policy / Model
                                      │
                 ┌────────────────────┼────────────────────┐
                 ▼                    ▼                    ▼
              Agent A              Agent B              Agent C
           (own state)          (own state)          (own state)
                 │                    │                    │
                 └──────── collective outcomes ────────────┘
```

Historical Phase 0 intent ([`design_intent_phase1.md`](../design_intent_phase1.md)): agent instance ≠ strategy artifact. Implemented in [`runtime/agents.py`](../../src/evostrategy/runtime/agents.py) for trusted-fixture MPE2 rollouts. Collective estimation ([`collective_game.py`](../../src/evostrategy/studio/collective_game.py)) implements agent ids + beliefs under **fixed** models — not learned policies.

## 5. Classification of historical source artifacts (conceptual)

When inspecting OpenEvolve archives, classify each observation as:

| Class | Meaning |
|-------|---------|
| `source_present` | Bytes readable |
| `parse_ok` / `parse_failed` | Static AST parse status |
| `parent_recorded` / `parent_missing` | Lineage edge presence |
| `eval_successful` / `eval_failed` / `eval_unknown` / `not_evaluated` | Recorded evaluator disposition |
| `scalar_check_*` | Independent recomputation of a *reported* point (14C), not re-execution |
| `structural_delta_*` | Observable source/AST difference vs parent or baseline |
| `learning_claim` | **Always withheld** unless a separate evidence dossier exists |

Static AST comparison ([`structural_diff.py`](../../src/evostrategy/studio/structural_diff.py)) supports structural-delta classes only.

## 6. Terminology governance

Prefer “reward-guided program evolution” or “fitness-based candidate selection” unless a sequential RL process is actually demonstrated. Prefer “recorded evaluation” over “validated learning.” Prefer “inert program text” while HOLD is in force.
