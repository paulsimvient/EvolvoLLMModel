# Native OpenEvolve: bounded scalar representation

This experiment restores actual OpenEvolve candidate proposal and evaluation for the already-existing y=x² scalar positive control, without opening the old Studio arbitrary-Python execution path. It is independent of agent runtime, simulators, policy registry, and archived programs. It is not a general-purpose sandbox or a multi-agent policy learner.

## Run locally

Use the project Python 3.12 environment with pinned OpenEvolve 0.4.1 (the existing evolve extra), local Ollama running, and qwen2.5-coder:7b installed. Run from the repository root. Choose a fresh output directory; never overwrite historical evidence.

```bash
git switch feature/studio-v06-geospatial
git pull --ff-only
out="$(mktemp -d "$PWD/artifacts/studio/scalar-oe-XXXXXX")"
.venv/bin/openevolve-run \
  experiments/openevolve_scalar_representation/initial_program.py \
  experiments/openevolve_scalar_representation/evaluator.py \
  --config experiments/openevolve_scalar_representation/config.yaml \
  --output "$out" --iterations 5
printf 'Run directory: %s\n' "$out"
```

The trusted evaluator accepts only one predict(x) definition containing one arithmetic return expression. It parses the source as bounded syntax and computes the result with trusted arithmetic; arbitrary Python is never imported or executed. No calls, attributes, loops, imports, dynamic evaluation, or other program statements. This is a restricted symbolic-expression experiment, not unrestricted Python execution.

The native OpenEvolve engine proposes source and records its own evaluation results. Training RMSE defines the score 1/(1+RMSE); invalid expressions score zero. The original constant predictor is the fixed baseline. The known human-written quadratic is a unit-test oracle, not an evolved result. To independently inspect the best recorded source on the existing fixed held-out grid after a run:

```bash
.venv/bin/python experiments/openevolve_scalar_representation/evaluator.py "$out/best/best_program.py"
```

The held-out grid is not used for ranking, but it is public and the task is deliberately simple; this is a functional positive control, not evidence of broad discovery or unseen-task generalization. A successful run requires actual generated candidate records and measured scores, not just an initial program or a zero exit status. The external model can fail to produce a valid or improved expression.

Studio integration (bounded only): `POST /api/representation/openevolve/run`, `GET /api/representation/openevolve/runs`, and the Representation → Engineering → Native OpenEvolve panel. This launches only this fixed restricted expression grammar. The old `/api/math/discover` and general generated Python/policy execution HOLD remain unchanged. No agent, policy, geographic, or drone integration. CI runs deterministic handwritten fixtures only; live Ollama runs are local.
