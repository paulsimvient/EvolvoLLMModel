#!/usr/bin/env bash
# Launch EvoStrategy Studio (FastAPI) on Python 3.12 project venv.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ ! -x .venv/bin/uvicorn ]]; then
  echo "Missing .venv — create with: uv venv .venv --python 3.12 && uv pip install -e '.[evolve,verify,dev]' fastapi 'uvicorn[standard]' scipy httpx pyyaml --python .venv/bin/python" >&2
  exit 1
fi

HOST="${STUDIO_HOST:-127.0.0.1}"
PORT="${STUDIO_PORT:-8765}"
echo "EvoStrategy Studio → http://${HOST}:${PORT}/"
exec .venv/bin/uvicorn evostrategy.studio.app:app --host "$HOST" --port "$PORT" --app-dir src
