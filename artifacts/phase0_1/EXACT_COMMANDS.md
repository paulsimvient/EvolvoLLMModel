# Phase 0.1 exact reproduction commands

Prerequisites:
- Docker daemon (Colima or Docker Desktop)
- `ollama pull qwen2.5-coder:7b`
- OpenEvolve venv at `vendor_eval/openevolve/.venv` with openevolve 0.4.1

From repository root:

```bash
export PATH="/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
./scripts/phase0_1_build_evaluator_image.sh
./scripts/phase0_1_fail_closed_demo.sh artifacts/phase0_1/fail_closed_demo.json
./scripts/phase0_1_run_integration.sh
```

Configuration file: `experiments/phase0_1_openevolve_mpe2/config.yaml`
- random_seed: 42
- max_iterations: 3
- primary_model: qwen2.5-coder:7b
- api_base: http://localhost:11434/v1
- temperature: 0.7
- max_tokens: 2048
- diff_based_evolution: false
- evaluator seeds inside Docker: 0,1,2 ; max_steps: 25

Note: Colima bind-mounts require workdirs under `$HOME` (implemented in isolation.py).
