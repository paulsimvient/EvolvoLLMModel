# Architectural decision register and drift findings

**Review tip:** `4493b3f6ea983b3b4789167d8dd31c810ad49917`  
**Governance questions (ADR-016 §6):** research question · code-based representations · reuse · evidence · non-claims · boundaries · explicit approval.

## 1. Drift findings

| ID | Component | Original requirement | Actual | Sources | Consequence | Sev. | Disposition |
|----|-----------|----------------------|--------|---------|-------------|------|-------------|
| DRIFT-01 | Studio navigation / U3 shell | Agent/policy learning workbench ([design_intent](../design_intent_phase1.md)) | Protocol catalog of independent experiments | `App.tsx`, `protocolCatalog.ts`, `u3_workbench_shell.md` | Product reads as multi-demo lab | High | Freeze expansion; re-center IA on agents/programs/evidence conceptually |
| DRIFT-02 | Representation OLS / ADR-015 | Supporting instrument | Risk of becoming “the” structure story | `representation_experiment.py`, ADR-015 | Substitutes formula structure for policy structure | High | Keep as positive control; never claim policy learning |
| DRIFT-03 | `runtime`/`registry`/`security` | Primary learning engine path | Isolated; Studio-dominant LOC | `runtime/agents.py`, `security/isolation.py` | Agent-centered path underused | Medium | Isolate; reactivate only with design approval |
| DRIFT-04 | RobotLaboratory 3D | Scientific understanding UI | Illustrative mesh over lineage | `RobotLaboratory.tsx`, ADR-016 §5 | Users may misread as observations | Medium | Retain labeled presentation; no expansion without approval |
| DRIFT-05 | OE evaluator provenance | Verifiable evaluation | Partial fields; incomplete bytes/env pin | `historical_math_evidence.py`, 14B docs | Blocks learning claims | High | Evidence gap; document; no execution lift |
| DRIFT-06 | Client state stores | Single authoritative experiment state | Geo Zustand + representation hook + location reducer | `workbenchStore.ts`, `useRepresentationSession.ts` | Stale/selection complexity | Medium | Document owners; no new state framework now |
| DRIFT-07 | ADR-015 vs ADR-016 | Single priority | Workbench consolidation vs agent-centered learning | ADRs 015–016 | Governance conflict | Medium | **ADR-016 supersedes priority** |
| DRIFT-08 | Collective “Agents” naming | Policy agents | Fixed-rule estimators | `CollectiveWorkspace.tsx` | Terminology conflation | Low | Rename conceptually in docs/IA; avoid rewrite |
| DRIFT-09 | Cross-artifact coupling absence | Eventual coherent learning loop | Correctly absent geo↔OE links | lineage + geo modules | Good isolation; must not be “fixed” by fiction | — | Preserve unavailable links |
| DRIFT-10 | Test volume vs research claim | Scientific acceptance | Strong synthetic CI | CI 47675579474 / 47677343546 | False confidence risk | Medium | Separate CI from learning acceptance |
| DRIFT-11 | `workbenchStore` + `api.client` math discover | HOLD-closed discovery; no live OE from UI | Dead hooks: `startMath` → `/api/math/discover`, unused `mathHistory` / inventory loaders | `store/workbenchStore.ts`, `api/client.ts` | Implies a live control path that always 403s | Medium | **Resolved in E1** — removed unused client/store discovery paths; backend `/api/math/discover` 403 + HOLD tests retained |
| DRIFT-12 | Geographic `Timeline` OpenEvolve track | Independent clocks; no OE↔geo coupling | Track reads `mathJob` never set from UI; labeled “OpenEvolve / math” | `panels/Timeline.tsx` | Visual adjacency implies live OE evaluation | Medium | **Resolved in E1** — OE/math track removed; speed chart title is geographic-only; no replacement OE timeline |
| DRIFT-13 | RobotLaboratory / HeaderBar framing | Presentation ≠ observation; HOLD non-claims | Copy uses “PROGRAM DISCOVERY”, “Computational learner”, “learning laboratory” | `RobotLaboratory.tsx`, `HeaderBar.tsx`, `LineageWorkspace.tsx` | Language overclaims relative to inert archive | Medium | Review copy only; no new robot lab features |
| DRIFT-14 | `env_status.execution_policy` | Health reflects actual HOLD | Reports `math_discovery_openevolve = "allowed_independent"` while `start_job` always HOLD | `studio/env_status.py`, `math_discovery.py` | Operators may believe OE launch is open | High | **Resolved in E0** (`7b66fc1`) — health reports `HOLD`; restriction unchanged |
| DRIFT-15 | `isolation` ↔ `trusted_mpe2` import cycle | Clear eval/isolation boundary | Mutual import via lazy wrapper | `security/isolation.py`, `evaluation/trusted_mpe2.py` | Coupling complicates HOLD-era maintenance | Low | Review facade; no behavior change without approval |
| DRIFT-16 | `outcomes` / live `registry` callers | Phase 0.1 outcome vocabulary + registry product path | `outcomes` has zero `src/` callers; `registry.store` only tests | `outcomes/__init__.py`, `registry/store.py` | Orphan cores inflate perceived agent stack | Low | Deprecate outcomes as live path; retain registry as HOLD-era contract |
| DRIFT-17 | App lifespan demo loops | Evidence-first posture under ADR-016 | Lifespan starts geo runner + trusted MPE2 continuous loop regardless of default UI | `studio/app.py`, `sim_control.py` | Demo workbench boot competes with lineage-first intent | Medium | Review eager loops; ADQ-02 related |
| DRIFT-18 | SensingWorkspace dual mount | One job per surface | Duplicate helper branches remain; App selects one direct sensing surface, Analysis has a separate instance | `ExperimentalEvidence.tsx`, `ComputationalEngineering.tsx` | Residual duplicate paths; simultaneous mounting not established | Low | Review reachability/lifecycle before any cleanup |

