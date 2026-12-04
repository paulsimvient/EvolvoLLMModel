# Technology Review — Phase 0

**Status:** Verified literature and implementation review for architecture selection.  
**Date:** 2026-12-04  
**Scope:** Identify reusable engineering solutions; not claims of scientific novelty.

Legend: **Peer-reviewed** | **Preprint / white paper** | **Software capability (independently verified in clone)** | **Software claim (docs/paper only)**

---

## 1. Primary supplied references

### 1.1 AlphaEvolve (Google DeepMind)

| Field | Value |
|-------|-------|
| Title | AlphaEvolve: A coding agent for scientific and algorithmic discovery |
| Authors | Novikov, Vũ, Eisenberger, Dupont, Huang, Wagner, et al. |
| Venue | Google DeepMind technical white paper |
| Identifier | arXiv:2506.13131 (16 Jun 2025) |
| Status | **Preprint / white paper** (not a peer-reviewed journal article as of review) |
| Public code | https://github.com/google-deepmind/alphaevolve — commit `c426949` |

**Engineering substance (paper):** LLM ensemble proposes code edits; automated evaluators ground fitness; evolutionary program database retains improving candidates; diff/mutable-region edits; cascaded evaluation; quality-diversity / island diversity; asynchronous evaluation. Applications include math discovery and Google infrastructure heuristics. Notable reported result: 4×4 complex matrix multiplication with 48 scalar multiplications.

**Public implementation vs paper:** `/src` is explicitly a **minimal** local implementation (Gemini API + Docker evaluator). Paper-scale production infrastructure is **not** released. `/maths`, `/omega`, `/matmul_tensor_decompositions` are result artifacts and verification notebooks.

**Reusable patterns:** EVOLVE-BLOCK markers; SEARCH/REPLACE diffs; independent evaluator contract (`evaluate()` → metrics); Docker hardening template; island/greedy databases.

### 1.2 LEAR (Gurkan et al., GECCO 2025)

| Field | Value |
|-------|-------|
| Title | LEAR: LLM-Driven Evolution of Agent-Based Rules |
| Authors | Can Gurkan, Narasimha Karthik Jwalapuram, Kevin Wang, Rudy Danda, Leif Rasmussen, John Chen, Uri Wilensky |
| Venue | GECCO '25 Companion |
| DOI | 10.1145/3712255.3734368 |
| Status | **Peer-reviewed** (conference companion) |
| Public code | https://github.com/can-gurkan/LEAR — commit `4e4a0c3` |

**Engineering substance:** LLM as mutation operator over NetLogo agent rules; zero/one/two-shot prompts; commented-code vs pseudocode mutation; static verifier (syntax, undeclared vars, unsafe interactions); retry with error feedback; individual fitness (energy / resource-score); tournament or fitness-proportional selection.

**Paper limitations (verified against code):** Pseudocode→NetLogo translation is fragile; prompt sensitivity is high; team-level / collective evolution is **not** implemented (individual fitness only). Commented-code mutation outperformed pseudocode.

**Reusable patterns:** mutate→verify→retry graph; commented code prompts; domain verifier; collection/hazard environments as behavioral inspiration for MiniGrid adaptation.

---

## 2. Core related literature (verified titles)

| Work | Citation | Status | Relevance |
|------|----------|--------|-----------|
| Evolution Through Large Models (ELM) | Lehman et al., arXiv:2206.08896 (2022); OpenAI index page | Preprint | LLM as semantic mutation; MAP-Elites; diff mutation |
| Language Model Crossover | Meyerson et al., arXiv:2302.12170 | Preprint | Few-shot crossover over text/code genomes |
| FunSearch | Romera-Paredes et al., Nature 2023 (doi:10.1038/s41586-023-06924-6) | **Peer-reviewed** | Program search + evaluator; islands; evolve function bodies |
| Evolution of Heuristics (EoH) | Liu et al., arXiv:2401.02051 | Preprint | Co-evolve natural-language “thoughts” + code |
| ReEvo | Ye et al., NeurIPS 2024, arXiv:2402.01145 | **Peer-reviewed** | Short/long-term reflection guiding crossover/mutation |
| ShinkaEvolve | Lange et al., arXiv:2509.19349; ICLR 2026 proceedings PDF | Preprint / conference | Sample-efficient program evolution (parent sampling, novelty rejection, bandit LLM) |
| CodeEvolve | Assumpção et al., arXiv:2510.14150; ACL Anthology 2026 Findings | Preprint / conference findings | Reports outperforming OpenEvolve & ShinkaEvolve on 6/9 matched tasks |
| Code Evolution for Control (EvoControl) | arXiv:2601.06845 | Preprint | Executable control policies via LLM evolution; LunarLander |
| Code to Control | arXiv:2609.38733 | Preprint | Structure vs parameters; **no LLM at decision time** after synthesis |
| Code-Space Response Oracles (CSRO) | arXiv:2603.10098 | Preprint | Interpretable multi-agent code policies; PSRO-style |
| Programmatically Interpretable RL (PIRL) | Verma et al., ICML 2018 | **Peer-reviewed** | DSL policies; neurally directed program search |
| Mutation Without Variation | Gurkan et al., GECCO Companion 2026, doi:10.1145/3795101.3814735 | **Peer-reviewed** (companion) | LLM mutation without selection collapses structural diversity |

