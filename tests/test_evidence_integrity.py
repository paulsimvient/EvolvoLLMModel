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
