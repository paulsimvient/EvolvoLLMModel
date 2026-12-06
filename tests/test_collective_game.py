import unittest
from evostrategy.studio.collective_game import simulate

class CollectiveGameTests(unittest.TestCase):
    def test_deterministic_prefix(self):
        a = simulate(42, ["discuss","reveal"])
        b = simulate(42, ["discuss","reveal","discuss"])
        self.assertEqual(a["frames"], b["frames"][:3])
        self.assertEqual(a, simulate(42, ["discuss","reveal"]))
    def test_synchronous_rules(self):
        r = simulate(12, ["discuss","reveal"])
        first, second, third = r["frames"]
        for i, a in enumerate(second["agents"]):
            p=first["agents"][i]
            self.assertAlmostEqual(a["belief"], .5*p["belief"]+.35*a["neighbor_mean_before_round"]+.15*p["private_observation"])
        for i, a in enumerate(third["agents"]):
            p=second["agents"][i]
            self.assertAlmostEqual(a["belief"], .3*p["belief"]+.2*a["neighbor_mean_before_round"]+.15*p["private_observation"]+.35*third["public_clue"])
        self.assertEqual([f["clues_remaining"] for f in r["frames"]], [3,3,2])
    def test_bounds_and_budget(self):
        for actions in (["reveal"]*4,["discuss"]*13,["invalid"]):
            with self.assertRaises(ValueError): simulate(42,actions)
        r=simulate(42,["discuss"]*12)
        self.assertTrue(r["complete"])
        self.assertFalse(r["coupled_to_openevolve"])
        self.assertTrue(all(0<=a["belief"]<=100 for f in r["frames"] for a in f["agents"]))
    def test_metrics(self):
        r=simulate(42,["discuss"])
        for f in r["frames"]:
            self.assertAlmostEqual(f["mean_absolute_error"],sum(abs(a["belief"]-r["truth"]) for a in f["agents"])/12)
