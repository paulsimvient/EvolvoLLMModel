# Strategy Interface — Phase 0 Proposal

## Selected representation

Restricted Python function evolved inside `# EVOLVE-BLOCK-START` / `# EVOLVE-BLOCK-END`.

```python
def select_action(observation, memory, available_actions, rng):
    """
    observation: structured local view (schema-versioned dict/array)
    memory: bounded dict with declared keys and size limits
    available_actions: frozenset/list of valid action ids
    rng: numpy Generator or random.Random provided by runtime
    returns: (action_id, updated_memory)
    """
```

## Requirements

- Explicit input/output schemas with version field
- Bounded memory (max keys/bytes); schema validation each step
- Action must be in `available_actions` or runtime rejects and records violation
- Deterministic given `(observation, memory, available_actions, rng_state)`
- Measurable cost: wall time per call; optional step budget
- No network, filesystem, or import outside allowlist (enforced by sandbox, not by convention)

## Alternatives evaluated (not selected initially)

| Representation | Pros | Cons |
|----------------|------|------|
| Typed expression trees | Safer mutation | Less expressive; custom tooling |
| Raw ASTs | Precise edits | Harder for LLMs; still need exec |
| Decision trees | Interpretable | Weak for planning/search |
| Domain DSL | Strongest safety | Spec says avoid unless necessary |
| NetLogo rules (LEAR) | Proven in paper | Wrong runtime stack |

## Baseline strategy

Handcrafted competent heuristic for the **MPE2 `simple_tag`** abstract pursuit–evasion demonstrator (shared executable policy; per-agent state). Must not be intentionally weak. MiniGrid is not the Phase 1 baseline environment.

## Amendment v1.1 — Learning-algorithm component interface (L3, offline)

Following Li et al., evolve **bounded components** with fixed signatures rather than rewriting entire solvers. Illustrative CFR surface (exact names may match paper listings when reimplemented):

- `RegretAccumulator`
- `PolicyFromRegretAccumulator`
- `PolicyAccumulator`

PSRO surface:

- `TrainMetaStrategySolver`
- `EvalMetaStrategySolver`

These execute only inside offline training/evaluation jobs. Deployed L1 agents consume resulting **strategies/policies**, not the unevaluated learner code path, unless a learner artifact has separately passed acceptance for offline use.
