# Component Evaluation — Phase 0

**Method:** Source inspection of shallow clones under `vendor_eval/` plus bounded local execution where feasible.  
**Host:** Apple Silicon arm64, macOS 26.6.2, 2026-12-04.  
**Pinned SHAs:** `artifacts/phase0/vendor_shas.txt`.  
**Raw logs:** `artifacts/phase0/`.

Assessment scale: **Verified in source/run** | **Doc/paper only** | **Unavailable this session**.

---

## 1. Evolutionary code engines

### 1.1 Comparison matrix

| Criterion | AlphaEvolve (public) | OpenEvolve | ShinkaEvolve | OpenAlpha_Evolve | CodeEvolve (extra) |
|-----------|----------------------|------------|--------------|------------------|--------------------|
| License | Apache-2.0 | Apache-2.0 | Apache-2.0 | MIT | Apache-2.0 |
| Pin SHA | `c426949` | `3c51b47` (v0.4.1) | `0f1ae68` (v0.0.8) | `0389aea` | `a43fd88` |
| MAP-Elites / QD | Partial (DB variants) | Yes | Archive + novelty | No | Optional CVT-MAP-Elites |
| Islands | Yes | Yes | Yes | Yes | Yes |
| Diff mutation | Yes | Yes | Yes | Yes | Yes |
| Library API | Weak (script) | Strong | Strong | Moderate | CLI + modules |
| Local LLM | Gemini only (shipped) | OpenAI-compat / Ollama | local_openai + APIs | LiteLLM | OpenAI-compat |
| Execution isolation | **Docker hardened** | None (timeout only) | Subprocess only | Docker (basic) | Subprocess + resource monitor |
| Tests executed | Install failed | **97 unit OK** | **13 parent OK** | **9 pytest OK** | **46 unit OK** |
| Bounded LLM run | Unavailable | **Executed** (see §2) | Not executed | Not executed | Not executed |
| Apple Silicon | Docker+Gemini needed | Feasible | Feasible | Docker needed | Requires Python ≥3.13.5 |
| Maintenance | Minimal demo | Active (2026-12) | Active Alpha | Stale (2025-05) | Active (2026-11) |

### 1.2 Engine-by-engine findings

#### Google DeepMind AlphaEvolve (`vendor_eval/alphaevolve`)

- **Verified:** Minimal `/src` loop; Gemini-only LLM client; Docker evaluator with `network_disabled`, `read_only`, `cap_drop=ALL`, mem/CPU/pids; EVOLVE-BLOCK + SEARCH/REPLACE; greedy + islands DB.
- **Unavailable:** Gemini API key; Docker daemon not running; `numba==0.57.0` install failed under uv on this host.
- **Verdict:** Best **sandbox reference**; **not** primary engine (provider lock-in, not a library, incomplete vs paper).

#### OpenEvolve (`vendor_eval/openevolve`)

- **Verified:** MAP-Elites, islands, checkpoints, lineage, cascade eval hooks, process-parallel workers, Ollama-compatible client, `run_evolution` API, EVOLVE-BLOCK enforcement, no real sandbox (`memory_limit_mb`/`cpu_limit` marked unimplemented).
- **Runs:** Unit tests 97/97; Ollama evolution (see §2).
- **Verdict:** **Recommended primary engine** for Phase 1 — best balance of features, embeddability, local LLM support, and maintenance. Thin adapter required; isolation must be added by EvoStrategy.

#### ShinkaEvolve (`vendor_eval/ShinkaEvolve`)

- **Verified:** Weighted/power-law/beam/tournament parent sampling; embedding novelty rejection; AsymmetricUCB bandit over LLM models; SQLite program DB; async runner; local subprocess eval (not containerized).
- **Runs:** sine evaluator `combined_score≈0.1045`, `correct=true`; parent sampling tests 13/13.
- **Verdict:** Strong **secondary reference** for sample-efficiency operators; heavier monolith; default examples assume Headless/commercial models. Do **not** dual-integrate with OpenEvolve.

#### OpenAlpha_Evolve (`vendor_eval/OpenAlpha_Evolve`)

- **Verified:** Modular agents; LiteLLM; diff mutation; islands; JSON DB; Docker `--network none` (no CPU/mem caps); `allowed_imports` prompt-only; crossover config unused; toy defaults (pop 5, gen 2).
- **Runs:** pytest 9/9 with mocked Docker.
- **Verdict:** Educational scaffold only; **no meaningful production advantage** over OpenEvolve/ShinkaEvolve.

#### CodeEvolve (`vendor_eval/codeevolve`) — specification gap

- **Verified:** Islands, inspiration crossover, meta-prompting, depth refinement, MAP-Elites options, subprocess evaluator with `psutil` resource monitor, Apache-2.0, tests 46/46.
- **Constraint:** `requires-python >=3.13.5`.
- **Paper claim (unverified here):** Outperforms OpenEvolve and ShinkaEvolve on 6/9 matched AlphaEvolve-suite tasks with Qwen3-Coder-30B.
- **Verdict:** Serious alternative; defer primary selection change until a matched Phase 0b bake-off if approved. Documented so it is not silently ignored.

