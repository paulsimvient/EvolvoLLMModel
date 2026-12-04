#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
IMG="evostrategy-phase01-evaluator:latest"
docker build -f "$ROOT/experiments/phase0_1_openevolve_mpe2/Dockerfile.evaluator" \
  -t "$IMG" \
  "$ROOT/experiments/phase0_1_openevolve_mpe2"
echo "BUILT $IMG"
docker image inspect "$IMG" --format 'Id={{.Id}} Size={{.Size}}'
