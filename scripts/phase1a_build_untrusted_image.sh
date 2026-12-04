#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMG="evostrategy-phase01-untrusted:latest"
# Keep worker copy in sync with source
cp "$ROOT/src/evostrategy/security/untrusted_action_worker.py" \
  "$ROOT/experiments/phase1a_trust_boundary/untrusted_action_worker.py"
docker build -f "$ROOT/experiments/phase1a_trust_boundary/Dockerfile.untrusted" \
  -t "$IMG" \
  "$ROOT/experiments/phase1a_trust_boundary"
echo "BUILT $IMG"
docker image inspect "$IMG" --format 'Id={{.Id}}'
