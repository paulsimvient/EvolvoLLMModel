"""Harmless denial tests for the review-stage generated-code execution hold.

Administrative CI installs no scientific packages. Hold enforcement is verified
via launchers, the isolation gate, and source inspection of the evaluator entry.
"""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ExecutionHoldTests(unittest.TestCase):
    def test_launchers_print_hold_and_exit_78(self):
        for name in ("phase0_1_run_integration.sh", "phase1a_vertical_slice.sh"):
            script = ROOT / "scripts" / name
            proc = subprocess.run(
                ["bash", str(script)],
                capture_output=True,
                text=True,
                cwd=str(ROOT),
                check=False,
            )
            self.assertEqual(proc.returncode, 78, name)
            self.assertIn("HOLD", proc.stderr)

    def test_require_isolation_denies_before_docker(self):
        sys.path.insert(0, str(ROOT / "src"))
        from evostrategy.security.isolation import (
            IsolationUnavailableError,
            require_isolation_for_untrusted,
        )

        with self.assertRaises(IsolationUnavailableError) as ctx:
            require_isolation_for_untrusted(trusted_fixture=False)
        msg = str(ctx.exception).lower()
        self.assertIn("disabled", msg)
        # Must not require Docker probing to deny.
        self.assertIn("runtime-integrity", msg)

    def test_trusted_evaluator_entry_requires_hold_gate(self):
        """SOURCE_INSPECTED: evaluator calls the hold before env/worker work."""
        src = (ROOT / "src" / "evostrategy" / "evaluation" / "trusted_mpe2.py").read_text(
            encoding="utf-8"
        )
        self.assertIn("require_isolation_for_untrusted", src)
        # Gate must appear before episode execution helper usage in evaluate_candidate_file.
        eval_fn = src.split("def evaluate_candidate_file", 1)[1]
        gate_at = eval_fn.find("require_isolation_for_untrusted")
        episode_at = eval_fn.find("run_trusted_episode")
        self.assertGreaterEqual(gate_at, 0)
        self.assertGreaterEqual(episode_at, 0)
        self.assertLess(gate_at, episode_at)

    def test_studio_math_discover_entry_denied(self):
        """R15: unreviewed OpenEvolve Studio launch remains denied."""
        sys.path.insert(0, str(ROOT / "src"))
        from evostrategy.studio.math_discovery import (
            MATH_EXECUTION_HOLD,
            MathExecutionHoldError,
            start_job,
        )

        with self.assertRaises(MathExecutionHoldError) as ctx:
            start_job(iterations=1, model="denied")
        self.assertIn("HOLD", str(ctx.exception))
        self.assertIn("HOLD", MATH_EXECUTION_HOLD)

    def test_env_status_source_reports_openevolve_hold(self):
        """DRIFT-14: health metadata source must not claim OE launch is allowed."""
        src = (ROOT / "src" / "evostrategy" / "studio" / "env_status.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('"math_discovery_openevolve": "HOLD"', src)
        self.assertNotIn('"math_discovery_openevolve": "allowed_independent"', src)

    def test_health_execution_policy_reports_openevolve_hold(self):
        """Health execution_policy reflects authority, not package install status."""
        sys.path.insert(0, str(ROOT / "src"))
        try:
            from evostrategy.studio.env_status import collect_status
        except ImportError as exc:  # pragma: no cover — admin CI without httpx
            self.skipTest(f"studio health deps unavailable: {exc}")

        status = collect_status()
        policy = status["execution_policy"]
        self.assertEqual(policy["math_discovery_openevolve"], "HOLD")
        self.assertEqual(policy["generated_mpe2_eval"], "HOLD")
        self.assertEqual(policy["scalar_expression_openevolve"], "allowed_bounded")
        self.assertNotEqual(policy["math_discovery_openevolve"], "allowed_independent")
        # Installed OpenEvolve (if present) must not imply general discovery permission.
        oe_pkg = status.get("packages", {}).get("openevolve") or {}
        if oe_pkg.get("ok"):
            self.assertEqual(policy["math_discovery_openevolve"], "HOLD")

    def test_math_discover_http_endpoint_returns_403_hold(self):
        """Studio /api/math/discover continues to deny under HOLD."""
        sys.path.insert(0, str(ROOT / "src"))
        try:
            from fastapi import HTTPException
            from evostrategy.studio.app import MathStartRequest, math_discover
        except ImportError as exc:  # pragma: no cover — admin CI without fastapi
            self.skipTest(f"studio API deps unavailable: {exc}")

        with self.assertRaises(HTTPException) as ctx:
            math_discover(MathStartRequest(iterations=1, model="denied"))
        self.assertEqual(ctx.exception.status_code, 403)
        detail = ctx.exception.detail
        self.assertIsInstance(detail, dict)
        self.assertTrue(detail.get("hold"))
        self.assertEqual(detail.get("status"), "denied")
        self.assertIn("HOLD", str(detail.get("message", "")))
