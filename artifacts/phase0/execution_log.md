# Phase 0 Execution Log

Host: Apple Silicon (arm64), macOS 26.6.2
Date: 2026-12-04
Python: 3.12.13 (OpenEvolve/Shinka), 3.13.5 (CodeEvolve)
Local LLM: Ollama `qwen2.5-coder:7b`
Docker daemon: unavailable during Phase 0 (`Cannot connect to the Docker daemon`)
Commercial API keys: none configured

## Commands and results

### Vendor clones
All repositories cloned shallow into `vendor_eval/` (see `vendor_shas.txt`).

### OpenEvolve
- Install: `uv venv .venv --python 3.12 && uv pip install -e ".[dev]"`
- Unit tests: `python -m unittest tests.test_database tests.test_code_utils -v` → **97 passed**
- Diff-based evolution (3 iters, Ollama): **0/3 valid diffs**; incumbent retained; 6411 tokens
- Full-rewrite evolution (3 iters, Ollama): **3/3 candidates generated**; all failed eval (`basinhopping(... bounds)` API misuse); incumbent retained (`combined_score=1.2148`); 5902 tokens

### ShinkaEvolve
- Install: `uv pip install -e .`
- Evaluator-only: `python examples/sine_approx_headless/evaluate.py ...` → metrics `combined_score≈0.1045`, `correct=true`
- Parent sampling tests: `pytest tests/test_parent_sampling.py -q` → **13 passed**
- Full LLM evolution with Shinka: **not executed** (Headless/commercial models required by default example; deferred)

### CodeEvolve
- Install: `uv venv --python 3.13 && uv pip install -e ".[dev]"`
- Tests: `pytest tests/test_apply_diff.py tests/test_database.py -q` → **46 passed**
- Full LLM evolution: **not executed** (Phase 0 budget; requires LLM + Python≥3.13.5)

### OpenAlpha_Evolve
- Install: `uv pip install -r requirements.txt`
- Tests: `pytest -q` → **9 passed** (Docker mocked)
- Docker evolution: **not executed** (Docker daemon unavailable)

### AlphaEvolve (DeepMind)
- Dependency install failed on Apple Silicon for pinned `numba==0.57.0` / `llvmlite` path under uv
- Gemini API key: unavailable
- Docker evaluator: unavailable (daemon down)
- Source inspected; runtime demo **not executed**

### LEAR / EvoControl / ReEvo
- Source inspected; NetLogo (LEAR) and API-key-dependent evolution demos **not executed** in Phase 0

## Amendment 2026-12-04 — OpenSpiel + multiagent learning paper

### OpenSpiel
- Clone: `google-deepmind/open_spiel` @ `4956843d7375e29a4c986425c66f897d7ac15340`
- Install: `uv pip install open-spiel==2.0.2` on Python 3.12 / Apple Silicon — **success**
- Smoke: Kuhn poker CFR+ 50 iters exploitability ≈ 0.00280; DCFR ≈ 0.00320 — **pass**
- Commands:
  ```
  python3.12 -m venv /tmp/openspiel_venv && source /tmp/openspiel_venv/bin/activate
  uv pip install open-spiel
  python -c '...'  # see openspiel_smoke.txt
  ```

### Paper companion code
- Cloned `ItsyaBoiJR/discovering-multiagent-learning-algorithms-with-large-language-models`
- Assessment: **Not a verified official DeepMind release.** README claims official status but content is a thin ~78-line PyTorch/numpy stub (`WOPCFR`, `PMPSRO`) unrelated to OpenSpiel extensive-form solvers; installation instructions reference nonexistent `requirements.txt` / `test_installation.py`.
- Paper algorithm listings (appendices) ≠ executable OpenSpiel-integrated packages in this clone.
- No VAD-CFR / WOP-CFR / SHOR-PSRO / PM-PSRO found inside OpenSpiel upstream.
