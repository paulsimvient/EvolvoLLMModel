"""Representation structure protocol regressions (Increment 14)."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evostrategy.studio import representation_experiment as rep
from evostrategy.studio.evidence_integrity import ArtifactError, content_hash


class RepresentationExperimentTests(unittest.TestCase):
    def test_structure_beats_linear_under_matched_params(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(rep, "ARCHIVE", Path(tmp)):
            record = rep.run_and_record()
            self.assertEqual(record["protocol_id"], rep.PROTOCOL_ID)
            self.assertEqual(record["verification"]["status"], "verified")
            a, b = record["fits"]
            self.assertEqual(a["parameter_count"], 2)
            self.assertEqual(b["parameter_count"], 2)
            self.assertLess(b["train_rmse"], a["train_rmse"])
            self.assertLess(b["held_out_rmse"], a["held_out_rmse"])
            # Regression expectations for the documented grid (not runtime hard-codes in API).
            self.assertAlmostEqual(a["train_rmse"], 1.6733200530681511, places=10)
            self.assertAlmostEqual(a["held_out_rmse"], 1.25, places=10)
            self.assertAlmostEqual(b["train_rmse"], 0.0, places=10)
            self.assertAlmostEqual(b["held_out_rmse"], 0.0, places=10)
            loaded = rep.load_experiment(record["experiment_id"])
            self.assertEqual(loaded["load_time_numerical_check"]["status"], "verified")
            graph = rep.evidence_graph(record["experiment_id"])
            self.assertFalse(graph["refit_performed"])
            self.assertTrue(any(e["rel"] == "verifies" for e in graph["edges"]))
            self.assertTrue(any(u["rel"] == "evolved_from" for u in graph["unavailable"]))

    def test_reject_resealed_inconsistent(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(rep, "ARCHIVE", Path(tmp)):
            record = rep.run_and_record()
            eid = record["experiment_id"]
            path = Path(tmp) / f"{eid}.json"
            bad = json.loads(path.read_text())
            bad["fits"][0]["train_rmse"] = 0.0
            bad.pop("content_sha256", None)
            bad["content_sha256"] = content_hash(bad)
            path.write_text(json.dumps(bad, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
            with self.assertRaises(ArtifactError):
                rep.load_experiment(eid)

    def test_reference_independent_of_numpy_path(self):
        xs = list(rep.TRAIN_X)
        ys = [rep.truth(x) for x in xs]
        for rid in ("A", "B"):
            prod = rep.fit_numpy(rid, xs, ys)
            ref = rep.fit_reference(rid, xs, ys)
            self.assertAlmostEqual(prod["a"], ref["a"], places=12)
            self.assertAlmostEqual(prod["b"], ref["b"], places=12)
            self.assertAlmostEqual(prod["train_rmse"], ref["train_rmse"], places=12)


if __name__ == "__main__":
    unittest.main()
