"""Scientific Blue/Red environmental prediction competition tests."""
from __future__ import annotations

import unittest

from evostrategy.studio.geo.competition import (
    BluePersistencePredictor,
    RedHarmonicPredictor,
    run_competition,
    sample_observations,
    score_predictions,
)
from evostrategy.studio.geo.maritime_lab import MaritimeLab


class CompetitionTests(unittest.TestCase):
    def test_both_teams_receive_equivalent_observations(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=1, population=10, max_steps=20)
        samples = sample_observations(lab, n=16, seed=0)
        blue, _ = BluePersistencePredictor().predict(samples, lab.sim_time_s + 1800)
        red, meta = RedHarmonicPredictor().predict(samples, lab.sim_time_s + 1800)
        self.assertEqual(len(blue), len(samples))
        self.assertEqual(len(red), len(samples))
        self.assertFalse(meta["identifiable"])
        self.assertEqual(meta["design_rank"], 1)

    def test_underdetermined_fit_not_ranked_as_validated(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=2, population=10, max_steps=20)
        result = run_competition(lab, n_obs=20, forecast_horizon_s=1800.0, obs_seed=7)
        red = next(t for t in result["teams"] if t["team"] == "red")
        self.assertTrue(red["complete"])
        self.assertFalse(red["scientifically_interpretable"])
        self.assertEqual(red["fit"]["fit_status"], "underdetermined")
        # Ranking excludes non-interpretable scores.
        self.assertTrue(
            all(r.get("scientifically_interpretable") for r in result["ranking"])
        )
        self.assertNotIn("red", [r["team"] for r in result["ranking"]])
        # Only Blue remains interpretable → incomplete comparison.
        self.assertEqual(result["comparison_status"], "incomplete")
        self.assertIn("incomplete", result["comparison_note"].lower())

    def test_scores_include_required_metrics(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=2, population=10, max_steps=20)
        result = run_competition(lab, n_obs=20, forecast_horizon_s=1800.0, obs_seed=7)
        self.assertFalse(result["coupled_to_entity_control"])
        self.assertIn("observation_frame_index", result)
        self.assertIn("competition_id", result)
        self.assertEqual(len(result["teams"]), 2)
        for team in result["teams"]:
            self.assertTrue(team["complete"])
            self.assertIsInstance(team["mae"], float)
            self.assertIsInstance(team["rmse"], float)
            self.assertIn("scientifically_interpretable", team)

    def test_incomplete_score_when_identities_mismatch(self) -> None:
        scored = score_predictions(
            [{"sample_id": "a", "u_true": 1.0, "v_true": 0.0}],
            [{"sample_id": "b", "u_pred": 1.0, "v_pred": 0.0}],
            wall_time_s=0.01,
            model_id="x",
            team="blue",
            fit_meta={"identifiable": True},
        )
        self.assertFalse(scored["complete"])
        self.assertIsNone(scored["mae"])

    def test_models_do_not_mutate_lab_clock(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=4, population=8, max_steps=20)
        lab.step(3)
        t0 = lab.sim_time_s
        step0 = lab.step_index
        run_competition(lab, n_obs=12, forecast_horizon_s=900.0, obs_seed=1)
        self.assertEqual(lab.sim_time_s, t0)
        self.assertEqual(lab.step_index, step0)

    def test_atomic_observation_frame_identity(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=8, population=8, max_steps=20)
        lab.step(2)
        result = run_competition(lab, n_obs=16, forecast_horizon_s=3600.0, obs_seed=3)
        self.assertEqual(result["observation_frame_index"], 2)
        self.assertEqual(result["experiment_id"], lab.experiment_id)
        for feat in result["observations"]["features"]:
            self.assertEqual(feat["properties"]["observation_frame_index"], 2)

    def test_temporal_error_series_present(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=8, population=8, max_steps=20)
        result = run_competition(lab, n_obs=16, forecast_horizon_s=3600.0, obs_seed=3)
        series = result.get("error_timeline")
        self.assertIsInstance(series, list)
        self.assertGreaterEqual(len(series), 2)

    def test_reproducible_competition_scores(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=9, population=8, max_steps=20)
        a = run_competition(lab, n_obs=18, forecast_horizon_s=1200.0, obs_seed=5)
        b = run_competition(lab, n_obs=18, forecast_horizon_s=1200.0, obs_seed=5)
        for ta, tb in zip(a["teams"], b["teams"], strict=True):
            self.assertEqual(ta["team"], tb["team"])
            self.assertAlmostEqual(ta["mae"], tb["mae"], places=12)
            self.assertAlmostEqual(ta["rmse"], tb["rmse"], places=12)


if __name__ == "__main__":
    unittest.main()
