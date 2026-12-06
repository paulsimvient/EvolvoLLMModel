"""Increment 4 — OpenEvolve lineage inventory tests (no source execution)."""
from __future__ import annotations

import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from evostrategy.studio.structural_diff import compare_source
from evostrategy.studio import lineage_inventory as li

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


class StructuralReviewTests(unittest.TestCase):
    def test_actual_math_archive(self):
        inv=inventory(run_filter="openevolve_full_rewrite_run")
        self.assertEqual(inv["unique_program_count"],4)
        self.assertEqual(inv["observation_count"],9)
        children=[p for p in inv["programs"] if p["parent_id"]]
        self.assertEqual(len(children),3)
        for p in children:
            d=get_program(p["program_id"],run=p["run"])
            self.assertEqual(d["recorded_objective_improvement"]["status"],"not_comparable")
            self.assertEqual(d["structural_comparison"]["classification"],"other_ast_difference")
            self.assertFalse(d["structural_comparison"]["source_executed"])
            self.assertTrue(d["structural_comparison"]["rows"])
        g=lineage_graph(run_filter="openevolve_full_rewrite_run",eval_filter="failed")
        self.assertEqual(sum(e["relationship"]=="parent_filtered" for e in g["edges"]),2)
        self.assertEqual(g["missing_parents"],[])

    def test_static_classification(self):
        self.assertEqual(compare_source("x=1","x = 1 # comment")["classification"],"same_parsed_ast")
        self.assertEqual(compare_source("x=1","x=2")["classification"],"numeric_literal_only_ast_difference")
        self.assertEqual(compare_source("x=1","x=f(1)")["classification"],"other_ast_difference")
        self.assertEqual(compare_source("x=1","def (")["classification"],"parse_unavailable")
        self.assertEqual(compare_source("a\n"*500,"b\n"*500)["rows_truncated"],True)

    def test_run_scoping_and_conflicting_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs=[Path(tmp)/"first",Path(tmp)/"second"]
            def write(run,checkpoint,pid,score,parent=None):
                p=run/"checkpoints"/checkpoint/"programs"/(pid+".json")
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(json.dumps({"id":pid,"parent_id":parent,"code":"x=1","metrics":{"runs_successfully":1,"combined_score":score}}))
            write(runs[0],"checkpoint_1","p",1.)
            write(runs[0],"checkpoint_2","p",2.)
            write(runs[1],"checkpoint_1","p",3.)
            write(runs[1],"checkpoint_1","c",4.,"p")
            with patch.object(li,"RUNS",tuple(runs)):
                self.assertEqual(inventory()["unique_program_count"],3)
                self.assertIsNone(get_program("p"))
                self.assertIn("metrics",get_program("p",run="first")["conflicts"])
                self.assertEqual(get_program("c",run="second")["recorded_objective_improvement"]["status"],"recorded_score_difference_only")
                self.assertEqual(inventory(run_filter="fir")["program_count"],0)


if __name__ == "__main__":
    unittest.main()
