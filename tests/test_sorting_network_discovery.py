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
ispec = importlib.util.spec_from_file_location("sorting_independent", BENCH / "independent_verify.py")
independent = importlib.util.module_from_spec(ispec)
ispec.loader.exec_module(independent)

from evostrategy.studio import discovery_evidence, scalar_openevolve


class SortingDiscoveryTests(unittest.TestCase):
    def test_correct_baseline(self):
        source = (BENCH / "initial_program.py").read_text()
        result = evaluator.inspect_source(source, validation=True)
        self.assertEqual(result["metrics"]["comparators"], 28)
        self.assertEqual(result["metrics"]["train_accuracy"], 1.0)
        self.assertEqual(result["metrics"]["exhaustive_binary_passed"], 256)
        self.assertEqual(result["metrics"]["exhaustive_correct"], 1.0)
        self.assertAlmostEqual(result["metrics"]["combined_score"], 1.0 + (64 - 28) / 64)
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

    def test_exhaustive_correctness_dominates_compactness(self):
        """P0.1: partial correctness never receives compactness bonus."""
        # Valid syntax, far from exhaustive correctness.
        partial = "def sort_network():\n    return [(0, 1), (2, 3)]\n"
        metrics = evaluator.inspect_source(partial)["metrics"]
        self.assertLess(metrics["exhaustive_binary_passed"], 256)
        self.assertEqual(metrics["exhaustive_correct"], 0.0)
        self.assertLessEqual(metrics["combined_score"], 1.0)
        self.assertEqual(metrics["combined_score"], metrics["exhaustive_binary_passed"] / 256)
        correct = evaluator.inspect_source((BENCH / "initial_program.py").read_text())["metrics"]
        self.assertGreater(correct["combined_score"], 1.0)
        self.assertGreater(correct["combined_score"], metrics["combined_score"])

    def test_independent_verifier_agrees_on_baseline(self):
        """P0.2: independently implemented check matches exhaustive counts."""
        source = (BENCH / "initial_program.py").read_text()
        fitness = evaluator.inspect_source(source, validation=True)
        indep = independent.verify_source(source)
        self.assertEqual(indep["implementation"], "independent_verify_v1")
        self.assertTrue(indep["zero_one_verified"])
        self.assertEqual(
            indep["exhaustive_binary_passed"],
            fitness["validation"]["exhaustive_binary_passed"],
        )
        self.assertEqual(indep["comparators"], fitness["metrics"]["comparators"])
        self.assertEqual(indep["integer_passed"], 4)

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
            self.assertIn("exhaustive_binary_passed", lines[0]["metrics"])

    def test_native_identity_and_manifest_gate(self):
        source = (BENCH / "initial_program.py").read_text()
        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            p = out / "checkpoints" / "checkpoint_1" / "programs"
            p.mkdir(parents=True)
            (p / "p1.json").write_text(json.dumps({"id": "p1", "code": source, "parent_id": "missing",
                "iteration_found": 1, "metrics": {"combined_score": 1.5625, "exhaustive_binary_passed": 256}}))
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
            details = discovery_evidence.detail(out, "sorting", BENCH / "evaluator.py", "complete",
                                               {"program_id": "p1", "exhaustive_binary_passed": 256}, source)
            self.assertTrue(details["candidates"][0]["inspection"]["validation"]["zero_one_verified"])
            disp = details["dispositions"]
            self.assertEqual(disp["execution_status"], "complete")
            self.assertIn(disp["evidence_verification_status"], ("verified", "verified_incorrect"))
            self.assertEqual(disp["scientific_acceptance"], "not_accepted")

    def test_seal_and_disposition_separation(self):
        """P0.3–P0.4: completion ≠ verification ≠ scientific acceptance; sealed record."""
        source = (BENCH / "initial_program.py").read_text()
        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            (out / "best").mkdir()
            (out / "best" / "best_program.py").write_text(source)
            ledger = out / "evaluation_attempts.jsonl"
            ledger.write_text(json.dumps({
                "source": source,
                "source_sha256": discovery_evidence.sha(source),
                "metrics": {"combined_score": 1.5625, "exhaustive_binary_passed": 256},
                "error": None,
            }) + "\n")
            (out / "inputs").mkdir()
            (out / "inputs" / "initial_program.py").write_text(source)
            dispositions = discovery_evidence.assess_dispositions(
                benchmark="sorting",
                execution_status="complete",
                best_source=source,
                recorded_metrics={"exhaustive_binary_passed": 256, "comparators": 28},
                evaluator_review={"exhaustive_binary_passed": 256, "zero_one_verified": True},
                attempt_count=1,
                seed_source=source,
            )
            self.assertEqual(dispositions["execution_status"], "complete")
            self.assertEqual(dispositions["evidence_verification_status"], "verified")
            self.assertEqual(dispositions["scientific_acceptance"], "not_accepted")
            self.assertFalse(dispositions["reference_comparison"]["improved_compactness"])
            sealed = discovery_evidence.seal_experiment_record(out, {
                "run_id": out.name,
                "benchmark_id": "sorting",
                "dispositions": dispositions,
                "attempt_count": 1,
            })
            self.assertEqual(sealed["evidence_schema"], "evo_evidence_v1")
            self.assertTrue(sealed["content_sha256"])
            loaded = discovery_evidence.load_sealed_record(out)
            self.assertEqual(loaded["content_sha256"], sealed["content_sha256"])
            self.assertEqual(loaded["dispositions"]["scientific_acceptance"], "not_accepted")

    def test_benchmark_allowlist(self):
        with self.assertRaises(ValueError):
            scalar_openevolve.start_run(benchmark="unknown")
        with self.assertRaises(ValueError):
            scalar_openevolve.start_run(benchmark="sorting", iterations=41)
        self.assertIsNone(scalar_openevolve.get_run("../outside"))


if __name__ == "__main__":
    unittest.main()
