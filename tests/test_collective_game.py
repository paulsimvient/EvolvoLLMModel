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


class CollectiveDiversityTests(unittest.TestCase):
    def test_control_matches_v1(self):
        from evostrategy.studio.collective_diversity import study
        for seed in (0,42,77):
            actions=["discuss","reveal","discuss","reveal","discuss"]
            a=simulate(seed,actions)
            b=study(seed,actions,"homogeneous")
            for f,g in zip(a["frames"],b["frames"]):
                for x,y in zip(f["agents"],g["agents"]):
                    self.assertAlmostEqual(x["belief"],y["belief"],places=12)

    def test_matched_observations_and_crossed_quality(self):
        from evostrategy.studio.collective_diversity import study
        actions=["reveal","discuss"]
        a,b,c=[study(42,actions,k) for k in ("homogeneous","diverse_rules","diverse_quality")]
        self.assertEqual(a["truth"],c["truth"])
        self.assertEqual(a["frames"][1]["public_clue"],c["frames"][1]["public_clue"])
        self.assertEqual([x["private_observation"] for x in a["frames"][0]["agents"]],[x["private_observation"] for x in b["frames"][0]["agents"]])
        for model in ("balanced","private_anchor","evidence_memory"):
            self.assertEqual(sorted(x["private_noise_sigma"] for x in c["frames"][0]["agents"] if x["model"]==model),[12.,12.,24.,24.])

    def test_recorded_update_explanation_and_memory(self):
        from evostrategy.studio.collective_diversity import study
        r=study(42,["reveal","discuss","reveal","discuss"],"diverse_rules")
        for f in r["frames"][1:]:
            for a in f["agents"]:
                terms=a["update"]["terms"]
                self.assertAlmostEqual(sum(t["weight"] for t in terms),1)
                self.assertAlmostEqual(sum(t["contribution"] for t in terms),a["belief"])
                for t in terms:
                    self.assertAlmostEqual(t["contribution"],t["weight"]*t["value"] if t["value"] is not None else 0)
                self.assertTrue(0<=a["belief"]<=100)
        a=r["frames"][4]["agents"][2]
        self.assertEqual(a["update"]["public_input_source"],"mean_of_received_public_clues")
        self.assertEqual(len(a["public_observation_history"]),2)
        self.assertAlmostEqual(a["update"]["terms"][-1]["value"],sum(a["public_observation_history"])/2)
        self.assertEqual(r["frames"],study(42,["reveal","discuss","reveal","discuss","discuss"],"diverse_rules")["frames"][:5])

    def test_matched_comparison_readonly(self):
        from evostrategy.studio.collective_diversity import compare,study
        actions=["discuss","reveal"]
        r=compare(42,actions)
        self.assertEqual(len(r["conditions"]),3)
        for c in r["conditions"]:
            actual=study(42,actions,c["condition"])["frames"][-1]
            self.assertEqual(c["frames"][-1]["mean_absolute_error"],actual["mean_absolute_error"])
        self.assertEqual(r,compare(42,actions))

    def test_diverse_conditions_skip_duplicate_v1_simulate(self):
        """ARCH: non-homogeneous study must not re-execute the full v1 simulator."""
        from unittest.mock import patch
        from evostrategy.studio.collective_diversity import study
        actions = ["discuss", "reveal"]
        with patch("evostrategy.studio.collective_diversity.simulate") as sim:
            study(5, actions, "diverse_rules")
            sim.assert_not_called()
        with patch("evostrategy.studio.collective_diversity.simulate") as sim:
            study(5, actions, "diverse_quality")
            sim.assert_not_called()
        with patch("evostrategy.studio.collective_diversity.simulate") as sim:
            study(5, actions, "homogeneous")
            sim.assert_called_once()