Classical foundations (standard references; not re-derived here): genetic programming (Koza), grammatical evolution, Cartesian GP, MAP-Elites / quality-diversity (Mouret & Clune), cooperative coevolution, neuroevolution / ERL, continual learning, meta-learning, program synthesis/repair, secure execution of untrusted code.

---

## 3. Technologies overlooked by the original specification (notify)

These are **important** for EvoStrategy and were not listed in §4 of the specification:

1. **CodeEvolve** (Inter Science / inter-science/codeevolve) — open engine with islands, inspiration crossover, meta-prompting, CVT-MAP-Elites; published matched comparisons vs OpenEvolve and ShinkaEvolve. Must be considered before locking the primary engine.
2. **Code to Control** — explicitly separates controller structure (LLM) from numerical parameters (ARS/derivative-free); enforces **LLM-free operational execution**, matching EvoStrategy’s core requirement better than most discovery frameworks.
3. **Mutation Without Variation** — empirical warning that LLM-only mutation without classical variation collapses diversity; supports hybrid mutation as a first-class design constraint, not a later nicety.
4. **Code-Space Response Oracles** — multi-agent interpretable code policies; relevant for Phase 4.
5. **evotoolkit** (PyPI; used by EvoControl) — actual evolution engine behind EvoControl experiments; EvoControl repo itself is only a thin harness.

---

## 4. Engineering takeaways for EvoStrategy

1. Treat LLM outputs as **unverified hypotheses**; only measured evaluation may accept strategies.
2. Prefer **executable policies** that run without LLM inference (AlphaEvolve/FunSearch/Code-to-Control pattern).
3. Use **evaluation cascades** and **independent acceptance** scenarios sealed from the optimizer.
4. Preserve **behavioral diversity** (MAP-Elites / islands); do not rely on LLM mutation alone (Mutation Without Variation).
5. Use **structured evidence**, not full traces, for LLM prompts (ReEvo / EvoEngineer feedback style).
6. Security isolation must be **EvoStrategy-owned**; most open engines are weak here (see `component_evaluation.md`).


---

## 5. Third foundational reference (Amendment v1.1)

### Discovering Multiagent Learning Algorithms with Large Language Models

| Field | Value |
|-------|-------|
| Authors | Zun Li, John Schultz, Daniel Hennes, Marc Lanctot |
| Affiliation | Google DeepMind |
| Identifier | arXiv:2602.16928v3 (2026-05-07) |
| Status | **Preprint** |
| Method | AlphaEvolve evolves CFR and PSRO *component classes* on OpenSpiel; fitness = negative exploitability; train 4 games / test 14 (+ appendix) |
| Discoveries | VAD-CFR, SHOR-PSRO (raw); WOP-CFR, PM-PSRO (distilled via human-guided ablation) |
| Key engineering lesson | LLM search overfits complexity to training games; **ablation/distillation** improves generalization |
| Public code | Paper contains algorithm listings. OpenSpiel upstream lacks VAD/WOP/SHOR/PM. A third-party GitHub repo claiming “official” status was inspected and assessed as an **unverified stub** (not OpenSpiel-integrated). |

### Complementary three-paper map

| Paper | Evolves | EvoStrategy level |
|-------|---------|-------------------|
| AlphaEvolve (2025) | General executable algorithms | Engine patterns + L2/L3 search |
| LEAR (2025) | Agent behavioral rules | L2 behavioral evolution patterns |
| Li et al. (2026) | Multi-agent *learning algorithms* | L3 offline learner evolution |

### Additional overlooked technology (notify)

**Code-Space Response Oracles (CSRO)** (arXiv:2603.10098; AAMAS 2026) — replaces PSRO’s RL oracle with LLM-generated **executable code policies** on OpenSpiel games; uses zero-shot, iterative refinement, or AlphaEvolve. Bridges L2 (interpretable strategies) and PSRO population learning. Highly relevant to wargaming-style explainable policies; elevate to mandatory related work for multi-agent phases.
