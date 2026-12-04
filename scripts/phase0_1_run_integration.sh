#!/usr/bin/env bash
# Bounded OpenEvolve ↔ MPE2 simple_tag integration with Docker-isolated eval.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ART="$ROOT/artifacts/phase0_1"
EXP="$ROOT/experiments/phase0_1_openevolve_mpe2"
OE_ROOT="$ROOT/vendor_eval/openevolve"
PY="${OE_VENV:-$OE_ROOT/.venv/bin/python}"
OUT_DIR="${ART}/openevolve_mpe2_run"
LOG="$ART/integration_run.txt"
mkdir -p "$ART" "$OUT_DIR"

if [[ ! -x "$PY" ]]; then
  echo "OpenEvolve venv python not found at $PY" >&2
  exit 1
fi

export PATH="/opt/homebrew/bin:/Applications/Docker.app/Contents/Resources/bin:$PATH"
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
export OPENAI_API_KEY="${OPENAI_API_KEY:-ollama}"

echo "==== PHASE0.1 INTEGRATION $(date) ====" | tee "$LOG"
docker info >/dev/null
"$ROOT/scripts/phase0_1_build_evaluator_image.sh" | tee -a "$LOG"

# Smoke: evaluate incumbent inside Docker before evolution
echo "---- incumbent isolated eval ----" | tee -a "$LOG"
"$PY" - <<PY | tee "$ART/incumbent_isolated_eval.json" | tee -a "$LOG"
import json, sys
sys.path.insert(0, "$ROOT/src")
from evostrategy.security.isolation import run_untrusted_policy_file_in_docker
r = run_untrusted_policy_file_in_docker(
    candidate_path="$EXP/initial_program.py",
    image="evostrategy-phase01-evaluator:latest",
    seeds="0,1,2",
    max_steps=25,
)
print(json.dumps(r, indent=2))
assert r.get("ok"), r
PY

echo "---- openevolve run ----" | tee -a "$LOG"
cd "$OE_ROOT"
"$PY" -m openevolve.cli \
  "$EXP/initial_program.py" \
  "$EXP/evaluator.py" \
  --config "$EXP/config.yaml" \
  --output "$OUT_DIR" \
  --iterations 3 \
  2>&1 | tee -a "$LOG"

echo "DONE integration run" | tee -a "$LOG"
