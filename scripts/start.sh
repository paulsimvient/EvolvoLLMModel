#!/usr/bin/env bash
# Single supported startup path for EvoStrategy Studio 0.6.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -d .venv ]]; then
  echo "Creating Python 3.12 venv…"
  uv venv .venv --python 3.12
fi
if [[ ! -x .venv/bin/uvicorn ]]; then
  echo "Installing studio extras…"
  uv pip install -e ".[studio,dev]" --python .venv/bin/python
fi

if [[ ! -f frontend/dist/index.html ]]; then
  if command -v npm >/dev/null 2>&1; then
    echo "Building frontend…"
    (cd frontend && npm install && npm run build)
  else
    echo "frontend/dist missing and npm not found" >&2
    exit 1
  fi
fi

# Stop any prior instance on the port
if command -v lsof >/dev/null 2>&1; then
  PIDS="$(lsof -tiTCP:8765 -sTCP:LISTEN 2>/dev/null || true)"
  if [[ -n "${PIDS}" ]]; then
    echo "Stopping prior process on :8765 (${PIDS})"
    kill ${PIDS} 2>/dev/null || true
    sleep 1
  fi
fi

HOST="${STUDIO_HOST:-127.0.0.1}"
PORT="${STUDIO_PORT:-8765}"
echo "EvoStrategy Studio 0.6 → http://${HOST}:${PORT}/"
echo "HOLD: generated-code MPE2 evaluation remains closed."
exec .venv/bin/uvicorn evostrategy.studio.app:app --host "$HOST" --port "$PORT" --app-dir src