---

## 2. Bounded execution results (identical task where possible)

**Task:** OpenEvolve `function_minimization` example (minimize multimodal `f(x,y)`).  
**Model:** Ollama `qwen2.5-coder:7b` @ `localhost:11434/v1`.  
**Budget:** 3 evolution iterations, 1 worker, seed 42.

| Run | Mode | Candidates accepted | Best `combined_score` | Tokens | Outcome |
|-----|------|---------------------|----------------------|--------|---------|
| A | Diff-based | 0/3 (invalid diffs) | 1.2148 (incumbent) | 6411 | Fail generate |
| B | Full rewrite | 3/3 generated; 0 improved | 1.2148 (incumbent) | 5902 | Fail eval (`basinhopping` bad kwargs); **incumbent retained** |

**Interpretation:** Local small coder models struggle with SEARCH/REPLACE discipline. Full rewrite produces candidates; measured evaluation correctly rejects broken code. This validates the “hypothesis ≠ acceptance” design. Improvement was **not** observed under this budget — reported as-is.

**Equivalent Shinka/CodeEvolve LLM runs:** Not executed under matching budget (tooling/API differences). Evaluator-only and unit tests recorded instead.

---

## 3. Agent behavioral evolution components

### LEAR

| Aspect | Finding |
|--------|---------|
| Representation | NetLogo rule strings + optional pseudocode |
| Fitness | Individual energy / resource-score |
| Collective fitness | **Not implemented** |
| Verification | Static NetLogoVerifier + LLM retry |
| Runtime | NetLogo + `py` extension — **not** portable Python agent runtime |
| License | **No LICENSE file** in clone |
| Reuse | Prompt matrix + verifier/retry patterns; not the simulation kernel |

### EvoControl + evotoolkit

| Aspect | Finding |
|--------|---------|
| Repo content | Thin experiment harness only |
| Engine | External `evotoolkit[control_box2d]>=1.0.0rc6` |
| Policy form | `policy(state) -> action` Python strings |
| Strategies | FunSearch / EoH / EvoEngineer interfaces |
| Security | In-process `exec` with weak `SAFE_BUILTINS` |
| Reuse | EvoEngineer-style rich feedback prompts; PPO baseline script |

### ReEvo

| Aspect | Finding |
|--------|---------|
| Mechanism | Short-term reflection → crossover → long-term reflection → elitist mutation |
| Domains | Combinatorial heuristics (TSP, CVRP, etc.) |
| Security | Host subprocess, no sandbox |
| Reuse | Reflection prompt pipeline for candidate generation quality |

---

## 4. Conventional evolutionary computation (smallest suitable set)

| Library | Role for EvoStrategy | Decision |
|---------|----------------------|----------|
| **pyribs** | Quality-diversity archives for **numerical** descriptors / parameter maps | **Adopt later** if needed beyond OpenEvolve’s MAP-Elites |
| **Nevergrad** or **scipy.optimize** | Numerical parameter tuning inside fixed strategy structure | **Adopt scipy first**; Nevergrad if black-box portfolio needed |
| **DEAP** | Classical tree GP / typed GP | **Defer** until Phase 3 if grammar/tree GP required |
| pymoo | Multi-objective numerical EA | Not needed initially |
| PyGAD | Lightweight GA | Redundant with Nevergrad/scipy |

**Do not** integrate multiple overlapping LLM evolution engines. Conventional libs complement OpenEvolve for non-LLM operators only.

---

## 5. Simulation and learning environments

| Env | Fit | Notes |
|-----|-----|-------|
| **MiniGrid** (Gymnasium) | **Primary recommendation** | Spatial obs, discrete moves, lava/hazards, dynamic obstacles, DistShift for regime change; Apple Silicon OK |
| Gymnasium + SB3 | RL baseline | PPO/DQN comparison later |
| PettingZoo | Multi-agent Phase 4 | After single-agent works |
| Mesa / NetLogo | LEAR parity | Avoid NetLogo for core runtime; Mesa optional later |
| Custom thin env | Only if MiniGrid needs resource-collection semantics | Prefer extending MiniGrid objects over new framework |

**Initial env proposal:** MiniGrid-based adaptive navigation + collection under configurable hazards/regime shifts (LavaCrossing / DynamicObstacles / DistShift patterns). Handcrafted baseline must be competent (wall-following + greedy resource bias), not intentionally weak.

---

## 6. Security assessment summary

| Engine | Isolation quality | Gap vs §15 requirements |
|--------|-------------------|-------------------------|
| AlphaEvolve Docker | Strongest of inspected | Needs daemon; Gemini-coupled |
| OpenAlpha Docker | Moderate | No CPU/mem/pids; import allowlist prompt-only |
| CodeEvolve subprocess+psutil | Moderate process limits | Not filesystem/network hardened |
| OpenEvolve | Weak | In-process `importlib` exec |
| ShinkaEvolve | Weak | Subprocess without sandbox |
| ReEvo / EvoControl | Weak | Host exec/subprocess |

