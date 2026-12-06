# Design acceptance

**Document type:** Architecture acceptance gate (not implementation acceptance).  
**Governing decision:** [ADR-016](../STRUCTURAL_LEARNING_DESIGN.md).  
**Review tip:** `4493b3f6ea983b3b4789167d8dd31c810ad49917`. Updated inventory review `cccded7de70ecf55e5a1e943726567d5f166d2f8`.

**Next design authority:** [Target architecture](TARGET_ARCHITECTURE.md) contains the architect's proposed decisions for owner review. This historical review's acceptance is not implementation approval.

## 1. Acceptance criteria for *this* design review

| Criterion | Status |
|-----------|--------|
| Central research purpose restated as agent-centered structural learning | Met (ADR-016) |
| Domain objects and change types distinguished | Met — [`CONCEPTUAL_DOMAIN_MODEL.md`](CONCEPTUAL_DOMAIN_MODEL.md) |
| Repository components mapped with dispositions | Met — [`COMPONENT_RESPONSIBILITY_MATRIX.md`](COMPONENT_RESPONSIBILITY_MATRIX.md) |
| Established vs unestablished scientific claims separated | Met — [`SCIENTIFIC_CLAIMS_AND_EVIDENCE.md`](SCIENTIFIC_CLAIMS_AND_EVIDENCE.md) |
| Drift and open decisions registered | Met — [`ARCHITECTURAL_DECISION_REGISTER.md`](ARCHITECTURAL_DECISION_REGISTER.md) |
| Conceptual IA without new UI implementation | Met — [`INFORMATION_ARCHITECTURE.md`](INFORMATION_ARCHITECTURE.md) |
| HOLD / CoAgentics / noncombat boundaries unchanged | Met |
| U6–U9 deferred | Met |
| No fabricated couplings or experimental data | Met |

## 2. Recommended design decisions (for approval)

1. **Accept ADR-016** as the governing research priority over ADR-015’s workbench-centric framing.  
2. **Treat OpenEvolve lineage + structural inspection + historical evaluation records** as the primary *existing* evidence stack for structural change — still inert under HOLD.  
3. **Retain** representation / SciPy / collective / sensing / geographic as supporting instruments with permanent non-claims.  
4. **Isolate** Phase 0 runtime/registry/security until a separate, approved reactivation design exists.  
5. **Freeze** further presentation/feature increments (U6–U9 and similar) pending answers to ADQ-01…ADQ-09.  
6. **Next milestone after this gate:** evidence-first characterization plan for historical OE structure (design of that study), **not** automatic coding.

## 3. Findings summary

- Implementation strength is highest for synthetic numerical/collective integrity and read-only historical program inspection.  
- The original agent≠policy multi-agent runtime exists but is not the active product spine.  
- Product drift toward demos and graphics is real; ADR-016 correctly stops further drift.  
- Late source inventories add concrete HOLD/UI mismatches (dead discover clients, Timeline OE clock, learner framing, `env_status` “allowed_independent”) as DRIFT-11…18 — documentation findings only; no implementation authorized by this gate.  
- No end-to-end multi-agent structural-learning acceptance is possible on current evidence.

## 4. Disposition

### **Accept conceptual design with specific limitations**

**Limitations:**

1. Conceptual acceptance ≠ permission to implement U6–U9 or lift HOLD.  
2. Historical OE evidence remains incomplete for learning claims (provenance gaps).  
3. Supporting instruments must not be marketed as structural policy learning.  
4. Unresolved ADQs require human decisions before any implementation proposal.  
5. CI success on `4493b3f` / U5 verifies software behavior only.

## 5. Explicit non-acceptance

- Implementation acceptance of an agent-centered structural-learning system: **withheld**.  
- Empirical or operational robotics/drone/wargame controllers: **out of scope / rejected**.  
- Claims that Studio currently performs live structural learning: **rejected**.