## 2. Unresolved decisions (require explicit approval)

| ID | Question | Options (conceptual) | Default until decided |
|----|----------|----------------------|------------------------|
| ADQ-01 | What is the minimal first *agent-centered* evidence package after design acceptance? | (a) deepen OE historical structural characterization only; (b) trusted-fixture multi-agent + fixed policies only; (c) design a future HOLD-gated eval path on paper | (a) per STRUCTURAL_LEARNING_DESIGN next step |
| ADQ-02 | How should Studio default landing present primary vs supporting protocols? | Lineage-first vs representation-first vs neutral catalog | Defer UI change; document intent only |
| ADQ-03 | When, if ever, to reopen generated-code evaluation? | Never in near term / separate human gate with isolation acceptance | **HOLD unchanged** |
| ADQ-04 | Is MPE2 still the preferred abstract multi-agent environment for structural policy studies? | Keep v1.2 / revisit | Keep as historical selection; no new env |
| ADQ-05 | Should “Agents” UI be renamed to avoid policy conflation? | Rename / annotate / leave | Annotate in docs; implementation deferred |
| ADQ-06 | Scope of U3–U5 reuse without further presentation increments | Freeze / limited bugfix only | **Freeze U6–U9** |
| ADQ-07 | Relationship of registry store to lineage archive | Keep separate / eventual bridge design | Keep separate |
| ADQ-08 | Cleanup of dead HOLD discovery UI/store paths and Timeline OE track | Strip now / keep for 403 smoke / defer | **Implemented in E1** (DRIFT-11/12): remove obsolete frontend discovery presentation only; retain backend denial + HOLD tests; no U6–U9, no OE activation |
| ADQ-09 | Whether `env_status` HOLD misreport is a docs-only finding or an approved one-line health fix | Docs only / approved health-string fix | **Implemented in E0** — health-string fix only; HOLD behavior unchanged |

## 3. Design governance checklist (mandatory for future increments)

1. Research question?  
2. Relation to code-based computational representations?  
3. Reuse of existing capabilities?  
4. Evidence that would support the claim?  
5. Claims that remain unestablished?  
6. Consistent with HOLD and noncombat boundaries?  
7. Explicit architectural approval before implementation?

If unanswered → **defer**.

## 4. Explicitly rejected directions (this gate)

- U6–U9 feature migration  
- New visualization / simulation / framework engines  
- Adaptive combat / drone / targeting policies  
- Fabricated OE↔geo↔sensing links  
- Lifting HOLD as a side effect of design docs  
- CoAgentics modification  
- Automatic progression to implementation

## 5. Architect's proposed dispositions

See [Target architecture §8](TARGET_ARCHITECTURE.md) for recommended decisions on all nine ADQs. Owner-authorized engineering: **E0** (ADQ-09 / DRIFT-14), **E1** (ADQ-08 / DRIFT-11–12). Remaining open for architect decision: ADQ-01…07 and DRIFT-13, 15–18. HOLD and noncombat scope remain invariant.

### E1 scope note (ADQ-08)

Removed only confirmed-unused frontend discovery clients and the geographic Timeline OpenEvolve track. Preserved: lineage/evolution workspace `fetch` paths, backend discover denial, HOLD health metadata, geographic seek/speed/prediction charts. This cleanup does not establish multi-agent structural learning.