**Phase 0 decision:** EvoStrategy must implement its own evaluator isolation (prefer hardened Docker/container or restricted process with network off, FS jail, CPU/mem/timeouts). Do not trust engine defaults.

---

## 7. Selection recommendation

| Role | Choice | Pin |
|------|--------|-----|
| Primary LLM evolution engine | **OpenEvolve** | commit `3c51b473eb5abd37c565a30f3cb441025ebede8c` / package `0.4.1` |
| Patterns to borrow | AlphaEvolve DockerEvaluator; ReEvo reflections; Shinka novelty/bandit; Code-to-Control param split; LEAR verifier/retry | — |
| Explicitly not selected as primary | OpenAlpha_Evolve, public AlphaEvolve `/src`, ShinkaEvolve, ReEvo, EvoControl | — |
| Watch / optional bake-off | CodeEvolve | `a43fd88270e5a38f1e0dda1e7d834f7d7b58f85b` |

Rationale: OpenEvolve provides the needed evolutionary machinery as a library with local LLM support today. Missing capabilities (lifecycle manager, acceptance, rollback, secure sandbox, agent runtime) are EvoStrategy-specific and should not be reinvented inside a second evolution engine.


---

## 8. Amendment v1.1 — OpenSpiel and multiagent learner evolution

### 8.1 OpenSpiel assessment (`vendor_eval/open_spiel`)

| Criterion | Finding |
|-----------|---------|
| Pin | commit `4956843d7375e29a4c986425c66f897d7ac15340`; PyPI `open-spiel==2.0.2` |
| License | Apache-2.0 |
| Implementation | C++ core games + Python bindings; algorithms in C++/Python |
| Imperfect information | Yes (info states) |
| Coop / competitive / general-sum | Yes (documented) |
| CFR | `cfr.CFRSolver`, `CFRPlusSolver`; C++ counterparts |
| Discounted CFR | `discounted_cfr.DCFRSolver` |
| PSRO | `python/algorithms/psro_v2/` (+ jpsro, related) |
| Evaluation | `exploitability`, exact tree tools for small games |
| Deterministic replay | Supported for deterministic solvers/games with fixed seeds where applicable |
| Apple Silicon | **Verified:** `pip install open-spiel==2.0.2` + Kuhn CFR+/DCFR smoke on arm64 macOS |
| Prefer reuse | Yes — do not reimplement game trees / CFR / PSRO kernels |

**Smoke results (2026-12-04):** Kuhn poker, 50 iterations — CFR+ exploitability ≈ 0.00280; DCFR ≈ 0.00320. Logs: `artifacts/phase0/openspiel_smoke.txt`.

### 8.2 Algorithm availability matrix

| Algorithm | In OpenSpiel upstream | In paper listings | Verified runnable public package |
|-----------|----------------------|-------------------|----------------------------------|
| Standard CFR | Yes | — | Yes (smoke) |
| CFR+ | Yes | Seed for evolution | Yes (smoke) |
| Discounted CFR (DCFR) | Yes | Baseline | Yes (smoke) |
| Predictive CFR+ / DPCFR+ / HS-PCFR+ | **No dedicated OpenSpiel module found** (inventory 2026-12-04) | Baselines in paper | **Unavailable in OpenSpiel**; do not assume listings elsewhere |
| VAD-CFR | No | Yes (Listing) | **Unavailable as package** |
| WOP-CFR | No | Yes (Listing) | **Unavailable** (stub repo rejected) |
| Standard / Uniform PSRO | Yes (`psro_v2`) | Seed family | Present; full PSRO demo not run this session |
| SHOR-PSRO / PM-PSRO | No | Yes | **Unavailable as package** |
| Deep CFR / neural PSRO | Deep CFR present in algorithms list | Not compared in paper | Optional later baseline |

**Rule:** Paper source listings are **not** assumed to be complete, licensed, production implementations. Reimplement from listings only with independent tests, or treat as research targets.

### 8.3 Unofficial companion repository

`ItsyaBoiJR/discovering-multiagent-learning-algorithms-with-large-language-models` claims official status but contains a ~78-line normal-form stub with broken install docs. **Do not depend on it.** Prefer OpenSpiel baselines + EvoStrategy-owned reimplementations of distilled cores if/when L3 begins.

### 8.4 Revised demo stack sufficiency

For first **strategic multi-agent** demonstration:

**Sufficient core:** OpenSpiel + OpenEvolve adapter + EvoStrategy lifecycle/eval/sandbox/ablation layer.

**Not required initially:** New game engine, combat simulator, dual evolution engines, NetLogo.

**Still required from EvoStrategy:** acceptance independence, isolation, multi-run seeds, distillation workflow, documentation of uncertainty.


---

## 9. Amendment v1.2 — Swarm environment comparison

See `architecture_amendment_v1.2.md` for full decision. Summary: **PettingZoo + MPE2 primary**; **MAgent2 scale**; **OpenSpiel verification**. Smokes recorded in `artifacts/phase0/pz_magent_smoke.txt`.
