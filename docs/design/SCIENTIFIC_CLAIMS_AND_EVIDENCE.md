# Scientific claims and evidence

**Review tip:** `4493b3f6ea983b3b4789167d8dd31c810ad49917`  
**Governance:** ADR-016 / [`STRUCTURAL_LEARNING_DESIGN.md`](../STRUCTURAL_LEARNING_DESIGN.md).

## 1. Central research questions (hypotheses, not achievements)

1. Can structural differences in code-based representations be distinguished from constant/state changes?  
2. Can observed behavioral differences be attributed to representation rather than condition changes?  
3. Does evidence support individual-level change, collective-level change, or both?  
4. What do failed / missing / incomparable results reveal about representation limits?  
5. When does a bounded observation support only that experiment — not a broader learning claim?

## 2. Established by existing evidence (bounded)

| Claim | Supporting evidence | Limitation |
|-------|---------------------|------------|
| Fixed computational structure can dominate matched-parameter fits | Representation OLS A vs B on \(y=x^2\); independent stdlib verify | Positive control; not evolution; not agents/policies |
| SciPy DE populations are recordable and independently checkable | `evolution_experiments` + `math_verification` | Parameter search ≠ program evolution |
| Under specified synthetic collective rules, disagreement↓ can co-occur with group error↑ | Validation protocol 192 trials; 69 cases | Fixed rules; shared RNG with reference; not humans |
| Homogeneous discuss-only conserves group mean on the ring | Analytical + seed checks | Model-specific invariant |
| Sealed hashes detect byte tampering; load-time numerical checks catch resealed inconsistency | Evidence integrity + Inc13/14 tests | Integrity ≠ authenticity ≠ truth |
| Historical OE archives contain readable programs, parents (when recorded), eval statuses, failures | lineage_inventory, 14B/14C | Incomplete provenance; no re-execution |
| Independent recomputation of *reported* scalar points can pass/fail | historical_math_evidence / 14C | Not independent historical execution |
| Trusted-fixture MPE2 shared-policy multi-agent rollout works | runtime/agents + Phase 0.1 | Not generated policies; HOLD for untrusted |
| Generated-code discover entry is denied | `/api/math/discover` 403 | Stop-gate only |

## 3. Explicitly not established

| Non-claim | Why |
|-----------|-----|
| Autonomous structural policy learning in multi-agent systems | No accepted end-to-end path; HOLD |
| OpenEvolve discovered a better policy/representation in Studio | Historical math runs include failures; no causal learning dossier |
| Structural change ⇒ capability improvement | Diff ≠ learning |
| Numerical optimization ≡ program evolution | Separate engines and clocks |
| Agreement ≡ accuracy | Collective validation counterexamples |
| Hash ≡ authenticity / scientific validity | Documented Inc13 distinction |
| CI green ≡ scientific acceptance of structural learning | CI = software behavior |
| Robot lab / sensing ⇒ robot control or structural learning | Presentation / offline synthetic only |
| Geographic ↔ lineage coupling | Explicitly absent and forbidden to fabricate |
| Structural learning outperforms neural learning | Never tested here |

## 4. OpenEvolve historical role (characterization)

From source and docs (`lineage_inventory.RUNS`):

- Archives under `artifacts/phase0/openevolve_*` and `artifacts/phase0_1/openevolve_mpe2_run`.  
- Observable: program JSON, source text, recorded parents, checkpoint membership, evaluation status, some evaluator provenance fields.  
- Not observable without lifting HOLD: live re-execution, full pinned evaluator byte identity for all candidates, causal proof of improvement.  
- 14B corrective: missing candidates and failed evaluations must remain visible.  
- 14C: snapshot-bound identity; stale snapshot → 409; scalar check of reported points only.

**Disposition:** Retain as inert historical evidence for structural-change classification. Do not treat as an active learning runtime.

## 5. Supporting instruments — legitimate roles

| Instrument | Legitimate role |
|------------|-----------------|
| Representation A/B | Positive control: structure vs parameters |
| SciPy DE lab | Observe numerical search dynamics |
| Collective estimation / validation | State change + agreement≠accuracy under fixed models |
| Sensing R0 | Information quality vs quantity (synthetic) |
| Geographic maritime | Passive environment verification |
| U3–U5 workbench | Inspection infrastructure |

None substitutes for agent-centered structural policy learning evidence.

## 6. Evidence quality ladder

1. Content present  
2. Schema / identity valid  
3. Hash integrity  
4. Independent numerical consistency  
5. Observation completeness  
6. Comparable experimental conditions  
7. Attribution of outcome to representation  
8. Learning claim  

Most Studio work reaches levels 1–5 for synthetic protocols. Levels 7–8 for multi-agent structural learning remain **unestablished**.
