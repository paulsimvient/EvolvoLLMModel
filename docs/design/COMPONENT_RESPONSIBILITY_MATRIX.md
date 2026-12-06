# Component responsibility matrix

**Review tip:** `4493b3f6ea983b3b4789167d8dd31c810ad49917`  
**Method:** Source inspection of modules under `src/evostrategy/` and `frontend/src/` plus associated tests. Filenames alone are not authority.

Disposition codes: **R** retain · **C** consolidate · **I** isolate · **D** deprecate (docs-only recommendation) · **V** review further before any change.

## 1. Historical multi-agent core (Phase 0 / 0.1)

| Component | LOC≈ | Intended | Actual | State owner | Research relation | Tests | Disp. |
|-----------|-----:|----------|--------|-------------|-------------------|-------|------|
| `runtime/agents.py` | 114 | Shared policy, per-agent memory | Trusted-fixture MPE2 host rollout only; exact SHA gate | Ephemeral episode | Direct (agent≠policy) | `test_registry_runtime`, trust tests | **I** |
| `security/isolation.py` | 334 | Docker isolation for untrusted `select_action` | Implemented; generated path held closed | Container session | Boundary for future policy eval | `test_trust_boundary`, hold | **R/I** |
| `security/untrusted_action_worker.py` | 83 | IPC worker for candidates | Present; not used under HOLD | Worker stdin/out | Boundary | trust/hold | **I** |
| `registry/store.py` | 197 | Versioned strategy registry | File+JSON registry; promotion restricted | Registry files | Policy artifact store | `test_registry_runtime`, review_* | **I** |
| `evaluation/trusted_mpe2.py` | 165 | Trusted MPE2 evaluation | Fixture connectivity path | Eval artifacts | Historical interoperability | registry/runtime | **I** |
| `outcomes/__init__.py` | 92 | Outcome taxonomy | Pure `classify_experiment`; **zero `src/` callers** | none | Orphan Phase-0.1 vocabulary | none | **D** |
| `evaluation` ↔ `isolation` | — | Clear boundary | Mutual import cycle (lazy wrapper) | — | HOLD perimeter coupling | trust/hold | **V** (DRIFT-15) |

**Finding:** The original agent-centered runtime exists but is **isolated and HOLD-gated**. Studio growth did not extend it into live structural policy learning.

## 2. Studio computational backend

| Component | LOC≈ | Intended | Actual | State owner | Research relation | Tests | Disp. |
|-----------|-----:|----------|--------|-------------|-------------------|-------|------|
| `studio/app.py` | 440 | FastAPI composition | Routes + HOLD; lifespan starts geo + MPE2 loop | Process | Shell | many | **C/V** (DRIFT-17) |
| `studio/env_status.py` | 90 | Health probes | Stale `execution_policy` claims OE “allowed_independent” | none | Misreports HOLD | none dedicated | **V** (DRIFT-14) |
| `lineage_inventory.py` | 649 | Read-only OE lineage | Inventory, snapshot, structural hooks | Archive FS | **Primary historical evidence** | lineage, scientific_evidence, historical_attempts | **R** |
| `structural_diff.py` | 71 | Static source/AST compare | Diff classification | Derived | Structural-change inspection | lineage/IDE tests | **R** |
| `historical_math_evidence.py` | 135 | Scalar/provenance checks | Bounded independent point checks | Derived | Eval≠verify | scientific_evidence_core | **R** |
| `historical_attempts.py` | 224 | Generation attempt reconciliation | Missing-candidate visibility | Logs+archive | Failure evidence | historical_attempts | **R** |
| `math_discovery.py` | 303 | OE launch + HOLD | Discover blocked 403 | Jobs dir unused for live | Boundary | execution_hold | **R** |
| `evolution_experiments.py` | 660 | SciPy DE populations | Sealed numerical search | evolution artifacts | Parameter-change support | evolution, math_verification | **R** |
| `math_verification.py` | 208 | Independent scalar verify | Stdlib objective recompute | Derived | Numerical integrity | math_verification | **R** |
| `evidence_integrity.py` | 206 | Seal/hash/schema | Canonical JSON + SHA-256 | Artifact bytes | Integrity≠truth | evidence_integrity | **R** |
| `collective_game.py` | 79 | Fixed-rule estimation | Homogeneous v1 model | Request/response | State change under fixed model | collective_game | **R** |
| `collective_diversity.py` | 181 | Fixed rule diversity | v2 study | Request/response | Model heterogeneity support | collective_game | **R** |
| `collective_validation.py` | 218 | Fixed 192-trial protocol | Independent reference protocol | Report files | Agreement≠accuracy evidence | collective_validation | **R** |
| `collective_archive.py` | 197 | Read-only validation archive | No sim on load | Archive FS | Evidence browsing | collective_archive | **R** |
| `representation_experiment.py` | ~340+ | Structure vs params positive control | OLS A vs B on y=x² | representation artifacts | **Positive control only** | representation_experiment | **R** |
| `sensing_benchmark.py` | 175 | Stationary instruments | Offline synthetic means | sensing artifacts | Info-quality support | sensing_benchmark | **R** |
| `campaigns.py` | 214 | Sealed SciPy campaigns | Lifecycle seal/execute | campaign dirs | Accounting support | campaigns | **R** |
| `sim_control.py` | 204 | Trusted MPE2 loop | Legacy continuous loop | In-memory | Historical | session_* | **I** |
| `geo/maritime_lab.py` | large | Passive geographic benchmark | Synthetic tracers | Geo sessions | Environment support | maritime_* | **I** |
| `geo/competition.py` | — | Prediction models | Blue/Red forecast | Session | Not policy learning | competition | **I** |

