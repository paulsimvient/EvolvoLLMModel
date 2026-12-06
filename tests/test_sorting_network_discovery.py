"""Standalone computational fixtures; no model inference or candidate Python execution."""
import importlib.util
import json
import os
import shutil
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
rspec = importlib.util.spec_from_file_location("sorting_reference", BENCH / "reference_network.py")
reference = importlib.util.module_from_spec(rspec)
rspec.loader.exec_module(reference)

from evostrategy.studio import discovery_evidence, scalar_openevolve


def _seed_run(out: Path, source: str, *, with_checkpoint: bool = True, with_ledger: bool = True):
    (out / "inputs").mkdir(parents=True)
    for name in ("initial_program.py", "evaluator.py", "config.yaml"):
        shutil.copy2(BENCH / name, out / "inputs" / name)
    (out / "best").mkdir()
    (out / "best" / "best_program.py").write_text(source)
    (out / "best" / "best_program_info.json").write_text(json.dumps({
        "id": "p1",
        "iteration": 0,
        "metrics": {
            "combined_score": 1.5625,
            "exhaustive_binary_passed": 256,
            "exhaustive_binary_cases": 256,
            "comparators": 28,
            "exhaustive_correct": 1.0,
        },
    }))
    if with_checkpoint:
        programs = out / "checkpoints" / "checkpoint_1" / "programs"
        programs.mkdir(parents=True)
        (programs / "p1.json").write_text(json.dumps({
            "id": "p1",
            "code": source,
            "parent_id": None,
            "iteration_found": 0,
            "metrics": {
                "combined_score": 1.5625,
                "exhaustive_binary_passed": 256,
                "exhaustive_binary_cases": 256,
                "comparators": 28,
            },
        }))
    if with_ledger:
        (out / "evaluation_attempts.jsonl").write_text(json.dumps({
            "source": source,
            "source_sha256": discovery_evidence.sha(source),
            "metrics": {
                "combined_score": 1.5625,
                "exhaustive_binary_passed": 256,
                "exhaustive_binary_cases": 256,
                "comparators": 28,
            },
            "error": None,
        }) + "\n")
    discovery_evidence.atomic_json(out / "studio_manifest.json", {
        "run_id": out.name,
        "benchmark_id": "sorting",
        "evaluator_sha256": discovery_evidence.file_sha(BENCH / "evaluator.py"),
        "initial_sha256": discovery_evidence.file_sha(out / "inputs" / "initial_program.py"),
        "config_sha256": discovery_evidence.file_sha(out / "inputs" / "config.yaml"),
        "status": "complete",
        "model": "qwen2.5-coder:7b",
        "iterations": 3,
    })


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
        self.assertEqual(result["validation"]["inspection_partition_passed"], 128)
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

    def test_known_reference_19_verified_and_not_evolutionary(self):
        """P0.8: separately identified 19-CE reference verifies exhaustively."""
        meta = reference.reference_metadata()
        self.assertEqual(meta["comparators"], 19)
        self.assertFalse(meta["evolutionary_discovery"])
        self.assertEqual(meta["construction"], "literature_batcher_odd_even_mergesort")
        verified = reference.verify_reference()
        self.assertTrue(verified["zero_one_verified"])
        self.assertEqual(verified["exhaustive_binary_passed"], 256)
        self.assertEqual(verified["comparators"], 19)
        self.assertFalse(verified["evolutionary_discovery"])
        loaded = discovery_evidence.load_known_reference()
        self.assertEqual(loaded["reference_id"], "batcher_oddeven_n8_s19_v1")
        self.assertTrue(loaded["verification"]["zero_one_verified"])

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
            # Without ledger/seal inventory, evidence must not be classified verified.
            self.assertNotEqual(disp["evidence_verification_status"], "verified")
            self.assertEqual(disp["scientific_acceptance"], "not_accepted")

    def test_seal_and_disposition_separation(self):
        """P0.3–P0.7: completion ≠ correctness ≠ evidence ≠ acceptance; sealed inventory."""
        source = (BENCH / "initial_program.py").read_text()
        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            _seed_run(out, source)
            dispositions = discovery_evidence.assess_dispositions(
                benchmark="sorting",
                execution_status="complete",
                best_source=source,
                recorded_metrics={
                    "exhaustive_binary_passed": 256,
                    "exhaustive_binary_cases": 256,
                    "comparators": 28,
                },
                evaluator_review={
                    "exhaustive_binary_passed": 256,
                    "exhaustive_binary_cases": 256,
                    "zero_one_verified": True,
                },
                attempt_count=1,
                seed_source=source,
                attempt_ledger_present=True,
                evaluator_matches_manifest=True,
                seal_valid=True,
                inventory_ok=True,
            )
            self.assertEqual(dispositions["execution_status"], "complete")
            self.assertEqual(dispositions["computational_correctness"], "correct")
            self.assertEqual(dispositions["evidence_completeness"], "complete")
            self.assertEqual(dispositions["evidence_verification_status"], "verified")
            self.assertEqual(dispositions["scientific_acceptance"], "not_accepted")
            self.assertFalse(dispositions["recorded_improvement"]["vs_seed"])
            self.assertFalse(dispositions["recorded_improvement"]["vs_known_reference"])
            self.assertEqual(dispositions["reference_comparison"]["known_reference_comparators"], 19)
            self.assertFalse(dispositions["reference_comparison"]["known_reference_evolutionary_discovery"])
            record = discovery_evidence.build_seal_record(
                out,
                run_id=out.name,
                benchmark="sorting",
                dispositions=dispositions,
                metrics={"comparators": 28, "exhaustive_binary_passed": 256},
                best_source=source,
                post_run_review={"independent_agreement": "matched"},
                attempt_count=1,
                model="qwen2.5-coder:7b",
                iterations=3,
                error=None,
                started_at=None,
                finished_at=None,
            )
            self.assertTrue(record["evidence_inventory"])
            sealed = discovery_evidence.seal_experiment_record(out, record)
            self.assertEqual(sealed["evidence_schema"], "evo_evidence_v1")
            self.assertTrue(sealed["content_sha256"])
            loaded = discovery_evidence.load_sealed_record(out)
            self.assertEqual(loaded["content_sha256"], sealed["content_sha256"])
            self.assertEqual(loaded["dispositions"]["scientific_acceptance"], "not_accepted")
            reload = discovery_evidence.reload_sealed_evidence(out)
            self.assertTrue(reload["seal_valid"])
            self.assertTrue(reload["inventory_verification"]["ok"])

    def test_incomplete_evidence_not_verified(self):
        """P0.7: missing ledger / invalid seal / mismatch prevent verified + acceptance."""
        source = (BENCH / "initial_program.py").read_text()
        missing_ledger = discovery_evidence.assess_dispositions(
            benchmark="sorting",
            execution_status="complete",
            best_source=source,
            recorded_metrics={
                "exhaustive_binary_passed": 256,
                "exhaustive_binary_cases": 256,
                "comparators": 28,
            },
            evaluator_review={"exhaustive_binary_passed": 256, "zero_one_verified": True},
            attempt_count=0,
            seed_source=source,
            attempt_ledger_present=False,
            evaluator_matches_manifest=True,
            seal_valid=True,
            inventory_ok=True,
        )
        self.assertNotEqual(missing_ledger["evidence_verification_status"], "verified")
        self.assertEqual(missing_ledger["scientific_acceptance"], "not_accepted")
        mismatch = discovery_evidence.assess_dispositions(
            benchmark="sorting",
            execution_status="complete",
            best_source=source,
            recorded_metrics={
                "exhaustive_binary_passed": 200,
                "exhaustive_binary_cases": 256,
                "comparators": 28,
            },
            evaluator_review=None,
            attempt_count=1,
            seed_source=source,
            attempt_ledger_present=True,
            evaluator_matches_manifest=True,
            seal_valid=True,
            inventory_ok=True,
        )
        self.assertNotEqual(mismatch["evidence_verification_status"], "verified")
        self.assertEqual(mismatch["scientific_acceptance"], "not_accepted")

    def test_inventory_detects_candidate_and_ledger_tamper(self):
        """P0.6: candidate modification, ledger modification, missing checkpoints."""
        source = (BENCH / "initial_program.py").read_text()
        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            _seed_run(out, source)
            dispositions = discovery_evidence.assess_dispositions(
                benchmark="sorting",
                execution_status="complete",
                best_source=source,
                recorded_metrics={
                    "exhaustive_binary_passed": 256,
                    "exhaustive_binary_cases": 256,
                    "comparators": 28,
                },
                evaluator_review={"exhaustive_binary_passed": 256, "zero_one_verified": True},
                attempt_count=1,
                seed_source=source,
                attempt_ledger_present=True,
                evaluator_matches_manifest=True,
                seal_valid=True,
                inventory_ok=True,
            )
            record = discovery_evidence.build_seal_record(
                out, run_id=out.name, benchmark="sorting", dispositions=dispositions,
                metrics={"comparators": 28}, best_source=source, post_run_review=None,
                attempt_count=1, model="m", iterations=1, error=None,
                started_at=None, finished_at=None,
            )
            discovery_evidence.seal_experiment_record(out, record)

            # Candidate modification
            prog = next((out / "checkpoints").rglob("*.json"))
            raw = json.loads(prog.read_text())
            raw["code"] = raw["code"] + "\n# tampered\n"
            prog.write_text(json.dumps(raw))
            check = discovery_evidence.reload_sealed_evidence(out)
            self.assertFalse(check["inventory_verification"]["ok"])
            self.assertTrue(any("checkpoints/" in p for p in check["inventory_verification"]["modified"]))

        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            _seed_run(out, source)
            record = discovery_evidence.build_seal_record(
                out, run_id=out.name, benchmark="sorting", dispositions=dispositions,
                metrics={"comparators": 28}, best_source=source, post_run_review=None,
                attempt_count=1, model="m", iterations=1, error=None,
                started_at=None, finished_at=None,
            )
            discovery_evidence.seal_experiment_record(out, record)
            ledger = out / "evaluation_attempts.jsonl"
            ledger.write_text(ledger.read_text() + json.dumps({
                "source": source,
                "source_sha256": discovery_evidence.sha(source),
                "metrics": {"combined_score": 0.0},
                "error": "extra",
            }) + "\n")
            check = discovery_evidence.reload_sealed_evidence(out)
            self.assertIn("evaluation_attempts.jsonl", check["inventory_verification"]["modified"])

        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            _seed_run(out, source)
            record = discovery_evidence.build_seal_record(
                out, run_id=out.name, benchmark="sorting", dispositions=dispositions,
                metrics={"comparators": 28}, best_source=source, post_run_review=None,
                attempt_count=1, model="m", iterations=1, error=None,
                started_at=None, finished_at=None,
            )
            discovery_evidence.seal_experiment_record(out, record)
            shutil.rmtree(out / "checkpoints")
            check = discovery_evidence.reload_sealed_evidence(out)
            self.assertFalse(check["inventory_verification"]["ok"])
            self.assertTrue(check["inventory_verification"]["missing"])

    def test_duplicate_seal_and_assessment_and_reload(self):
        """P0.6: duplicate seal publication fails; assessment stored; reload after restart."""
        source = (BENCH / "initial_program.py").read_text()
        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            _seed_run(out, source)
            dispositions = discovery_evidence.assess_dispositions(
                benchmark="sorting",
                execution_status="complete",
                best_source=source,
                recorded_metrics={
                    "exhaustive_binary_passed": 256,
                    "exhaustive_binary_cases": 256,
                    "comparators": 28,
                },
                evaluator_review={"exhaustive_binary_passed": 256, "zero_one_verified": True},
                attempt_count=1,
                seed_source=source,
                attempt_ledger_present=True,
                evaluator_matches_manifest=True,
                seal_valid=True,
                inventory_ok=True,
            )
            record = discovery_evidence.build_seal_record(
                out, run_id=out.name, benchmark="sorting", dispositions=dispositions,
                metrics={"comparators": 28}, best_source=source, post_run_review=None,
                attempt_count=1, model="m", iterations=1, error=None,
                started_at=None, finished_at=None,
            )
            first = discovery_evidence.seal_experiment_record(out, record)
            with self.assertRaises(FileExistsError):
                discovery_evidence.seal_experiment_record(out, record)
            assessment = discovery_evidence.store_assessment(out, {
                "dispositions": dispositions,
                "note": "post_restart_assessment",
            })
            self.assertTrue((out / "sealed" / "assessments" / (assessment["assessment_id"] + ".json")).is_file())
            # Simulate application restart: no in-memory state; reload from disk.
            again = discovery_evidence.reload_sealed_evidence(out)
            self.assertEqual(again["seal_identity"], first["content_sha256"])
            self.assertTrue(again["inventory_verification"]["ok"])
            details = discovery_evidence.detail(
                out, "sorting", BENCH / "evaluator.py", "complete",
                {"program_id": "p1", "exhaustive_binary_passed": 256, "comparators": 28},
                source,
            )
            self.assertEqual(details["seal_identity"], first["content_sha256"])
            self.assertEqual(details["known_reference"]["comparators"], 19)
            self.assertFalse(details["known_reference"]["evolutionary_discovery"])
            self.assertEqual(details["dispositions"]["scientific_acceptance"], "not_accepted")

    def test_exact_metric_agreement_rejects_truncated_floats(self):
        """P0 close: exact metric agreement without int() truncation."""
        source = (BENCH / "initial_program.py").read_text()
        truncated = discovery_evidence.assess_dispositions(
            benchmark="sorting",
            execution_status="complete",
            best_source=source,
            recorded_metrics={
                "exhaustive_binary_passed": 256.9,
                "exhaustive_binary_cases": 256,
                "comparators": 28,
            },
            evaluator_review=None,
            attempt_count=1,
            seed_source=source,
            attempt_ledger_present=True,
            evaluator_matches_manifest=True,
            seal_valid=True,
            inventory_ok=True,
        )
        self.assertNotEqual(truncated["evidence_verification_status"], "verified")
        self.assertIn("metric_mismatch:exhaustive_binary_passed", truncated["reasons"])

    def test_unexpected_checkpoint_artifact_detected(self):
        source = (BENCH / "initial_program.py").read_text()
        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            _seed_run(out, source)
            discovery_evidence.seal_experiment_record(
                out,
                discovery_evidence.build_seal_record(
                    out, run_id=out.name, benchmark="sorting",
                    dispositions={"execution_status": "complete", "scientific_acceptance": "not_accepted"},
                    metrics={"comparators": 28}, best_source=source, post_run_review=None,
                    attempt_count=1, model="m", iterations=1, error=None,
                    started_at=None, finished_at=None,
                ),
            )
            extra = out / "checkpoints" / "checkpoint_1" / "programs" / "extra-id.json"
            extra.write_text(json.dumps({"id": "extra-id", "code": source}))
            check = discovery_evidence.verify_evidence_inventory(
                out, discovery_evidence.load_sealed_record(out)["evidence_inventory"]
            )
            self.assertFalse(check["ok"])
            self.assertTrue(any("extra-id.json" in p for p in check["unexpected"]))

    def test_terminal_publication_sequence_manifest_stable(self):
        """Integration: finalize manifest before seal; no seal-hash circular rewrite."""
        source = (BENCH / "initial_program.py").read_text()
        with tempfile.TemporaryDirectory(prefix="sort-oe-") as tmp:
            out = Path(tmp)
            _seed_run(out, source)
            sealed = discovery_evidence.publish_terminal_evidence(
                out,
                benchmark="sorting",
                terminal="complete",
                finished_at="2026-12-06T20:00:00+00:00",
                error=None,
                returncode=0,
                post_run_review={
                    "exhaustive_binary_passed": 256,
                    "exhaustive_binary_cases": 256,
                    "zero_one_verified": True,
                    "independent_agreement": "matched",
                },
                best_source=source,
                metrics={
                    "program_id": "p1",
                    "combined_score": 1.5625,
                    "exhaustive_binary_passed": 256,
                    "exhaustive_binary_cases": 256,
                    "comparators": 28,
                },
                model="qwen2.5-coder:7b",
                iterations=1,
                started_at="2026-12-06T19:59:00+00:00",
                evaluator_path=BENCH / "evaluator.py",
                seed_source=source,
            )
            manifest = discovery_evidence.read_json(out / "studio_manifest.json")
            self.assertNotIn("sealed_content_sha256", manifest)
            self.assertEqual(manifest["status"], "complete")
            inv = sealed["evidence_inventory"]
            manifest_entry = next(item for item in inv if item["path"] == "studio_manifest.json")
            self.assertEqual(manifest_entry["sha256"], discovery_evidence.file_sha(out / "studio_manifest.json"))
            reload = discovery_evidence.reload_sealed_evidence(out)
            self.assertTrue(reload["seal_valid"])
            self.assertTrue(reload["inventory_verification"]["ok"])
            self.assertEqual(reload["seal_identity"], sealed["content_sha256"])
            self.assertTrue((out / "sealed" / "terminal_pointer.json").is_file())
            # Simulate application restart: drop any in-memory job table and reload.
            with scalar_openevolve._lock:
                scalar_openevolve._jobs.clear()
            again = discovery_evidence.reload_sealed_evidence(out)
            self.assertEqual(again["seal_identity"], sealed["content_sha256"])
            self.assertTrue(again["inventory_verification"]["ok"])

    def test_benchmark_allowlist(self):
        with self.assertRaises(ValueError):
            scalar_openevolve.start_run(benchmark="unknown")
        with self.assertRaises(ValueError):
            scalar_openevolve.start_run(benchmark="sorting", iterations=41)
        self.assertIsNone(scalar_openevolve.get_run("../outside"))


if __name__ == "__main__":
    unittest.main()
