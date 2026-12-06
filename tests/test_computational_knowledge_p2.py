"""P2 computational knowledge and lossless compression experiment."""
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

from evostrategy.studio import comparative_compression_sample as comp_llm
from evostrategy.studio import computational_knowledge as knowledge
from evostrategy.studio import discovery_contracts as contracts
from evostrategy.studio import discovery_lifecycle as life
from evostrategy.studio.paths import ROOT as PKG_ROOT

COMP = PKG_ROOT / "experiments" / "openevolve_lossless_compression"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class LosslessCompressionTests(unittest.TestCase):
    def test_exact_reconstruction_gates_efficiency(self):
        evaluator = _load("p2_eval", COMP / "evaluator.py")
        indep = _load("p2_indep", COMP / "independent_verify.py")
        identity = (COMP / "initial_program.py").read_text(encoding="utf-8")
        rle = _load("p2_ref", COMP / "reference_codec.py").REFERENCE_SOURCE
        id_m = evaluator.inspect_source(identity)["metrics"]
        rle_m = evaluator.inspect_source(rle)["metrics"]
        self.assertEqual(id_m["exact_reconstruction"], 1.0)
        self.assertEqual(rle_m["exact_reconstruction"], 1.0)
        self.assertGreater(rle_m["compression_ratio"], id_m["compression_ratio"])
        self.assertEqual(id_m["compression_ratio"], 1.0)
        self.assertTrue(indep.verify_source(rle)["exact_reconstruction"])
        self.assertEqual(
            indep.verify_source(rle)["compression_ratio"],
            rle_m["compression_ratio"],
        )

    def test_invalid_codec_gets_no_efficiency_credit(self):
        evaluator = _load("p2_eval_bad", COMP / "evaluator.py")
        bad = "def codec():\n    return {'version': 1, 'pipeline': [{'op': 'gzip'}]}\n"
        metrics = evaluator.inspect_source(bad)["metrics"]
        self.assertEqual(metrics["exact_reconstruction"], 0.0)
        self.assertEqual(metrics["compression_ratio"], 0.0)
        self.assertEqual(metrics["combined_score"], 0.0)


class KnowledgeCatalogTests(unittest.TestCase):
    def test_seed_and_ingest_persist_independently(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(knowledge, "KNOWLEDGE_ROOT", root):
                published = knowledge.seed_reference_knowledge()
                self.assertGreaterEqual(len(published), 2)
                catalog = knowledge.catalog()
                self.assertGreaterEqual(catalog["counts_by_status"]["reference_knowledge"], 2)
                statuses = {i["scientific_status"] for i in catalog["items"]}
                self.assertIn(contracts.KNOWLEDGE_STATUS_REFERENCE, statuses)
                rle = next(
                    i for i in catalog["items"]
                    if i["structural_characteristics"].get("codec_ops") == ["rle"]
                )
                detail = knowledge.get_artifact(rle["knowledge_artifact_id"])
                self.assertIsNotNone(detail)
                self.assertEqual(detail["content_id"], contracts.content_id(detail["source_sha256"]))
                # Second persist of same content returns existing sealed record.
                again = knowledge.persist(detail)
                self.assertEqual(again["content_sha256"], detail["content_sha256"])

    def test_contracts_include_compression_and_knowledge_selection(self):
        catalog = contracts.catalog()
        ids = {e["experiment_id"] for e in catalog["experiments"]}
        self.assertIn(contracts.EXPERIMENT_COMPRESSION, ids)
        self.assertIn("knowledge_artifact_id", catalog["selection_keys"])
        self.assertEqual(contracts.benchmark_for_run_id("comp-oe-abc"), "compression")
        self.assertEqual(contracts.condition_for_run_id("comp-llm-abc"), "llm_sample")


class CompressionLifecycleTests(unittest.TestCase):
    def test_independent_sampling_ingests_knowledge(self):
        seed = (COMP / "initial_program.py").read_text(encoding="utf-8")
        rle = _load("p2_ref2", COMP / "reference_codec.py").REFERENCE_SOURCE

        def fake_complete(model, prompt):
            return rle, {"elapsed_s": 0.01, "eval_count": 1}

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            life, "ARTIFACT_ROOT", Path(tmp)
        ), patch.object(comp_llm, "_ollama_complete", side_effect=fake_complete), patch.object(
            knowledge, "KNOWLEDGE_ROOT", Path(tmp) / "knowledge"
        ):
            with life.jobs_lock():
                life._jobs.clear()
            started = comp_llm.start_run(samples=1, model="qwen2.5-coder:7b")
            run_id = started["run_id"]
            deadline = time.time() + 30
            data = None
            while time.time() < deadline:
                data = comp_llm.get_run(run_id)
                if data and data["status"] not in ("running", "queued"):
                    break
                time.sleep(0.05)
            self.assertIsNotNone(data)
            self.assertEqual(data["status"], "complete")
            self.assertEqual(data["condition"], "llm_sample")
            self.assertFalse(data["evolutionary_search"])
            discovery = data["discovery"]
            self.assertTrue(discovery.get("knowledge_artifact_id"))
            artifact = knowledge.get_artifact(discovery["knowledge_artifact_id"])
            self.assertIsNotNone(artifact)
            self.assertIn(
                artifact["scientific_status"],
                {
                    contracts.KNOWLEDGE_STATUS_PROPOSED,
                    contracts.KNOWLEDGE_STATUS_VERIFIED,
                    contracts.KNOWLEDGE_STATUS_EVOLUTIONARY,
                },
            )
            self.assertNotEqual(artifact["scientific_status"], contracts.KNOWLEDGE_STATUS_ACCEPTED)
            # Parent fabrication forbidden for independent samples.
            for rec in discovery.get("candidates", []):
                self.assertIsNone(rec.get("parent_id"))


if __name__ == "__main__":
    unittest.main()
