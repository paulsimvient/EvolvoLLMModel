"""Untrusted-side action worker (runs ONLY inside hardened Docker).

Contract: load candidate select_action; answer JSON-line act requests on stdin.
Never imports the environment, never computes rewards, never writes evidence.
Trusted evaluation must run in a separate process that does not exec candidate code.
"""

from __future__ import annotations

import json
import sys
import traceback
from pathlib import Path

import numpy as np


def _load_candidate(path: Path):
    ns: dict = {}
    code = path.read_text(encoding="utf-8")
    exec(compile(code, str(path), "exec"), ns, ns)
    if "select_action" not in ns:
        raise RuntimeError("candidate missing select_action")
    return ns["select_action"]


def main() -> int:
    candidate = Path("/work/candidate.py")
    try:
        select_action = _load_candidate(candidate)
    except Exception as e:
        print(json.dumps({"ok": False, "error": f"load_failed: {e}"}), flush=True)
        return 1

    print(json.dumps({"ok": True, "ready": True}), flush=True)

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
            if req.get("cmd") == "ping":
                print(json.dumps({"ok": True, "pong": True}), flush=True)
                continue
            if req.get("cmd") == "shutdown":
                print(json.dumps({"ok": True, "bye": True}), flush=True)
                return 0
            if req.get("cmd") != "act":
                raise RuntimeError(f"unknown cmd: {req.get('cmd')}")

            obs = np.asarray(req["observation"], dtype=np.float64)
            memory = dict(req.get("memory") or {})
            avail = [int(a) for a in req["available_actions"]]
            rng = np.random.default_rng(int(req.get("rng_seed", 0)))
            action, new_memory = select_action(obs, memory, avail, rng)
            action = int(action)
            if action not in avail:
                action = avail[0] if avail else 0
            if not isinstance(new_memory, dict):
                new_memory = memory
            # JSON-safe memory
            safe_mem = json.loads(json.dumps(new_memory, default=str))
            print(
                json.dumps({"ok": True, "action": action, "memory": safe_mem}),
                flush=True,
            )
        except Exception as e:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "error": str(e),
                        "traceback": traceback.format_exc()[-2000:],
                    }
                ),
                flush=True,
            )
    return 0


if __name__ == "__main__":
    sys.exit(main())