## 3. Frontend

| Component | Intended | Actual | State owner | Research relation | Disp. |
|-----------|----------|--------|-------------|-------------------|------|
| `App.tsx` + `WorkbenchShell` / `protocolCatalog` | Unified experiment shell (U3) | Protocol explorer + perspectives | `location` reducer | Presentation infrastructure | **C/R** |
| `lab/RepresentationWorkbench` + viewport/* | Representation inspection (U4–U5) | Residuals, shared geometry | Representation session hook | Supporting math UI | **R** (freeze expansion) |
| `workspaces/LineageWorkspace` + RobotLaboratory | Historical program inspection | Structural IDE + illustrative 3D | Lineage API | **Closest primary UI** | **R**; robot lab = presentation only |
| `CollectiveWorkspace` | Fixed-rule agents UI | Live prefix replay | Ephemeral fetch | Supporting | **R** |
| `EvolutionWorkspace` | SciPy populations | Numerical lab | Evolution API | Supporting | **R** |
| `AnalysisWorkspace` / Validation / Sensing / Campaigns | Evidence surfaces | Multi-surface analysis | Mixed | Supporting | **C** |
| `store/workbenchStore.ts` | Geo session UI state | Zustand geo/layers **plus** dead `startMath`/inventory hooks | Client | Geographic live; OE discover orphaned | **C/I** (DRIFT-11) |
| `api/client.ts` | Typed Studio fetch | Includes `mathDiscover` HOLD client | none | HOLD surface | **C** with store |
| `panels/Timeline.tsx` | Geographic playback | Frame seek + ghost OpenEvolve/`mathJob` track | Store | Implies live OE clock | **V** (DRIFT-12) |
| `panels/HeaderBar.tsx` | Perspective/protocol nav | Brand “Computational learning laboratory” | Store health/geo | Framing overclaim risk | **V** (DRIFT-13) |
| `map/MapWorkbench` | Geographic world | MapLibre passive viz | Geo session | Not structural learning | **I** |

## 4. Dependency sketch (actual)

```text
studio/app
  ├─ lineage_inventory → structural_diff, historical_math_evidence
  ├─ math_discovery (HOLD)
  ├─ evolution_experiments → evidence_integrity, math_verification
  ├─ representation_experiment → evidence_integrity
  ├─ collective_* → (diversity → game)
  ├─ campaigns → evolution_experiments
  ├─ sensing_benchmark → evidence_integrity
  ├─ sim_control → runtime.agents (trusted fixture only)
  └─ geo/* (independent session clock)

runtime/agents ──trusted──► mpe2
security/isolation ──HOLD──► (not entered for generated)
```

No production edge from lineage archive → geographic entities or sensing instruments. Do not invent one.

## 5. Recommended consolidations (conceptual only)

1. Treat **lineage + structural_diff + historical_math_evidence + historical_attempts** as the primary *research evidence stack*.  
2. Treat representation / SciPy / collective / sensing / geographic as **supporting instruments** with explicit non-claims.  
3. Keep Phase 0 runtime/registry/security **isolated** until a design-approved reactivation path exists; HOLD remains.  
4. Freeze U6–U9 presentation growth; reuse U3–U5 shell without redefining the product around it (ADR-016).  
5. Avoid merging incompatible temporal axes into one “universal observation” model without explicit protocol adapters.  
6. Source-level follow-up inventories (frontend shell; runtime/studio packages) confirm: primary structural-learning UI remains lineage (+ inert robot presentation); highest cleanup value without lifting HOLD is dead discover clients, Timeline OE track, learner/discovery copy, and `env_status` HOLD misreport (DRIFT-11…14).
