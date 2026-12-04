# Phase 0.1 independent review package — final acceptance archive

## Gate
Architecture frozen (v1.2). Phase 1A starts only after acceptance of this archive.

## Primary documents
- `docs/phase0_1_closure.md` — corrective closure (isolation + integrated eval)
- `docs/phase0_closure.md` — original Phase 0 closure
- `docs/design_intent_phase1.md` — gated Phase 1 design intent (not implementation)
- `docs/security_model.md` — fail-closed + Colima
- `docs/architecture_decisions.md` / amendments v1.1–v1.2

## Runtime evidence (Colima / Docker)
- `artifacts/phase0_1/runtime_colima.json`
- `artifacts/phase0_1/colima_docker_runtime.txt`
- `artifacts/phase0_1/colima_default.yaml`

## Isolation & security
- `artifacts/phase0_1/evaluator_image_inspect.json`
- `artifacts/phase0_1/exact_docker_run_command.txt`
- `artifacts/phase0_1/negative_security_tests.json`
- `artifacts/phase0_1/fail_closed_demo.json`
- `src/evostrategy/security/isolation.py`

## Integrated OpenEvolve ↔ MPE2 experiment
- `artifacts/phase0_1/outcome_classification.json` (`experiment_pass: true`)
- `artifacts/phase0_1/integration_run.txt`
- `artifacts/phase0_1/incumbent_isolated_eval.json`
- `artifacts/phase0_1/candidates/`
- `artifacts/phase0_1/openevolve_mpe2_run/`
- `experiments/phase0_1_openevolve_mpe2/`

## Reproducibility
- `artifacts/phase0_1/EXACT_COMMANDS.md`
- `artifacts/phase0_1/requirements-*-freeze.txt`
- `artifacts/phase0_1/EvoStrategy_phase0_1.bundle`
- `artifacts/phase0_1/PHASE0_1_SHA.txt`
- `scripts/phase0_1_*.sh`

## Prior Phase 0 artifacts
- `artifacts/phase0/` (component smokes, earlier OpenEvolve runs, schemas)
