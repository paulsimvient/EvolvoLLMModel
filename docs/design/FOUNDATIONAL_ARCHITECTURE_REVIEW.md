# Foundational architecture review

**Assignment:** Design-only review under ADR-016.  
**Initial local tip at pull:** `091c9ec500f9aef33c67c4443ae065a220c60871`  
**Authoritative review tip:** `4493b3f6ea983b3b4789167d8dd31c810ad49917` (includes ADR-016 + U3–U5 freeze)  
**Method:** Document reconciliation + source inspection. No runtime/frontend implementation changes in this assignment.

## 1. Original intent vs current product

### Original (Phase 0 / design intent)

[`architecture.md`](../architecture.md), [`design_intent_phase1.md`](../design_intent_phase1.md), amendments v1.1–v1.2:

- Computational learning engine coupled to multi-agent simulation.  
- Agent ≠ strategy; shared policies with independent state.  
- Timescales: execution / evaluation / evolution separated.  
- OpenEvolve as provisional evolution engine; Docker isolation for untrusted code.  
- PettingZoo/MPE2 `simple_tag` as abstract demonstrator; OpenSpiel verification-only.  
- CoAgentics deferred; non-operational constraints.

### What Phase 0.1 actually established

Bounded interoperability and isolation evidence for **trusted fixtures** and container availability — not an accepted live generated-policy learning loop. Generated evaluation later placed on **HOLD** ([`phase1a_runtime_integrity_spec.md`](../phase1a_runtime_integrity_spec.md), [`implementation_status.md`](../implementation_status.md)).

### Drift trajectory (Studio era)

Increments 2–14 and U3–U5 grew a **FastAPI + React scientific workbench**:

- Geographic passive lab, SciPy populations, collective fixed-rule games, sealed campaigns, sensing benchmark, representation OLS control, lineage IDE, robot presentation mesh, unified shell.

These are scientifically useful **supporting instruments**, but product attention and default UX repeatedly re-centered on demos and presentation (five workspaces → unified shell → representation residuals / 3D viewport). ADR-015 framed a unifying *structure* question via OLS. **ADR-016 restores agent-centered structural learning as paramount** and freezes further feature migration (U6–U9 deferred).

## 2. Architectural drift register (summary)

Full IDs in [`ARCHITECTURAL_DECISION_REGISTER.md`](ARCHITECTURAL_DECISION_REGISTER.md) (DRIFT-01…18) and section 6 below. Headline drifts:

| ID | Drift | Severity |
|----|-------|----------|
| DRIFT-01 | Primary UX organized as independent experiment protocols, not agent/policy/evidence | High (priority) |
| DRIFT-02 | Representation OLS / SciPy / sensing risk substituting for structural policy learning | High (scientific) |
| DRIFT-03 | Historical runtime/registry/security underused relative to Studio size | Medium |
| DRIFT-04 | Illustrative robot geometry can be misread as experimental observation | Medium (UX) |
| DRIFT-05 | Incomplete OE evaluator provenance vs learning claims | High (evidence) |
| DRIFT-06 | Duplicate state ownership across client stores and protocol sessions | Medium |
| DRIFT-07 | ADR-015 workbench consolidation vs ADR-016 research priority tension | Medium (governance) — **resolved by ADR-016 precedence** |

## 3. Dual architecture today

```text
[A] Historical core (isolated / HOLD)
    runtime.agents · registry · security.isolation · evaluation.trusted_mpe2
         │
         └── trusted fixture MPE2 only; generated path closed

[B] Studio workbench (active)
    lineage (primary historical structural evidence)
    + supporting protocols (representation, collective, SciPy, sensing, geo)
    + U3–U5 shell / observation inspection / shared viewport
```

There is **no implemented accepted bridge** that takes an OpenEvolve structural variant, deploys it as a multi-agent policy, and produces attributed individual/collective learning evidence under isolation.

## 4. Multi-agent representation gap analysis

| Distinction | Historical runtime | Collective Studio | Lineage archive |
|-------------|--------------------|-------------------|-----------------|
| Agent identity | Yes (`Agent.agent_id`) | Yes (`A01`…) | N/A (programs, not agents) |
| Internal state | memory / last obs/action | beliefs / private obs | N/A |
| Model identity | strategy SHA | `model_id` / condition | N/A |
| Program identity | strategy source hash | N/A (fixed rules) | `program_id` + content hash |
| Individual outcomes | per-agent reward | per-agent error | recorded eval metrics |
| Collective outcomes | sum/total reward | group error / disagreement | N/A |
| Experimental context | env_name, seed | protocol, seed, schedule | run, checkpoint, snapshot |

**Conflation risks:** UI “Agents” workspace = fixed-rule estimators, not policy agents. Lineage “robot lab” = presentation over program archive, not actuated robots. Representation “structure” = formula family, not EVOLVE-BLOCK policy structure.

## 5. Data ownership

| Information | Authoritative owner | Duplicate / risk |
|-------------|---------------------|------------------|
| Geo session / particles | Backend geo session | `workbenchStore` mirrors UI |
| Representation experiment | Sealed JSON under representation archive | Client session hook caches |
| Collective live trial | Stateless recompute from seed+actions | Client view index |
| Validation / sensing reports | Sealed archives | Archive UI selection |
| Lineage programs | Checkpoint JSON on disk | Snapshot id binds scan |
| SciPy experiments | Sealed evolution artifacts | Inventory lists |
| Strategy registry | `registry/store` files | Isolated from Studio lineage |
| HOLD policy | `math_discovery` + app 403 | Must not be UI-overridable |

Stale selection mitigated in lineage via snapshot 409 (14C). Cross-protocol selection persistence intentionally limited (U3).

## 6. Evidence infrastructure fitness

Reusable: canonical JSON, SHA-256, atomic publish, schema gates, load-time numerical verify, archive read-only checks, snapshot identity, structural diff, attempt reconciliation.

Deficiencies (document, do not silently “fix” in this assignment):

- Evaluator provenance incomplete for historical OE claims of learning.  
- Non-atomic multi-file archive scans.  
- Shared RNG between some production and reference paths (collective).  
- No independent re-execution under HOLD.  
- Presentation geometry not always labeled as non-observational at every surface.

## 7. Test and CI characterization

Tests establish: software correctness, numerical consistency, data integrity, interface behavior, architectural restrictions (HOLD), and synthetic-protocol reproducibility.

They do **not** establish multi-agent structural policy learning.

**Latest CI at review time (remote tip):**

| Run | SHA | Result |
|-----|-----|--------|
| [47677343546](https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47677343546) | `4493b3f` | success (ADR-016 docs) |
| [47675579474](https://github.com/paulsimvient/EvolvoLLMModel/actions/runs/47675579474) | `1d9b911` | success (U5; ADR-016 baseline cites 112 scientific / 25 browser) |

## 8. Conclusion of review

The repository contains (a) a coherent **historical agent/policy/isolation core** under HOLD, (b) a mature **synthetic scientific instrument workbench**, and (c) a **read-only OpenEvolve evidence stack** closest to the structural-learning question. Architectural priority drifted toward (b) and presentation. ADR-016 correctly freezes further feature growth and requires design acceptance before implementation. **No claim of implementation acceptance for agent-centered structural learning.**
