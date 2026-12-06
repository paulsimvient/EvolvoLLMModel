# Architecture Decision Records — Phase 0

Each ADR awaits review before Phase 1.

---

## ADR-001: Primary evolutionary engine = OpenEvolve

**Problem:** Need one LLM-guided evolutionary engine without rebuilding population management, MAP-Elites, islands, checkpoints, and prompt scaffolding.

**Alternatives considered:**

1. Google AlphaEvolve public `/src`
2. OpenEvolve
3. ShinkaEvolve
4. OpenAlpha_Evolve
5. CodeEvolve
6. Custom engine from scratch

**Selected:** OpenEvolve 0.4.1 / commit `3c51b473eb5abd37c565a30f3cb441025ebede8c`.

**Evidence:**

- Source inspection: MAP-Elites, islands, checkpoints, lineage, library API, Ollama support.
- Unit tests: 97 passed on Apple Silicon.
- Bounded Ollama runs executed; incumbent retention under failed candidates verified.
- Apache-2.0.

**Trade-offs:** Weak built-in sandbox; process-parallel design requires serializable evaluators; local small models may fail diff format.

**Limitations:** Not a strategy lifecycle/acceptance system. Paper claims of CodeEvolve superiority under matched budgets not reproduced here.

**Reconsider if:** Matched bake-off shows CodeEvolve/ShinkaEvolve materially better cost/quality for agent-policy tasks; or OpenEvolve becomes unmaintained.

---

## ADR-002: Do not dual-integrate multiple LLM evolution engines

**Problem:** Spec forbids overlapping engines in the operational architecture.

**Selected:** Single primary engine behind a thin adapter interface (`EvolutionEngine`). Patterns (reflection, novelty, Docker) may be reimplemented or borrowed as **EvoStrategy code**, not as second engines.

**Trade-offs:** May forgo Shinka bandit/novelty until reimplemented; reduces dependency sprawl.

**Reconsider if:** Adapter proves unable to express a required operator that only exists in another engine and extract-porting fails.

---

## ADR-003: Strategy representation = restricted Python functions with EVOLVE-BLOCK

**Problem:** Need expressive, executable strategies without inventing a language.

**Alternatives:** Typed expression trees; ASTs; decision trees; DSL; NetLogo rules (LEAR).

**Selected:** Restricted Python `select_action(...)` inside EVOLVE-BLOCK markers; AST validation + sandbox execution.

**Evidence:** Matches AlphaEvolve/OpenEvolve/EvoControl patterns; LLM training data favors Python; no custom language maintenance.

**Trade-offs:** Higher security risk than a tiny DSL; mitigated by sandbox + allowlists.

**Reconsider if:** Security isolation proves inadequate for Python expressiveness, or a verified DSL reduces risk without losing capability.

---

## ADR-004: Security isolation owned by EvoStrategy (container-first)

**Problem:** Spec §15 requires isolation beyond AST checks; inspected engines are mostly weak.

**Alternatives:** Trust OpenEvolve timeouts; OpenAlpha Docker; AlphaEvolve Docker; bubblewrap/seatbelt; RestrictedPython only.

**Selected:** Phase 1: hardened local container evaluation (Docker or equivalent) modeled on AlphaEvolve’s `DockerEvaluator` (network off, read-only root, dropped caps, mem/CPU/pids/timeout). Fallback: isolated process with equivalent controls if containers unavailable (document degraded security).

**Evidence:** AlphaEvolve source implements strongest pattern; OpenEvolve explicitly lacks resource limits; Docker daemon was down during Phase 0 so runtime verification deferred.

**Trade-offs:** Operational dependency on container runtime; slower eval.

**Reconsider if:** A lighter WASM/interpreter sandbox proves sufficient for the restricted strategy API.

---

## ADR-005: Initial environment = MiniGrid-based navigation/collection

**Problem:** Need small established env with spatial obs, movement, hazards, seeds, and regime change — prefer not building a sim framework.

**Alternatives:** LEAR NetLogo envs; LunarLander (EvoControl); fully custom gridworld; Mesa.

**Selected:** MiniGrid (Farama) under Gymnasium, configured for adaptive resource collection / navigation with hazards and DistShift-style regime changes. Thin wrappers allowed; no new simulation framework.

**Evidence:** Matches §16 requirements; Apple Silicon supported; SB3 baselines available.

