#!/usr/bin/env bash
# Install LaunchAgent so EvoStrategy Studio stays running (KeepAlive).
# Continuous trusted sim runs inside Studio's process lifespan.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LAUNCH="$HOME/Library/LaunchAgents"
LOGDIR="$HOME/Library/Logs/EvoStrategy"
UID_NUM="$(id -u)"
LABEL=com.evostrategy.studio
SRC="$ROOT/scripts/studio_launchd/${LABEL}.plist"
DST="$LAUNCH/${LABEL}.plist"

mkdir -p "$LAUNCH" "$LOGDIR"

# Stop ad-hoc Studio processes so LaunchAgent owns the port.
pkill -f 'uvicorn evostrategy.studio.app' 2>/dev/null || true
sleep 1

launchctl bootout "gui/${UID_NUM}/${LABEL}" 2>/dev/null || true
cp "$SRC" "$DST"
launchctl bootstrap "gui/${UID_NUM}" "$DST"
launchctl enable "gui/${UID_NUM}/${LABEL}" 2>/dev/null || true
launchctl kickstart -k "gui/${UID_NUM}/${LABEL}"

sleep 2
if curl -sf "http://127.0.0.1:8765/api/health" >/dev/null; then
  echo "Studio always-on: http://127.0.0.1:8765/"
else
  echo "LaunchAgent loaded; check logs if page not up yet:" >&2
  echo "  $LOGDIR/studio.err.log" >&2
fi
echo "Unload: launchctl bootout gui/${UID_NUM}/${LABEL}"
