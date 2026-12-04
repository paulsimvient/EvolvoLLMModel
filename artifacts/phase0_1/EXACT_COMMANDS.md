# Phase 0.1 exact reproduction commands

## Supported runtime (Apple Silicon)

**Colima** is the supported local container runtime. Verified: Colima 0.10.3, Docker context `colima`, client 29.10.1, server 29.5.2.

```bash
colima start
docker context use colima
docker info   # availability check only — not isolation proof
```

## Prerequisites

- Colima running (see above)
- `ollama pull qwen2.5-coder:7b`
- OpenEvolve venv at `vendor_eval/openevolve/.venv` with openevolve 0.4.1

## From repository root

```bash
export PATH="/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
./scripts/phase0_1_build_evaluator_image.sh
./scripts/phase0_1_fail_closed_demo.sh artifacts/phase0_1/fail_closed_demo.json
./scripts/phase0_1_run_integration.sh
```

## Configuration

File: `experiments/phase0_1_openevolve_mpe2/config.yaml`

- random_seed: 42
- max_iterations: 3
- primary_model: qwen2.5-coder:7b
- api_base: http://localhost:11434/v1
- temperature: 0.7
- max_tokens: 2048
- diff_based_evolution: false
- evaluator seeds inside Docker: 0,1,2 ; max_steps: 25

## Hardened eval command

See `exact_docker_run_command.txt` (verbatim argv from negative-security capture).
Implemented in `src/evostrategy/security/isolation.py` (`run_untrusted_policy_file_in_docker`).

Note: Colima bind-mounts require workdirs under `$HOME` (implemented via `_colima_visible_tempdir`). Host `/tmp` is not visible inside the Colima VM.
