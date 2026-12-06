"""Independent mathematical evidence persistence regression tests."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from evostrategy.studio import evolution_experiments as evo
from evostrategy.studio.evidence_integrity import ArtifactError, atomic_record, read_record, validate_population


class EvidenceIntegrityTests(unittest.TestCase):
    def test_atomic_exclusive_write_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            record = {"experiment_id": "one", "value": 1.0}
            sealed = atomic_record(root, "one", record)
            self.assertEqual(read_record(root, "one", "experiment_id"), sealed)
            with self.assertRaises(FileExistsError):
                atomic_record(root, "one", {"experiment_id": "one", "value": 2})
            self.assertEqual(read_record(root, "one", "experiment_id"), sealed)
            (root / "one.json").write_text(json.dumps({**sealed, "value": 3}))
            with self.assertRaises(ArtifactError):
                read_record(root, "one", "experiment_id")
            self.assertEqual(list(root.glob(".pending-*")), [])

    def test_exact_identity_containment_and_malformed(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(evo, "EVOLUTION_ARTIFACTS", Path(tmp)):
            atomic_record(Path(tmp), "example-id", {"experiment_id": "example-id"})
            self.assertIsNone(evo.load_experiment("example"))
            for identity in ("../outside", "/tmp/x", "a/b"):
                with self.assertRaises(ArtifactError):
                    evo.load_experiment(identity)
            (Path(tmp) / "bad.json").write_text("[]")
            with self.assertRaises(ArtifactError):
                evo.load_experiment("bad")

    def test_invalid_population(self):
        with self.assertRaises(ArtifactError):
            validate_population(np.zeros((2, 2)), np.zeros(1), evo.BOUNDS)
        with self.assertRaises(ArtifactError):
            validate_population(np.array([[float("nan"), 0]]), np.zeros(1), evo.BOUNDS)

    def test_recorded_provenance_and_timing(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(evo, "EVOLUTION_ARTIFACTS", Path(tmp)):
            rec = evo.run_and_record_scipy_evolution(seed=42, maxiter=3, popsize=5)
            stored = evo.load_experiment(rec["experiment_id"])
            self.assertEqual(rec["content_sha256"], stored["content_sha256"])
            self.assertEqual([g["callback_sequence"] for g in stored["generation_records"]], [1,2,3])
            self.assertIn("working_tree_clean", stored["provenance"])
            self.assertGreaterEqual(stored["timing"]["callback_recording_s"], 0)
            self.assertIn("persistence_elapsed_s_response_only", rec)
            self.assertEqual(stored["load_time_numerical_check"]["status"], "verified")

    def test_reject_resealed_numerically_inconsistent(self):
        """Content hash alone must not accept scientifically inconsistent evidence."""
        import copy
        from evostrategy.studio.evidence_integrity import atomic_record, content_hash

        with tempfile.TemporaryDirectory() as tmp, patch.object(evo, "EVOLUTION_ARTIFACTS", Path(tmp)):
            rec = evo.run_and_record_scipy_evolution(seed=7, maxiter=2, popsize=5)
            eid = rec["experiment_id"]
            path = Path(tmp) / f"{eid}.json"
            tampered = json.loads(path.read_text())
            # Corrupt a recorded objective while keeping schema markers, then reseal.
            gen0 = tampered["generation_records"][0]
            gen0["population"][0]["objective"] = float(gen0["population"][0]["objective"]) + 1.0
            if tampered.get("verification"):
                tampered["verification"]["status"] = "verified"
            sealed = {k: v for k, v in tampered.items() if k != "content_sha256"}
            sealed["content_sha256"] = content_hash(sealed)
            path.write_text(json.dumps(sealed, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
            with self.assertRaises(ArtifactError) as ctx:
                evo.load_experiment(eid)
            self.assertIn("numerical inconsistency", str(ctx.exception))

    def test_reject_missing_schema_on_population_record(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(evo, "EVOLUTION_ARTIFACTS", Path(tmp)):
            rec = evo.run_and_record_scipy_evolution(seed=3, maxiter=2, popsize=5)
            eid = rec["experiment_id"]
            path = Path(tmp) / f"{eid}.json"
            data = json.loads(path.read_text())
            data.pop("evidence_schema", None)
            data.pop("content_sha256", None)
            from evostrategy.studio.evidence_integrity import content_hash
            data["content_sha256"] = content_hash(data)
            path.write_text(json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
            with self.assertRaises(ArtifactError) as ctx:
                evo.load_experiment(eid)
            self.assertIn("legacy downgrade", str(ctx.exception))
