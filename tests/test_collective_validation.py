import copy
import unittest

from evostrategy.studio.collective_diversity import study
from evostrategy.studio.collective_validation import reference, verify_trial, SCHEDULES, CONDITIONS, run_protocol


class CollectiveValidationTests(unittest.TestCase):
    def test_independent_reference_and_mutations(self):
        for condition in CONDITIONS:
            actions=SCHEDULES["three_public_observations"]
            r=study(42,list(actions),condition)
            expected=reference(42,actions,condition)
            self.assertTrue(verify_trial(r,expected,42,condition,actions)["verified"])
            for mutate in (
                lambda a:a["frames"][2]["agents"].pop(),
                lambda a:a["frames"][2]["agents"][0].update(belief=999),
                lambda a:a["frames"][2].update(disagreement=999),
                lambda a:a["frames"].pop(),
            ):
                altered=copy.deepcopy(r)
                mutate(altered)
                self.assertFalse(verify_trial(altered,expected,42,condition,actions)["verified"])

    def test_fixed_protocol(self):
        result=run_protocol()
        self.assertTrue(result["all_verified"])
        self.assertEqual(result["expected_trials"],192)
        self.assertEqual(result["recorded_agent_states"],29952)
        self.assertLessEqual(result["maximum_abs_recomputation_error"],1e-10)
        self.assertEqual(len(result["summaries"]),6)
