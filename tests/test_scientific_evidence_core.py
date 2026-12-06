import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evostrategy.studio import lineage_inventory as li
from evostrategy.studio.historical_math_evidence import scalar_check, strict_json
from evostrategy.studio.historical_attempts import historical_attempts, _metric_issues


class ScientificEvidenceCoreTests(unittest.TestCase):
    def test_baselines_and_failed_descendants(self):
        for run in ("openevolve_full_rewrite_run","openevolve_diff_run"):
            inv=li.inventory(run_filter=run)
            graph=li.graph_from_inventory(inv)
            self.assertEqual(inv["snapshot_id"],graph["snapshot_id"])
            for p in inv["programs"]:
                d=li.get_program(p["program_id"],run=run,snapshot_id=inv["snapshot_id"],snapshot_scope=run)
                self.assertEqual(d["snapshot_id"],inv["snapshot_id"])
                self.assertFalse(d["source_executed"])
                s=d["scalar_verification"]
                self.assertFalse(s["combined_score_reproduced"])
                if p["parent_id"] is None:
                    self.assertEqual(s["status"],"consistent_with_reported_rounding")
                    self.assertAlmostEqual(s["independent_objective"],-1.4571648974235427)
                    self.assertEqual(d["evaluator_provenance"]["recorded_model"],"qwen2.5-coder:7b")
                    self.assertIsNone(d["evaluator_provenance"]["executed_evaluator_sha256"])
                else:
                    self.assertEqual(s["status"],"unavailable_no_successful_recorded_point")
            self.assertEqual(historical_attempts(run)["snapshot_id"],inv["snapshot_id"])

    def test_changed_scope_and_missing_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            run=Path(tmp)/"sample"
            def write(checkpoint, data):
                p=run/"checkpoints"/checkpoint/"programs"/"p.json"
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(json.dumps(data))
            data={"id":"p","parent_id":None,"code":"x=1","metrics":{"runs_successfully":1,"combined_score":1}}
            write("checkpoint_1",data)
            with patch.object(li,"RUNS",(run,)):
                inv=li.inventory(run_filter="sample")
                self.assertEqual(inv["snapshot_id"],li.inventory(run_filter="sample",eval_filter="failed")["snapshot_id"])
                write("checkpoint_2",{**data,"parent_id":"missing"})
                with self.assertRaises(li.SnapshotChanged):
                    li.get_program("p",run="sample",snapshot_id=inv["snapshot_id"],snapshot_scope="sample")
                self.assertIn("parent_id",li.inventory()["programs"][0]["conflicts"])

    def test_metric_and_scalar_negative_cases(self):
        self.assertFalse(_metric_issues("runs_successfully=1.0000, combined_score=1.2148",{"runs_successfully":1,"combined_score":1.2147685971}))
        self.assertTrue(_metric_issues("runs_successfully=1.0000, combined_score=1.0000",{"runs_successfully":1,"combined_score":1.2147685971}))
        self.assertTrue(_metric_issues("runs_successfully=1.0000",{"runs_successfully":1,"combined_score":1}))
        for payload in ('{"x":1,"x":2}','{"x":NaN}','{"x":1e999}'):
            with self.assertRaises(ValueError):
                strict_json(payload)
        raw={"metrics":{"runs_successfully":1},"artifacts_json":json.dumps({"stage1_result":"Found solution at x=-2.0245, y=0.6502 with value=0.0000"})}
        self.assertEqual(scalar_check(raw,"openevolve_full_rewrite_run")["status"],"inconsistent_with_reported_rounding")
        self.assertEqual(scalar_check(raw,"openevolve_full_rewrite_run",conflicting=True)["status"],"withheld_conflicting_observations")
        self.assertEqual(scalar_check(raw,"unknown")["status"],"outside_standalone_mathematical_scope")
