#!/usr/bin/env bash
# Demonstrate fail-closed: untrusted code must not run via ordinary subprocess
# when isolation is unavailable. Trusted fixtures remain explicitly allowed.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/artifacts/phase0_1/fail_closed_demo.json}"
mkdir -p "$(dirname "$OUT")"
export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
python3 - "$OUT" <<'PY'
import json, sys
from pathlib import Path

out = Path(sys.argv[1])
from evostrategy.security.isolation import (
    IsolationUnavailableError,
    IsolationStatus,
    docker_available,
    require_isolation_for_untrusted,
)
import evostrategy.security.isolation as iso

status = docker_available()
results = {"docker_status": status.__dict__, "cases": []}

# Case A: untrusted path when Docker is up should succeed the gate
try:
    require_isolation_for_untrusted(trusted_fixture=False)
    results["cases"].append({
        "name": "untrusted_requires_isolation_when_docker_up",
        "raised": False,
        "ok": bool(status.available),
        "note": "Gate passes only because Docker is available",
    })
except IsolationUnavailableError as e:
    results["cases"].append({
        "name": "untrusted_requires_isolation_when_docker_up",
        "raised": True,
        "ok": not status.available,
        "error": str(e),
    })

# Case B: simulate unavailable isolation — must raise (fail closed)
orig = iso.docker_available
iso.docker_available = lambda: IsolationStatus(False, "none", "simulated unavailable")
try:
    require_isolation_for_untrusted(trusted_fixture=False)
    results["cases"].append({
        "name": "simulated_unavailable_untrusted",
        "raised": False,
        "ok": False,
        "error": "expected IsolationUnavailableError",
    })
except IsolationUnavailableError as e:
    results["cases"].append({
        "name": "simulated_unavailable_untrusted",
        "raised": True,
        "ok": True,
        "error": str(e),
        "note": "Fail-closed: ordinary subprocess fallback is forbidden",
    })
finally:
    iso.docker_available = orig

# Case C: trusted fixture may proceed without Docker
try:
    st = require_isolation_for_untrusted(trusted_fixture=True)
    results["cases"].append({
        "name": "trusted_fixture_allowed",
        "raised": False,
        "ok": True,
        "mechanism": st.mechanism,
        "detail": st.detail,
    })
except Exception as e:
    results["cases"].append({
        "name": "trusted_fixture_allowed",
        "raised": True,
        "ok": False,
        "error": str(e),
    })

results["pass"] = all(c.get("ok") for c in results["cases"])
out.write_text(json.dumps(results, indent=2))
print(json.dumps(results, indent=2))
print("FAIL_CLOSED_DEMO", "PASS" if results["pass"] else "FAIL")
sys.exit(0 if results["pass"] else 1)
PY
