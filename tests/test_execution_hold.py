"""Harmless denial tests for the review-stage generated-code execution hold."""
from __future__ import annotations

import subprocess
import sys
import tempfile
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
        self.assertIn("disabled", str(ctx.exception).lower())

    def test_evaluate_candidate_refuses_under_hold(self):
        sys.path.insert(0, str(ROOT / "src"))
        from evostrategy.evaluation.trusted_mpe2 import evaluate_candidate_file
        from evostrategy.security.isolation import IsolationUnavailableError

        with tempfile.TemporaryDirectory() as tmp:
            cand = Path(tmp) / "c.py"
            cand.write_text(
                "def select_action(observation, memory, available_actions, rng):\n"
                "    return int(available_actions[0]), dict(memory or {})\n",
                encoding="utf-8",
            )
            with self.assertRaises(IsolationUnavailableError):
                evaluate_candidate_file(cand, seeds=[0], max_steps=1)
