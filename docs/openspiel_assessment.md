# OpenSpiel Technology Assessment — Phase 0 / Amendment v1.1

**Repository:** `vendor_eval/open_spiel`  
**Upstream:** https://github.com/google-deepmind/open_spiel  
**Pin:** git `4956843d7375e29a4c986425c66f897d7ac15340`; PyPI `open-spiel==2.0.2`  
**License:** Apache-2.0  
**Assessment date:** 2026-12-04  
**Host:** Apple Silicon arm64, macOS 26.6.2

## Verdict

OpenSpiel is **suitable as the primary strategic gaming environment** for EvoStrategy’s first competitive / imperfect-information multi-agent demonstration. Prefer its games and solvers over new infrastructure.

## Criterion evaluation

| Criterion | Finding | Evidence class |
|-----------|---------|----------------|
| C++ computational core | Games and many algorithms implemented in C++; exposed via `pyspiel` | Verified in tree (`open_spiel/games`, `open_spiel/algorithms/*.cc`) |
| Python integration | First-class: `pip install open-spiel`; `import pyspiel` + `open_spiel.python.algorithms` | Verified install + smoke |
| Imperfect-information games | Supported; infosets via `information_state_string` / related APIs | Verified in CFR source + docs |
| Existing game environments | **137** registered names in installed wheel; includes paper families | Verified runtime list |
| Cooperative / competitive | Zero-sum, general-sum, cooperative, simultaneous/turn-based documented | Docs (OpenSpiel paper/README) |
| Information-state representation | Explicit info-state strings/tensors used by tabular CFR | Verified `cfr.py` |
| Existing learning algorithms | Broad suite: CFR family, MCCFR, PSRO v2, RL learners, search, etc. | `docs/algorithms.md` + tree |
| CFR | `CFRSolver`, `CFRPlusSolver` (Python); C++ solvers also present | Smoke + source |
| Discounted CFR | `discounted_cfr.DCFRSolver`, `LCFRSolver` | Smoke + source |
| PSRO | `open_spiel.python.algorithms.psro_v2` (+ jpsro) | Source present; full loop not executed this session |
| Evaluation interfaces | `exploitability`, expected returns, playthrough tools | Smoke used `exploitability` |
| Deterministic replay | Tabular CFR+ identical exploitability across two independent 100-iter runs | Verified `determinism_match True` |
| Apple Silicon compatibility | Official macOS arm64 wheels; install succeeded | Verified |
| Computational performance (local) | Kuhn CFR+/DCFR 200 iters ≈ **0.07–0.08 s**; Leduc 200 iters ≈ **13 s** | Measured `artifacts/phase0/openspiel_perf.txt` |
| Licensing / dependencies | Apache-2.0; runtime deps small (`absl-py`, `numpy`, `attrs`, `ml-collections`, `pyyaml`, `scipy`) | `pyproject.toml` + install log |

## Games relevant to Li et al. (2026)

| Family | Registered examples (subset) |
|--------|------------------------------|
| Kuhn | `kuhn_poker`, `python_kuhn_poker` |
| Leduc | `leduc_poker`, `repeated_leduc_poker` |
| Goofspiel | `goofspiel` |
| Liar’s Dice | `liars_dice`, `liars_dice_ir`, `python_liars_poker` |
| Blotto | `blotto` |
| Battleship | `battleship` |

Start Phase demos with **Kuhn** (fast exact eval), then **Leduc**, then larger Goofspiel / Liar’s Dice configs matching paper train/test splits where computationally feasible.

## Algorithm availability vs amendment list

| Algorithm | Availability | Notes |
|-----------|--------------|-------|
| Standard CFR | **Yes** — OpenSpiel | Use as baseline |
| CFR+ | **Yes** — OpenSpiel | Paper seed; smoke OK |
| Discounted CFR | **Yes** — `DCFRSolver` | Smoke OK |
| Predictive CFR / PCFR+ | **Not found** as dedicated OpenSpiel module this assessment | Do not assume present; reimplement or cite external code if required |
| VAD-CFR | **No public OpenSpiel package** | Paper listing only |
| WOP-CFR | **No verified package** | Paper listing; unofficial stub rejected |
| Standard PSRO | **Yes** — `psro_v2` | Prefer reuse |
| SHOR-PSRO | **No public package** | Paper listing only |
| PM-PSRO | **No public package** | Paper listing only |
| Conventional RL | **Yes** — multiple OpenSpiel RL algorithms + external SB3 for other envs | Paper did not compare Deep CFR / neural PSRO |

## What EvoStrategy should not rebuild

- Extensive-form game tree / infoset infrastructure
- Exploitability computation for small/medium games
- Baseline CFR / CFR+ / DCFR / PSRO trainers
- Standard poker / Goofspiel / dice / Blotto / Battleship rules

## Gaps EvoStrategy must still supply

- Lifecycle, sealed acceptance, sandbox for evolved code
- Ablation/distillation workflow with human review
- Multi-run evolutionary statistics (paper lacked these)
- Optional reimplementation of distilled WOP/PM cores **only if** L3 demo requires them
