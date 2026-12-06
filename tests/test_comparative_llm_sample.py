"""Comparative LLM sampling is not evolutionary search."""
import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evostrategy.studio import comparative_llm_sample as llm
from evostrategy.studio import discovery_contracts
from evostrategy.studio import discovery_lifecycle as life
from evostrategy.studio.paths import ROOT as PKG_ROOT

BENCH = PKG_ROOT / "experiments" / "openevolve_sorting_network"
SEED = (BENCH / "initial_program.py").read_text()


class ComparativeLlmSampleTests(unittest.TestCase):
    def test_contracts_distinguish_conditions(self):
        self.assertEqual(discovery_contracts.condition_for_run_id("sort-oe-abc"), "evolutionary")
        self.assertEqual(discovery_contracts.condition_for_run_id("sort-llm-abc"), "llm_sample")
        self.assertFalse(
            discovery_contracts.CONDITION_LLM_SAMPLE
            == discovery_contracts.CONDITION_EVOLUTIONARY
        )

    def test_independent_sampling_records_no_lineage(self):
        def fake_complete(model, prompt):
            return SEED, {"elapsed_s": 0.01, "eval_count": 1}

        with tempfile.TemporaryDirectory() as tmp, patch.object(
            life, "ARTIFACT_ROOT", Path(tmp)
        ), patch.object(llm, "_ollama_complete", side_effect=fake_complete):
            with life.jobs_lock():
                life._jobs.clear()
            started = llm.start_run(samples=2, model="qwen2.5-coder:7b")
            run_id = started["run_id"]
            deadline = time.time() + 30
            while time.time() < deadline:
                data = llm.get_run(run_id)
                if data and data["status"] not in ("running", "queued"):
                    break
                time.sleep(0.05)
            data = llm.get_run(run_id)
            self.assertIsNotNone(data)
            self.assertEqual(data["condition"], "llm_sample")
            self.assertFalse(data["evolutionary_search"])
            self.assertEqual(data["status"], "complete")
            discovery = data["discovery"]
            for rec in discovery["candidates"]:
                self.assertIsNone(rec.get("parent_id"))
                self.assertEqual(rec.get("lineage_kind"), "independent_proposal")
            # Identical seed-like source may repeat; content IDs collapse, evaluations do not.
            eids = [r["evaluation_id"] for r in discovery["attempts"] if r.get("evaluation_id")]
            self.assertEqual(len(eids), len(set(eids)))
            self.assertEqual(discovery["dispositions"]["scientific_acceptance"], "not_accepted")
            self.assertTrue(discovery["seal_identity"])
            reload = __import__(
                "evostrategy.studio.discovery_evidence", fromlist=["reload_sealed_evidence"]
            ).reload_sealed_evidence(Path(tmp) / run_id)
            self.assertTrue(reload["seal_valid"])
            self.assertTrue(reload["inventory_verification"]["ok"])
            self.assertNotIn(
                "sealed_content_sha256",
                json.loads((Path(tmp) / run_id / "studio_manifest.json").read_text()),
            )


if __name__ == "__main__":
    unittest.main()
