# Phase 0.1 closure package index

## Runtime (Colima / Docker)
- `runtime_colima.json` — structured Colima + Docker identity
- `colima_docker_runtime.txt` — raw `colima`/`docker` capture
- `colima_default.yaml` — Colima profile snapshot used for verification

## Evaluator image & commands
- `evaluator_image_id.txt` / `evaluator_image_inspect.json` — image digest/layers/hardening defaults
- `exact_docker_run_command.txt` — actual hardened `docker run` argv

## Security
- `fail_closed_demo.json` — fail-closed when isolation unavailable; trusted fixture allowed
- `negative_security_tests.json` — network block, FS jail, fail-closed, positive eval

## Integrated experiment
- `outcome_classification.json` — machine-readable PASS/FAIL semantics (`experiment_pass: true`)
- `integration_run.txt` — OpenEvolve log
- `incumbent_isolated_eval.json` — incumbent under Docker
- `candidates/` — LLM-generated candidate artifacts + metadata
- `openevolve_mpe2_run/` — checkpoints, best program, lineage

## Reproducibility
- `EXACT_COMMANDS.md`
- `requirements-phase0_1-freeze.txt` (+ full venv freezes)
- `environment.txt`
- `EvoStrategy_phase0_1.bundle` / `PHASE0_1_SHA.txt`

## Docs
- `docs/phase0_1_closure.md` (primary)
- `docs/security_model.md` (Colima + fail-closed)
