# Phase 0.1 — OpenEvolve ↔ MPE2 isolated integration

Bounded feasibility experiment. Not a performance claim.

## Prerequisites

- **Colima** (supported local container runtime on Apple Silicon) with Docker context `colima`
- Ollama with `qwen2.5-coder:7b`
- Python env with OpenEvolve 0.4.1 (see `vendor_eval/openevolve/.venv`)

Container availability (`docker info`) is not the same as verified execution isolation — see `docs/phase0_1_closure.md`.

## Commands

```bash
# From repo root
./scripts/phase0_1_build_evaluator_image.sh
./scripts/phase0_1_fail_closed_demo.sh
./scripts/phase0_1_run_integration.sh
```

Artifacts land in `artifacts/phase0_1/`.
