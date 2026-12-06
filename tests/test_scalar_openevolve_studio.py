"""Studio wiring for bounded scalar OpenEvolve — no live model calls in CI."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evostrategy.studio import scalar_openevolve  # noqa: E402
from evostrategy.studio.math_discovery import (  # noqa: E402
    MATH_EXECUTION_HOLD,
    MathExecutionHoldError,
    start_job,
)


class ScalarOeStudioTests(unittest.TestCase):
    def test_general_discover_remains_hold(self):
        with self.assertRaises(MathExecutionHoldError):
            start_job(iterations=1)
        self.assertIn("HOLD", MATH_EXECUTION_HOLD)

    def test_inventory_and_summarize_existing_layout(self):
        art = ROOT / "artifacts" / "studio"
        art.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="scalar-oe-", dir=str(art)) as tmp:
            out = Path(tmp)
            best = out / "best"
            best.mkdir()
            (best / "best_program.py").write_text(
                "def predict(x):\n    return x*x\n", encoding="utf-8"
            )
            (best / "best_program_info.json").write_text(
                json.dumps(
                    {
                        "id": "fixture",
                        "iteration": 0,
                        "metrics": {
                            "combined_score": 1.0,
                            "train_rmse": 0.0,
                            "valid_expression": 1.0,
                        },
                    }
                ),
                encoding="utf-8",
            )
            summary = scalar_openevolve.summarize_run(out)
            self.assertEqual(summary["status"], "complete")
            self.assertEqual(summary["metrics"]["train_rmse"], 0.0)
            self.assertIn("return x*x", summary["best_source"] or "")
            self.assertTrue(summary["general_math_discover_hold"])
            self.assertFalse(summary["arbitrary_python_execution"])
            inv = scalar_openevolve.inventory()
            self.assertEqual(inv["authority"], "allowed_bounded_scalar_expression")
            self.assertEqual(inv["general_math_discover"], "HOLD")
            self.assertTrue(any(i["run_id"] == out.name for i in inv["items"]))

    def test_health_policy_distinguishes_bounded_from_general(self):
        from evostrategy.studio.env_status import collect_status

        policy = collect_status()["execution_policy"]
        self.assertEqual(policy["math_discovery_openevolve"], "HOLD")
        self.assertEqual(policy["scalar_expression_openevolve"], "allowed_bounded")

    def test_api_routes_inventory_and_hold_discover(self):
        try:
            from fastapi import HTTPException
            from evostrategy.studio.app import (
                MathStartRequest,
                math_discover,
                scalar_oe_runs,
            )
        except ImportError as exc:
            self.skipTest(f"fastapi unavailable: {exc}")

        inv = scalar_oe_runs()
        self.assertEqual(inv["kind"], "scalar_expression_openevolve_inventory")
        with self.assertRaises(HTTPException) as ctx:
            math_discover(MathStartRequest(iterations=1, model="denied"))
        self.assertEqual(ctx.exception.status_code, 403)


if __name__ == "__main__":
    unittest.main()
