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

need_frontend_build=0
if [[ ! -f frontend/dist/index.html ]]; then
  need_frontend_build=1
elif [[ -d frontend/src ]]; then
  # Rebuild when any frontend source is newer than the compiled index (avoids stale assets).
  if find frontend/src frontend/index.html frontend/package.json frontend/vite.config.ts \
      -type f -newer frontend/dist/index.html 2>/dev/null | grep -q .; then
    echo "Frontend sources newer than dist — rebuilding…"
    need_frontend_build=1
  fi
fi
if [[ "${need_frontend_build}" -eq 1 ]]; then
  if command -v npm >/dev/null 2>&1; then
    echo "Building frontend…"
    (cd frontend && npm install && npm run build)
  else
    echo "frontend/dist missing or stale and npm not found" >&2
    exit 1
  fi
fi

# Stop only a prior EvoStrategy Studio listener on the port (never unrelated PIDs).
HOST="${STUDIO_HOST:-127.0.0.1}"
PORT="${STUDIO_PORT:-8765}"

is_studio_cmd() {
  local cmd="$1"
  [[ "${cmd}" == *"evostrategy.studio.app"* ]] || [[ "${cmd}" == *"uvicorn"* && "${cmd}" == *"--port ${PORT}"* ]]
}

free_studio_port() {
  command -v lsof >/dev/null 2>&1 || return 0
  local pid cmd
  while read -r pid; do
    [[ -z "${pid}" ]] && continue
    cmd="$(ps -p "${pid}" -o args= 2>/dev/null || true)"
    if is_studio_cmd "${cmd}"; then
      echo "Stopping prior EvoStrategy Studio on :${PORT} (pid ${pid})"
      kill "${pid}" 2>/dev/null || true
    else
      echo "Port :${PORT} held by non-Studio process pid ${pid}; not killing: ${cmd}" >&2
      echo "Free the port or set STUDIO_PORT to another value." >&2
      exit 3
    fi
  done < <(lsof -tiTCP:"${PORT}" -sTCP:LISTEN 2>/dev/null || true)

  # Wait for the listen socket to release (kill returns before the OS frees the port).
  local _i leftover
  for _i in $(seq 1 40); do
    if ! lsof -tiTCP:"${PORT}" -sTCP:LISTEN >/dev/null 2>&1; then
      return 0
    fi
    # Escalate only Studio listeners that ignore SIGTERM.
    if [[ "${_i}" -eq 20 ]]; then
      while read -r pid; do
        [[ -z "${pid}" ]] && continue
        cmd="$(ps -p "${pid}" -o args= 2>/dev/null || true)"
        if is_studio_cmd "${cmd}"; then
          echo "Force-stopping stubborn Studio listener pid ${pid}"
          kill -9 "${pid}" 2>/dev/null || true
        fi
      done < <(lsof -tiTCP:"${PORT}" -sTCP:LISTEN 2>/dev/null || true)
    fi
    sleep 0.25
  done
  leftover="$(lsof -tiTCP:"${PORT}" -sTCP:LISTEN 2>/dev/null | tr '\n' ' ')"
  echo "Port :${PORT} still in use after stopping Studio (pid(s): ${leftover})." >&2
  echo "Retry in a moment, or set STUDIO_PORT to another value." >&2
  exit 3
}

free_studio_port

echo "EvoStrategy Studio 0.6 → http://${HOST}:${PORT}/"
echo "HOLD: generated-code MPE2 evaluation remains closed."
exec .venv/bin/uvicorn evostrategy.studio.app:app --host "$HOST" --port "$PORT" --app-dir src
