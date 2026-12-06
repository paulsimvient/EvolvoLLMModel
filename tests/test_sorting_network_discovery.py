"""Standalone computational fixtures; no model inference or candidate Python execution."""
import importlib.util
import json
import os
import tempfile
import unittest
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
BENCH = ROOT / "experiments" / "openevolve_sorting_network"
spec = importlib.util.spec_from_file_location("sorting_fixture", BENCH / "evaluator.py")
evaluator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(evaluator)

from evostrategy.studio import discovery_evidence, scalar_openevolve


class SortingDiscoveryTests(unittest.TestCase):
    def test_correct_baseline(self):
        source = (BENCH / "initial_program.py").read_text()
        result = evaluator.inspect_source(source, validation=True)
        self.assertEqual(result["metrics"]["comparators"], 28)
        self.assertEqual(result["metrics"]["train_accuracy"], 1.0)
        self.assertEqual(result["validation"]["held_out_passed"], 128)
        self.assertEqual(result["validation"]["exhaustive_binary_passed"], 256)
        self.assertTrue(result["validation"]["zero_one_verified"])
        self.assertEqual(result["validation"]["integer_passed"], 4)
        self.assertNotIn("validation", evaluator.inspect_source(source))

    def test_incorrect_shorter_cannot_beat_correct(self):
        bad = evaluator.inspect_source("def sort_network(): return []", validation=True)
        good = evaluator.inspect_source((BENCH / "initial_program.py").read_text())
        self.assertLess(bad["metrics"]["combined_score"], good["metrics"]["combined_score"])
        self.assertFalse(bad["validation"]["zero_one_verified"])

    def test_no_candidate_execution_and_attempt_ledger(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            candidate = path / "candidate.py"
            ledger = path / "evaluation_attempts.jsonl"
            marker = path / "sentinel"
            with patch.dict(os.environ, {"EVOSTRATEGY_EVAL_LEDGER": str(ledger)}):
                candidate.write_text((BENCH / "initial_program.py").read_text())
                self.assertEqual(evaluator.evaluate(str(candidate))["train_accuracy"], 1.0)
                candidate.write_text("open(" + repr(str(marker)) + ", 'w').write('bad')\ndef sort_network(): return []")
                self.assertEqual(evaluator.evaluate(str(candidate))["combined_score"], 0.0)
                self.assertFalse(marker.exists())
            lines = [json.loads(line) for line in ledger.read_text().splitlines()]
            self.assertEqual(len(lines), 2)
            self.assertIsNotNone(lines[1]["error"])
            self.assertNotIn("held_out_passed", lines[0]["metrics"])

    def test_native_identity_and_manifest_gate(self):
        source = (BENCH / "initial_program.py").read_text()
        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            p = out / "checkpoints" / "checkpoint_1" / "programs"
            p.mkdir(parents=True)
            (p / "p1.json").write_text(json.dumps({"id": "p1", "code": source, "parent_id": "missing",
                "iteration_found": 1, "metrics": {"combined_score": 1.5625}}))
            details = discovery_evidence.detail(out, "sorting", BENCH / "evaluator.py", "complete", {}, None)
            self.assertFalse(details["evaluator_matches_manifest"])
            self.assertNotIn("inspection", details["candidates"][0])
            discovery_evidence.atomic_json(out / "studio_manifest.json", {
                "run_id": out.name, "benchmark_id": "sorting",
                "evaluator_sha256": discovery_evidence.file_sha(BENCH / "evaluator.py")})
            details = discovery_evidence.detail(out, "sorting", BENCH / "evaluator.py", "running", {}, None)
            record = details["candidates"][0]
            self.assertEqual(record["candidate_id"], "native:p1")
            self.assertTrue(record["parent_unavailable"])
            self.assertNotIn("validation", record["inspection"])
            details = discovery_evidence.detail(out, "sorting", BENCH / "evaluator.py", "complete", {}, None)
            self.assertTrue(details["candidates"][0]["inspection"]["validation"]["zero_one_verified"])

    def test_benchmark_allowlist(self):
        with self.assertRaises(ValueError):
            scalar_openevolve.start_run(benchmark="unknown")
        with self.assertRaises(ValueError):
            scalar_openevolve.start_run(benchmark="sorting", iterations=41)
        self.assertIsNone(scalar_openevolve.get_run("../outside"))


if __name__ == "__main__":
    unittest.main()
