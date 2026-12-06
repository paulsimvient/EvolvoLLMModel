import copy
import tempfile
import unittest
from pathlib import Path
from evostrategy.studio.sensing_benchmark import run_protocol,verify,record_protocol
from evostrategy.studio.evidence_integrity import read_record


class SensingBenchmarkTests(unittest.TestCase):
    def test_fixed_protocol_and_theory(self):
        r=run_protocol()
        self.assertEqual(len(r["trials"]),64)
        self.assertEqual(sum(s["sensor_readings"] for s in r["summaries"]),8192)
        self.assertTrue(r["verification"]["verified"])
        self.assertLessEqual(r["verification"]["max_abs_discrepancy"],1e-10)
        self.assertAlmostEqual(r["conditions"][0]["theoretical_mean_rmse_c"]**2,1/8)
        self.assertAlmostEqual(r["conditions"][1]["theoretical_mean_rmse_c"]**2,.75+.25/8)
        self.assertEqual(r,run_protocol())

    def test_corrupt_or_missing_observation_rejected(self):
        original=run_protocol()
        for change in (
            lambda r:r["trials"].pop(),
            lambda r:r["trials"][0]["frames"][0]["readings_c"].pop(),
            lambda r:r["trials"][0]["frames"][0]["readings_c"].__setitem__(0,0.),
            lambda r:r["summaries"][0].update(mean_rmse_c=0.),
            lambda r:r["conditions"][1].update(nominal_pairwise_correlation=0.),
        ):
            r=copy.deepcopy(original)
            change(r)
            self.assertFalse(verify(r)["verified"])

    def test_sealed_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            r=record_protocol(Path(tmp))
            loaded=read_record(Path(tmp),r["report_id"],"report_id")
            self.assertEqual(r,loaded)
            self.assertTrue(verify(loaded)["verified"])