**Trade-offs:** May need light custom objects for multi-resource collection akin to LEAR Collection Hazardous.

**Reconsider if:** MiniGrid wrappers become larger than a transparent custom MiniGrid-subclass env of similar size.

---

## ADR-006: Conventional EC stack = scipy (+ optional pyribs later)

**Problem:** Need numerical mutation/optimization without LLM waste; QD for parameters.

**Selected:** Phase 1–2: no separate EC lib required beyond OpenEvolve. Phase 3: `scipy.optimize` for parameter tuning; add `pyribs` only if numerical QD archives are needed outside OpenEvolve’s program MAP-Elites. Defer DEAP/pymoo/PyGAD/Nevergrad unless a concrete gap appears.

**Trade-offs:** Less “batteries included” for classical GP trees until needed.

---

## ADR-007: Independence from CoAgentics

**Problem:** Spec requires EvoStrategy exist entirely outside CoAgentics.

**Selected:** New repository at `.../code/EvoStrategy` with its own git history; no imports, services, or UI dependencies on CoAgentics.

**Evidence:** Repo created separately; CoAgentics not modified.

---

## ADR-008: Defer CodeEvolve as primary pending bake-off

**Problem:** CodeEvolve reports better matched-benchmark results but was absent from the original shortlist and needs Python ≥3.13.5.

**Selected:** Document as high-priority alternative; keep OpenEvolve for Phase 1 unless review requests a Phase 0b bake-off on the MiniGrid agent task.

**Evidence:** Literature + unit tests; no matched LLM evolution bake-off executed this session.


---

## ADR-009: Adopt three adaptation levels (execution / strategy evolution / learner evolution)

**Problem:** Li et al. (2026) show LLM evolution can modify *learning algorithms*, which is a different concern from evolving behavioral strategies (LEAR) or general programs (AlphaEvolve).

**Selected:** Explicit L1 / L2 / L3 separation. L3 is offline-only; L1 never requires LLM.

**Trade-offs:** More conceptual surface; clearer safety and product boundaries.

**Reconsider if:** Empirical work shows L3 provides no practical value beyond L2 for target games.

---

## ADR-010: OpenSpiel is the primary environment for the first competitive multi-agent demonstration

**Problem:** Need imperfect-information, multi-agent, evaluable strategic games without building a simulator.

**Alternatives:** MiniGrid/PettingZoo first; NetLogo; custom wargame; Gymnasium-only.

**Selected:** **OpenSpiel** for competitive/strategic multi-agent track. Retain MiniGrid for single-agent adaptive navigation/collection track (ADR-005 amended, not deleted).

**Evidence:** Paper uses OpenSpiel; Apache-2.0; pip wheel works on Apple Silicon; CFR+/DCFR smoke passed; CFR/PSRO present.

**Trade-offs:** Exact exploitability limited to relatively small games; C++/Python build complexity for from-source mods (wheels mitigate).

**Reconsider if:** OpenSpiel cannot express a required fictional crisis game without disproportionate custom C++ work — then prefer Python-level game registration or a thin custom EFG, still avoiding combat ops systems.

---

## ADR-011: Algorithmic ablation and distillation are first-class

**Problem:** LLM-evolved learners accumulate training-specific complexity that can hurt generalization (Li et al.).

**Selected:** Support controlled component removal, paired evaluation (correctness, performance, latency, complexity, generalization), dual registry entries (raw + simplified), independent acceptance, **human review required initially**.

**Trade-offs:** Extra eval cost; human bottleneck until automation criteria exist.

**Reconsider if:** Automated ablation with sealed-test IQM reliably matches human distillation quality.

---

## ADR-012: Do not treat paper algorithm listings or unofficial repos as production dependencies

**Problem:** VAD/WOP/SHOR/PM are central scientifically but not verified as maintainable packages.

**Selected:** Baseline against OpenSpiel CFR+/DCFR/PSRO. Treat paper listings as specifications for optional reimplementation under EvoStrategy tests. Reject the inspected unofficial “official implementation” stub.

**Evidence:** No matches in OpenSpiel tree; stub repo quality failure.

---

## ADR-005 (amended): Dual environment tracks

**Amendment:** MiniGrid remains preferred for **single-agent** continual navigation/collection. OpenSpiel is preferred for **first competitive multi-agent / imperfect-info** demonstration (ADR-010). Do not force one env to serve both demos if it increases complexity.


---

