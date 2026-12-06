"""Increment 4 — OpenEvolve lineage inventory tests (no source execution)."""
from __future__ import annotations

import unittest

from evostrategy.studio.lineage_inventory import (
    EVAL_FAILED,
    EVAL_SUCCESSFUL,
    classify_evaluation,
    get_program,
    inventory,
    lineage_graph,
    structural_analysis,
)


class LineageInventoryTests(unittest.TestCase):
    def test_unique_and_repeated_checkpoint_membership(self) -> None:
        inv = inventory()
        self.assertGreater(inv["observation_count"], 0)
        self.assertGreater(inv["unique_program_count"], 0)
        self.assertLessEqual(inv["unique_program_count"], inv["observation_count"])
        self.assertGreater(inv["repeated_checkpoint_membership_count"], 0)
        for p in inv["programs"]:
            self.assertFalse(p.get("source_executed"))
            if len(p.get("checkpoint_membership") or []) > 1:
                hashes = {m["artifact_sha256"] for m in p["checkpoint_membership"]}
                self.assertTrue(hashes)

    def test_source_hashes_and_parent_consistency(self) -> None:
        inv = inventory()
        ids = {p["program_id"] for p in inv["programs"]}
        for p in inv["programs"]:
            if p.get("code_sha256"):
                self.assertEqual(len(p["code_sha256"]), 64)
            parent = p.get("parent_id")
            if parent and parent not in ids:
                self.assertTrue(
                    any(m["parent_id"] == parent for m in inv["missing_parents"])
                )

    def test_failed_evaluations_retained(self) -> None:
        inv = inventory()
        failed = [p for p in inv["programs"] if p["evaluation_status"] == EVAL_FAILED]
        self.assertGreater(len(failed), 0)
        for p in failed:
            self.assertTrue(p.get("failed_evaluation"))
            self.assertTrue(p.get("evaluation_history"))

    def test_missing_success_is_not_success(self) -> None:
        self.assertEqual(
            classify_evaluation(None)["evaluation_status"], "not_evaluated"
        )
        self.assertEqual(
            classify_evaluation({})["evaluation_status"], "not_evaluated"
        )
        self.assertEqual(
            classify_evaluation({"combined_score": 1.0})["evaluation_status"],
            "unknown",
        )
        self.assertEqual(
            classify_evaluation({"runs_successfully": 1.0})["evaluation_status"],
            EVAL_SUCCESSFUL,
        )

    def test_structural_analysis_no_execution(self) -> None:
        ok = structural_analysis("def f(x):\n  if x:\n    return x\n  for i in x: pass\n")
        self.assertEqual(ok["parse_status"], "ok")
        self.assertEqual(ok["function_count"], 1)
        self.assertGreaterEqual(ok["branch_count"], 1)
        self.assertGreaterEqual(ok["loop_count"], 1)
        self.assertTrue(ok["not_a_measure_of_intelligence"])
        bad = structural_analysis("def (")
        self.assertEqual(bad["parse_status"], "parse_error")

    def test_get_program_safe_and_graph(self) -> None:
        inv = inventory()
        pid = inv["programs"][0]["program_id"]
        prog = get_program(pid)
        assert prog is not None
        self.assertFalse(prog["source_executed"])
        self.assertIn("structural_analysis", prog)
        self.assertIn("code", prog)
        g = lineage_graph()
        self.assertEqual(len(g["nodes"]), inv["unique_program_count"])
        for e in g["edges"]:
            self.assertIn(e["relationship"], ("recorded", "missing_parent"))

    def test_inventory_does_not_claim_execution(self) -> None:
        inv = inventory()
        self.assertIn("HOLD", inv["source_execution"])
        self.assertTrue(inv["not_numerical_solver_population"])

    def test_inspector_distinguishes_success_from_improvement(self) -> None:
        inv = inventory()
        pid = inv["programs"][0]["program_id"]
        prog = get_program(pid)
        assert prog is not None
        self.assertIn("source_generation", prog)
        self.assertIn("parse_status", prog)
        self.assertIn("recorded_execution_status", prog)
        self.assertFalse(prog["recorded_execution_status"]["source_executed_in_studio"])
        self.assertIn("HOLD", prog["recorded_execution_status"]["hold"])
        self.assertIn("recorded_objective_improvement", prog)
        self.assertIn(
            "does not establish improvement",
            prog["independent_validation_status"]["note"].lower(),
        )
        self.assertEqual(
            prog["benchmark_separation"]["ranking_across_runs"],
            "forbidden — incompatible objectives must not be ranked together",
        )


if __name__ == "__main__":
    unittest.main()
