#!/usr/bin/env bash
# Automatic trusted multi-agent simulation (MPE2 simple_tag).
# Does not run untrusted/generated candidates.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="${EVOSTRATEGY_PYTHON:-}"
if [[ -z "$PY" ]]; then
  if [[ -x /tmp/swarm_env_eval/bin/python3 ]]; then
    PY=/tmp/swarm_env_eval/bin/python3
  else
    PY=python3
  fi
fi
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
exec "$PY" "$ROOT/scripts/run_sim.py" "$@"
