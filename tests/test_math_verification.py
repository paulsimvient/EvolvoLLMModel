import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evostrategy.studio import evolution_experiments as evo
from evostrategy.studio.math_verification import reference_grid, scalar_objective, verify_record


class MathVerificationTests(unittest.TestCase):
    def test_scalar_and_grid_reference(self):
        self.assertEqual(scalar_objective(0,0),0)
        a = reference_grid(21)
        self.assertEqual(a,reference_grid(21))
        self.assertEqual(a["evaluation_count"],441)
        self.assertFalse(a["global_optimum_proven"])

    def test_reference_campaign_observations(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(evo,"EVOLUTION_ARTIFACTS",Path(tmp)):
            r = evo.run_and_record_scipy_evolution(seed=42,maxiter=10,popsize=12)
            v = r["verification"]
            self.assertEqual(v["status"],"verified")
            self.assertEqual(v["generation_candidate_observations"],240)
            self.assertEqual(v["terminal_candidate_observations"],24)
            self.assertLess(v["max_abs_error"],1e-10)
            bad = copy.deepcopy(r)
            bad["generation_records"][0]["population"][0]["objective"] += 1
            self.assertEqual(verify_record(bad)["status"],"failed")
            missing = copy.deepcopy(r)
            missing["generation_records"][0]["native_iteration"] = None
            for c in missing["generation_records"][0]["population"]:
                c["native_iteration"] = None
            self.assertEqual(verify_record(missing)["status"],"partial")

    def test_reject_incomplete_and_wrong_derived_statistics(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(evo,"EVOLUTION_ARTIFACTS",Path(tmp)):
            r=evo.run_and_record_scipy_evolution(seed=42,maxiter=3,popsize=5)
            self.assertEqual(verify_record(r)["status"],"verified")
            for mutate in (
                lambda a:a["generation_records"][0]["population"].pop(),
                lambda a:a["generation_records"][0].update(population_dispersion=999),
                lambda a:a["generation_records"][0].update(median_objective=999),
                lambda a:a["generation_records"][0].update(nfev=1),
                lambda a:a.update(candidate_observation_count=1),
                lambda a:a["terminal_population"].pop(),
            ):
                bad=copy.deepcopy(r)
                mutate(bad)
                self.assertEqual(verify_record(bad)["status"],"failed")
