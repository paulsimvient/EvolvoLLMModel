"""P1 architectural consolidation: contracts, lifecycle, selection, identities."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evostrategy.studio import comparative_experiment
from evostrategy.studio import discovery_contracts as contracts
from evostrategy.studio import discovery_evidence as evidence
from evostrategy.studio import discovery_lifecycle as life
from evostrategy.studio.paths import ROOT as PKG_ROOT

BENCH = PKG_ROOT / "experiments" / "openevolve_sorting_network"


class DiscoveryContractsTests(unittest.TestCase):
    def test_experiment_supports_multiple_conditions(self):
        catalog = contracts.catalog()
        sorting = next(e for e in catalog["experiments"] if e["experiment_id"] == contracts.EXPERIMENT_SORTING)
        ids = {c["condition_id"] for c in sorting["conditions"]}
        self.assertEqual(
            ids,
            {
                contracts.CONDITION_SEED_REFERENCE,
                contracts.CONDITION_KNOWN_REFERENCE,
                contracts.CONDITION_LLM_SAMPLE,
                contracts.CONDITION_EVOLUTIONARY,
            },
        )
        self.assertIn(contracts.CONDITION_LLM_SAMPLE, catalog["runnable_conditions"])
        self.assertIn(contracts.CONDITION_SEED_REFERENCE, catalog["reference_conditions"])

    def test_identity_kinds_are_distinct(self):
        digest = "a" * 64
        cid = contracts.content_id(digest)
        eid_a = contracts.evaluation_id(kind="attempt", identity="1")
        eid_b = contracts.evaluation_id(kind="attempt", identity="2")
        nid = contracts.native_program_id("prog-1")
        self.assertTrue(cid.startswith("content:"))
        self.assertNotEqual(eid_a, eid_b)
        self.assertNotEqual(cid, eid_a)
        self.assertNotEqual(cid, nid)
        self.assertEqual(contracts.lineage_kind_for_condition(contracts.CONDITION_EVOLUTIONARY), "evolutionary_ancestry")
        self.assertEqual(contracts.lineage_kind_for_condition(contracts.CONDITION_LLM_SAMPLE), "independent_proposal")

    def test_validate_selection_rejects_unknown_and_normalizes(self):
        ok = contracts.validate_selection({
            "experiment_id": contracts.EXPERIMENT_SORTING,
            "benchmark_id": "sorting",
            "condition": "evolutionary",
            "run_id": "",
            "candidate_id": None,
            "observation_index": 0,
        })
        self.assertIsNone(ok["run_id"])
        self.assertEqual(ok["observation_index"], 0)
        with self.assertRaises(ValueError):
            contracts.validate_selection({"benchmark_id": "nope"})
        with self.assertRaises(ValueError):
            contracts.validate_selection({"condition": "made_up"})


class DiscoveryLifecycleTests(unittest.TestCase):
    def test_shared_job_table_and_match(self):
        self.assertIs(life._jobs, __import__("evostrategy.studio.scalar_openevolve", fromlist=["_jobs"])._jobs)
        self.assertEqual(life.match_run("sort-oe-abc"), ("sorting", "evolutionary"))
        self.assertEqual(life.match_run("sort-llm-abc"), ("sorting", "llm_sample"))
        self.assertEqual(life.match_run("scalar-oe-abc"), ("scalar", "evolutionary"))
        self.assertIsNone(life.match_run("../escape"))

    def test_prepare_run_refuses_concurrent_launch(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(life, "ARTIFACT_ROOT", Path(tmp)):
            with life.jobs_lock():
                life._jobs.clear()
            out, job = life.prepare_run_directory(
                prefix=contracts.PREFIX_SORT_OE,
                benchmark="sorting",
                condition=contracts.CONDITION_EVOLUTIONARY,
                model="qwen2.5-coder:7b",
                budget=1,
                budget_key="iterations",
            )
            self.assertTrue((out / "studio_manifest.json").is_file())
            self.assertEqual(job.experiment_id, contracts.EXPERIMENT_SORTING)
            with self.assertRaises(ValueError):
                life.prepare_run_directory(
                    prefix=contracts.PREFIX_SORT_LLM,
                    benchmark="sorting",
                    condition=contracts.CONDITION_LLM_SAMPLE,
                    model="qwen2.5-coder:7b",
                    budget=1,
                    budget_key="samples",
                )
            with life.jobs_lock():
                life._jobs.clear()


class ComparativeMethodologyTests(unittest.TestCase):
    def test_methodology_references_and_non_claims(self):
        method = comparative_experiment.methodology()
        self.assertEqual(method["experiment_id"], contracts.EXPERIMENT_SORTING)
        refs = method["references"]
        self.assertEqual(refs[contracts.CONDITION_SEED_REFERENCE]["comparators"], 28)
        self.assertEqual(refs[contracts.CONDITION_KNOWN_REFERENCE]["comparators"], 19)
        self.assertFalse(refs[contracts.CONDITION_SEED_REFERENCE]["evolutionary_search"])
        self.assertIn("single diagnostic comparison", " ".join(method["non_claims"]).lower())

    def test_detail_indexes_content_and_evaluation_identities(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sort-oe-p1id"
            out.mkdir()
            (out / "inputs").mkdir()
            for name in ("initial_program.py", "evaluator.py", "config.yaml"):
                (out / "inputs" / name).write_text((BENCH / name).read_text(), encoding="utf-8")
            source = (BENCH / "initial_program.py").read_text(encoding="utf-8")
            digest = evidence.sha(source)
            programs = out / "checkpoints" / "checkpoint_1" / "programs"
            programs.mkdir(parents=True)
            for pid in ("a", "b"):
                (programs / f"{pid}.json").write_text(
                    __import__("json").dumps({
                        "id": pid,
                        "code": source,
                        "parent_id": None,
                        "metrics": {"combined_score": 0.1},
                    }),
                    encoding="utf-8",
                )
            evidence.atomic_json(out / "studio_manifest.json", {
                "schema": 1,
                "run_id": out.name,
                "benchmark_id": "sorting",
                "condition": "evolutionary",
                "status": "complete",
                "evaluator_sha256": evidence.file_sha(BENCH / "evaluator.py"),
            })
            details = evidence.detail(out, "sorting", BENCH / "evaluator.py", "complete", {}, None)
            index = details["content_evaluation_index"]
            self.assertIn(contracts.content_id(digest), index)
            self.assertEqual(len(index[contracts.content_id(digest)]), 2)
            eids = {c["evaluation_id"] for c in details["candidates"]}
            self.assertEqual(len(eids), 2)


if __name__ == "__main__":
    unittest.main()
