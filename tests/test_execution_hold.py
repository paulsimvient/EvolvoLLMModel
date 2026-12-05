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
