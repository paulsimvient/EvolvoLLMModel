"""P3 computational composition, novelty and generalization."""
from __future__ import annotations

import importlib.util
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evostrategy.studio import comparative_composition_sample as cx_llm
from evostrategy.studio import computational_composition
from evostrategy.studio import computational_knowledge as knowledge
from evostrategy.studio import discovery_contracts as contracts
from evostrategy.studio import discovery_lifecycle as life
from evostrategy.studio.paths import ROOT as PKG_ROOT

CX = PKG_ROOT / "experiments" / "openevolve_computational_composition"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TypedCompositionTests(unittest.TestCase):
    def test_contracts_and_typed_composition(self):
        runtime = _load("cx_rt", CX / "transform_runtime.py")
        self.assertIn("delta", runtime.TRANSFORM_CONTRACTS)
        self.assertIn("frame", runtime.TRANSFORM_CONTRACTS)
        refs = _load("cx_refs", CX / "reference_transforms.py")
        analysis = _load("cx_an", CX / "composition_analysis.py")
        padded_vs_rle = analysis.analyze_pair(refs.RLE_PADDED_SOURCE, refs.RLE_SOURCE)
        self.assertTrue(padded_vs_rle["syntactic_novelty"])
        self.assertTrue(padded_vs_rle["redundant_rearrangement"])
        self.assertTrue(padded_vs_rle["experimentally_equivalent"])
        self.assertFalse(padded_vs_rle["behavioral_difference"])
        delta_vs_rle = analysis.analyze_pair(refs.DELTA_RLE_SOURCE, refs.RLE_SOURCE)
        self.assertTrue(delta_vs_rle["simplified_structural_novelty"])
        self.assertTrue(delta_vs_rle["meaningful_computational_benefit"])
        identity_vs_rle = analysis.analyze_pair(refs.IDENTITY_SOURCE, refs.RLE_SOURCE)
        self.assertFalse(identity_vs_rle["meaningful_computational_benefit"])

    def test_dev_fitness_excludes_assessment(self):
        evaluator = _load("cx_ev", CX / "evaluator.py")
        refs = _load("cx_refs2", CX / "reference_transforms.py")
        inspected = evaluator.inspect_source(refs.RLE_SOURCE, validation=True)
        self.assertEqual(inspected["partition"], "development")
        self.assertIn("assessment", inspected)
        # Assessment metrics must not be copied into fitness combined_score source.
        self.assertIn("exact_reconstruction", inspected["assessment"]["metrics"])
        self.assertEqual(
            inspected["metrics"]["fixtures_total"],
            float(len(_load("cx_ds", CX / "datasets.py").development_fixtures())),
        )
        self.assertNotEqual(
            inspected["metrics"]["fixtures_total"],
            inspected["assessment"]["metrics"]["fixtures_total"],
        )

    def test_overhead_accounted_for_frame(self):
        evaluator = _load("cx_ev2", CX / "evaluator.py")
        refs = _load("cx_refs3", CX / "reference_transforms.py")
        framed = evaluator.inspect_source(refs.FRAMED_RLE_SOURCE, validation=True)
        plain = evaluator.inspect_source(refs.RLE_SOURCE, validation=True)
        self.assertEqual(framed["metrics"]["exact_reconstruction"], 1.0)
        self.assertGreater(framed["metrics"]["header_overhead_bytes"], 0.0)
        self.assertGreater(
            framed["metrics"]["encoded_bytes"], plain["metrics"]["encoded_bytes"]
        )

    def test_independent_verifier_agrees(self):
        indep = _load("cx_iv", CX / "independent_verify.py")
        refs = _load("cx_refs4", CX / "reference_transforms.py")
        evaluator = _load("cx_ev3", CX / "evaluator.py")
        for source in (refs.RLE_SOURCE, refs.DELTA_RLE_SOURCE, refs.FRAMED_RLE_SOURCE):
            ev = evaluator.inspect_source(source)["metrics"]
            iv = indep.verify_source(source)
            self.assertEqual(bool(ev["exact_reconstruction"] == 1.0), iv["exact_reconstruction"])


class CompositionKnowledgeTests(unittest.TestCase):
    def test_seed_composition_references_and_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(knowledge, "KNOWLEDGE_ROOT", Path(tmp)):
                published = knowledge.seed_reference_knowledge()
                composition_refs = [
                    p for p in published
                    if p.get("artifact_kind") == contracts.ARTIFACT_KIND_TYPED_COMPOSITION
                ]
                self.assertGreaterEqual(len(composition_refs), 3)
                catalog = knowledge.catalog()
                self.assertGreaterEqual(catalog["counts_by_status"]["reference_knowledge"], 3)
                # Reuse: fetch by content identity for subsequent research selection.
                artifact = knowledge.get_artifact(composition_refs[0]["knowledge_artifact_id"])
                self.assertTrue(artifact["provenance"].get("reusable_in_subsequent_research")
                                or artifact["provenance"].get("origin") == "hand_authored_reference")

    def test_contracts_include_composition_experiment(self):
        catalog = contracts.catalog()
        ids = {e["experiment_id"] for e in catalog["experiments"]}
        self.assertIn(contracts.EXPERIMENT_COMPOSITION, ids)
        self.assertEqual(contracts.benchmark_for_run_id("cx-oe-abc"), "composition")
        self.assertEqual(contracts.condition_for_run_id("cx-llm-abc"), "llm_sample")
        self.assertIn("syntactic_novelty", catalog["novelty_kinds"])


class CompositionLifecycleTests(unittest.TestCase):
    def test_llm_sample_ingests_and_no_fabricated_parents(self):
        refs = _load("cx_refs5", CX / "reference_transforms.py")

        def fake_complete(model, prompt):
            return refs.DELTA_RLE_SOURCE, {"elapsed_s": 0.01, "eval_count": 1}

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            life, "ARTIFACT_ROOT", Path(tmp)
        ), patch.object(cx_llm, "_ollama_complete", side_effect=fake_complete), patch.object(
            knowledge, "KNOWLEDGE_ROOT", Path(tmp) / "knowledge"
        ):
            with life.jobs_lock():
                life._jobs.clear()
            started = cx_llm.start_run(samples=1, model="qwen2.5-coder:7b")
            run_id = started["run_id"]
            deadline = time.time() + 30
            data = None
            while time.time() < deadline:
                data = cx_llm.get_run(run_id)
                if data and data["status"] not in ("running", "queued"):
                    break
                time.sleep(0.05)
            self.assertIsNotNone(data)
            self.assertEqual(data["status"], "complete")
            self.assertFalse(data["evolutionary_search"])
            discovery = data["discovery"]
            for rec in discovery.get("candidates", []):
                self.assertIsNone(rec.get("parent_id"))
            self.assertTrue(discovery.get("knowledge_artifact_id"))
            method = computational_composition.methodology()
            self.assertEqual(method["experiment_id"], contracts.EXPERIMENT_COMPOSITION)
            self.assertIn("delta", method["computational_contracts"])


if __name__ == "__main__":
    unittest.main()
