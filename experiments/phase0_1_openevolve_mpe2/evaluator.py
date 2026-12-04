"""OpenEvolve evaluator: untrusted candidates run only inside hardened Docker.

Fail-closed: if Docker/isolation is unavailable, evaluation raises and does not
fall back to host subprocess execution of generated code.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

# Allow importing evostrategy from the repo when OpenEvolve workers load this file.
_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC = _REPO_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

from evostrategy.security.isolation import (  # noqa: E402
    IsolationUnavailableError,
    run_untrusted_policy_file_in_docker,
)

# Untrusted action-worker image (no MPE2). Trusted scoring runs on host.
IMAGE = "evostrategy-phase01-untrusted:latest"
SEEDS = "0,1,2"
MAX_STEPS = 25


def _syntax_ok(program_path: str) -> tuple[bool, str]:
    try:
        src = Path(program_path).read_text(encoding="utf-8")
        ast.parse(src)
    except SyntaxError as e:
        return False, f"syntax_error: {e}"
    if "select_action" not in src:
        return False, "missing select_action"
    return True, "ok"


def evaluate(program_path: str) -> dict:
    """Return OpenEvolve metrics. combined_score is mean episode sum_reward."""
    ok_syn, syn_msg = _syntax_ok(program_path)
    if not ok_syn:
        return {
            "runs_successfully": 0.0,
            "combined_score": -1e9,
            "error": syn_msg,
            "isolation": "precheck",
        }

    try:
        data = run_untrusted_policy_file_in_docker(
            candidate_path=program_path,
            image=IMAGE,
            seeds=SEEDS,
            max_steps=MAX_STEPS,
            timeout_s=90,
        )
    except IsolationUnavailableError as e:
        return {
            "runs_successfully": 0.0,
            "combined_score": -1e9,
            "error": f"isolation_unavailable: {e}",
            "isolation": "unavailable",
        }

    if not data.get("ok"):
        return {
            "runs_successfully": 0.0,
            "combined_score": -1e9,
            "error": data.get("error", "eval_failed"),
            "isolation": data.get("isolation", "docker"),
        }

    metrics = data.get("metrics") or {}
    score = float(metrics.get("combined_score", data.get("mean_sum_reward", -1e9)))
    return {
        "runs_successfully": 1.0,
        "combined_score": score,
        "mean_sum_reward": float(data.get("mean_sum_reward", score)),
        "n_episodes": float(metrics.get("n_episodes", 3)),
        "isolation": data.get("isolation", "docker"),
    }