## ADR-013: Primary demonstrator = PettingZoo/MPE2 swarm; OpenSpiel = verification

**Problem:** Product goal is swarm attack–defend collective behavior, not poker solver optimization.

**Selected:** PettingZoo Parallel API + MPE2 as primary simulation; MAgent2 for large-N follow-on; OpenSpiel retained for L3/game-theoretic verification only.

**Evidence:** Apple Silicon smokes for MPE2 tag/adversary and MAgent2 pursuit/battle; OpenSpiel exact eval does not scale to swarm populations.

**Trade-offs:** Weaker formal exploitability on the demonstrator env; must define collective metrics ourselves.

**Reconsider if:** MPE2 cannot express required partial observability / team structure without a thin custom ParallelEnv that exceeds MAgent2 complexity—or CoAgentics mandates a different event model.

---

## ADR-014: Design CoAgentics-facing schemas now; integrate later

**Problem:** Avoid a second monolithic sim that must be rewritten for CoAgentics.

**Selected:** Stable language-independent schemas for state/events/strategies/evidence/acceptance; keep enginedetails behind the boundary. No CoAgentics code changes in Phase 0–1.

**Reconsider if:** Schema design blocks Phase 1 demo—then ship minimal JSON event log first, version schemas immediately after.


---

## Phase 0 freeze (2026-12-04)

The following decisions are **frozen** pending only blocker-driven reconsideration:

| ADR | Freeze statement |
|-----|------------------|
| ADR-001 | OpenEvolve provisional primary engine |
| ADR-002 | Single evolution engine |
| ADR-003 | Restricted Python + EVOLVE-BLOCK |
| ADR-004 | EvoStrategy-owned isolation (container-preferred) |
| ADR-007 | Independent of CoAgentics during development |
| ADR-009 | L1 / L2 / L3 separation |
| ADR-010 | OpenSpiel = verification (not primary swarm sim) |
| ADR-011 | Ablation/distillation first-class + human review |
| ADR-012 | No reliance on unverified paper algorithm packages |
| ADR-013 | **PettingZoo/MPE2 `simple_tag` primary demonstrator** |
| ADR-014 | CoAgentics schemas now; integration later |

Amendment: ADR-005 MiniGrid demoted; swarm demonstrator supersedes MiniGrid-first path.

---

## ADR-015: Unified computational learning laboratory (Increment 14)

**Problem:** Five primary workspaces competed for attention as unrelated demos. The laboratory lacked a single experimental question binding World, observations, computational representations, evaluation, and evidence.

**Selected:** Reorganize Studio around one question — *How does changing the structure of a computational program change its ability to understand and solve a problem?* — with:

1. One active **experiment context** owning selected evidence.
2. Three **perspectives** (Experiment World / Computational Engineering / Experimental Evidence), not three new applications.
3. Existing protocols (representation comparison, collective estimation, geographic transport, SciPy search, OpenEvolve lineage archive, stationary sensing) as **experiment types** under that shell.
4. World visualization determined by the active experiment type (mathematical surface for representation; map only for geographic).
5. Evidence relationships as a thin JSON graph over existing seal/hash/verify primitives — no new orchestration framework.

**Primary Increment 14 demonstrator:** Fixed least-squares comparison of \(A(x)=a+bx\) vs \(B(x)=a+bx^2\) on synthetic \(y=x^2\) with matched parameter counts, sealed records, and independent recomputation.

**Explicit non-claims:** This demonstrator does not establish autonomous robot learning, OpenEvolve structural discovery, generated-code execution, or a geographic learning loop. Generated-code HOLD remains closed. Geographic maritime remains an independent transport protocol.

**Trade-offs:** Navigation remount updates Playwright selectors; legacy five-tab muscle memory is replaced by perspective + protocol picker.

**Reconsider if:** A single experiment context cannot express a required protocol without coupling unrelated clocks; or independent verification of the representation protocol fails reproducibility gates.


---

## ADR-016: Agent-centered structural learning and design-first gate

The product's motivating question concerns code-based computational policy representations and individual/collective behavior, not a general collection of scientific dashboards. [Governing decision](STRUCTURAL_LEARNING_DESIGN.md) supersedes ADR-015's priority and freezes U6–U9 pending design review. Existing evidence and experimental protocols remain independently scoped. No generated execution, adaptive entity control, military/drone policy development, or operational integration is authorized. This decision changes documentation only.
