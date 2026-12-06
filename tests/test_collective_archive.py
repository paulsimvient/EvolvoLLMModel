import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from evostrategy.studio import collective_archive as a
from evostrategy.studio.collective_validation import run_protocol
from evostrategy.studio.evidence_integrity import atomic_record, ArtifactError


class CollectiveArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report=run_protocol()

    def test_read_only_report_and_trial(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(a,"REPORTS",Path(tmp)):
            self.assertEqual(a.inventory()["items"],[])
            self.assertIsNone(a.load("validation-missing"))
            record=atomic_record(Path(tmp),"validation-test",{"report_id":"validation-test",**self.report})
            original=(Path(tmp)/"validation-test.json").read_bytes()
            with patch("evostrategy.studio.collective_validation.run_protocol",side_effect=AssertionError("must not run")),patch("evostrategy.studio.collective_diversity.study",side_effect=AssertionError("must not simulate")):
                loaded=a.load("validation-test")
                overview=a.overview(loaded)
                self.assertEqual(overview["verified_trials"],192)
                self.assertEqual(len(overview["trial_index"]),192)
                self.assertEqual(sum(len(s["counterexample_seeds"]) for s in overview["summaries"]),69)
                t=a.trial(loaded,"discussion_only","homogeneous",0)
                self.assertEqual(len(t["frames"]),13)
                self.assertIsNone(a.trial(loaded,"unknown","homogeneous",0))
                self.assertEqual(loaded["content_sha256"],record["content_sha256"])
            self.assertEqual(original,(Path(tmp)/"validation-test.json").read_bytes())

    def test_reject_malformed_resealed_report(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(a,"REPORTS",Path(tmp)):
            for mutate in (
                lambda r:r["trials"].pop(),
                lambda r:r["trials"][0]["frames"][1].update(disagreement=999),
                lambda r:r["summaries"][0]["final"]["group_absolute_error"].update(mean=999),
                lambda r:r["trials"][1].update(seed=r["trials"][0]["seed"],condition=r["trials"][0]["condition"]),
            ):
                r=copy.deepcopy(self.report)
                mutate(r)
                atomic_record(Path(tmp),"validation-test",{"report_id":"validation-test",**r},replace=True)
                with self.assertRaises(ArtifactError):
                    a.load("validation-test")

    def test_unsealed_and_traversal(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(a,"REPORTS",Path(tmp)):
            (Path(tmp)/"validation-bad.json").write_text('{"report_id":"validation-bad"}')
            with self.assertRaises(ArtifactError):
                a.load("validation-bad")
            with self.assertRaises(ArtifactError):
                a.load("../validation-bad")
