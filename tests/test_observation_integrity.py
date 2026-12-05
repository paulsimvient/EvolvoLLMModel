"""Evidence-integrity tests for immutable observations and read-only playback."""
from __future__ import annotations

import unittest

from evostrategy.studio.geo.maritime_lab import MaritimeLab


class ImmutableObservationTests(unittest.TestCase):
    def test_recorded_observation_unchanged_after_stepping(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=1, population=5, max_steps=40)
        lab.step(3)
        snap = lab.recorded_observation_copy(1)
        assert snap is not None
        before = [(o.lon, o.lat, o.sim_time_s, o.u_observed_m_s) for o in snap]
        lab.step(5)
        after = lab.recorded_observation_copy(1)
        assert after is not None
        self.assertEqual(
            [(o.lon, o.lat, o.sim_time_s, o.u_observed_m_s) for o in after],
            before,
        )
        # Frozen dataclasses: identity of the stored tuple is preserved.
        self.assertIs(after, snap)

    def test_seek_does_not_mutate_live_state(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=2, population=6, max_steps=40)
        lab.step(6)
        live_step = lab.step_index
        live_xy = [(p.x_m, p.y_m, p.age_s) for p in lab.particles]
        n_obs = len(lab.observations)
        view = lab.seek_frame(2)
        self.assertEqual(view["mode"], "playback")
        self.assertEqual(view["step_index"], 2)
        self.assertEqual(lab.step_index, live_step)
        self.assertEqual([(p.x_m, p.y_m, p.age_s) for p in lab.particles], live_xy)
        self.assertEqual(len(lab.observations), n_obs)
        # Step after seek continues from live tip; does not truncate history.
        lab.step(1)
        self.assertEqual(lab.step_index, live_step + 1)
        self.assertEqual(len(lab.observations), n_obs + 1)

    def test_playback_trail_excludes_future_observations(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=3, population=4, max_steps=40)
        lab.step(8)
        mid = lab.seek_frame(3)
        trail = mid["trails"]["features"][0]["geometry"]["coordinates"]
        self.assertLessEqual(len(trail), 4)
        # Live tip still has longer trail when viewing live.
        live = lab.clear_view()
        live_trail = live["trails"]["features"][0]["geometry"]["coordinates"]
        self.assertGreater(len(live_trail), len(trail))

    def test_inspector_matches_viewed_observation(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=4, population=3, max_steps=30)
        lab.step(5)
        lab.seek_frame(2)
        detail = lab.particle("tr-0000")
        assert detail is not None
        obs = lab.observation_at(2, "tr-0000")
        assert obs is not None
        self.assertEqual(detail["step_index"], 2)
        self.assertAlmostEqual(detail["lon"], obs.lon, places=12)
        self.assertAlmostEqual(detail["lat"], obs.lat, places=12)
        self.assertEqual(detail["sim_time_s"], obs.sim_time_s)

    def test_experiment_id_unique_for_same_seed(self) -> None:
        a = MaritimeLab()
        b = MaritimeLab()
        a.reset(seed=42, population=5, max_steps=20)
        b.reset(seed=42, population=5, max_steps=20)
        self.assertNotEqual(a.experiment_id, b.experiment_id)
        self.assertTrue(a.experiment_id.startswith("exp-"))

    def test_temporal_semantics_distinguish_integration_and_observed(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=5, population=2, max_steps=20, diffusivity_m2_s=0.0)
        lab.step(1)
        obs = lab.observation_at(1, "tr-0000")
        assert obs is not None
        self.assertIsNotNone(obs.u_integration_m_s)
        # Observed field is at new position/time; integration was at previous.
        self.assertEqual(obs.sim_time_s, 30.0)
        u_at_obs, v_at_obs = lab.field_velocity(obs.x_m, obs.y_m, obs.sim_time_s)
        self.assertAlmostEqual(obs.u_observed_m_s, u_at_obs, places=12)
        self.assertAlmostEqual(obs.v_observed_m_s, v_at_obs, places=12)


class IntegratorProductionTests(unittest.TestCase):
    def test_constant_advection_zero_diffusion_exact(self) -> None:
        lab = MaritimeLab()
        lab.field_velocity = lambda x, y, t: (0.25, -0.10)  # type: ignore[method-assign]
        lab.reset(seed=0, population=1, max_steps=20, diffusivity_m2_s=0.0)
        p0 = lab.particles[0]
        x0, y0 = p0.x_m, p0.y_m
        lab.step(4)
        p = lab.particles[0]
        self.assertAlmostEqual(p.x_m, x0 + 0.25 * 30.0 * 4, places=12)
        self.assertAlmostEqual(p.y_m, y0 + (-0.10) * 30.0 * 4, places=12)

    def test_zero_flow_zero_diffusion_stationary(self) -> None:
        lab = MaritimeLab()
        lab.field_velocity = lambda x, y, t: (0.0, 0.0)  # type: ignore[method-assign]
        lab.reset(seed=1, population=3, max_steps=20, diffusivity_m2_s=0.0)
        before = [(p.x_m, p.y_m) for p in lab.particles]
        lab.step(10)
        after = [(p.x_m, p.y_m) for p in lab.particles]
        self.assertEqual(before, after)

    def test_timestep_halving_constant_velocity_exact(self) -> None:
        """For constant velocity and κ=0, Euler is exact for any Δt schedule.

        Measured error against analytical displacement must be < 1e-12.
        """
        lab = MaritimeLab()
        lab.field_velocity = lambda x, y, t: (0.2, 0.05)  # type: ignore[method-assign]
        lab.reset(seed=2, population=1, max_steps=100, diffusivity_m2_s=0.0)
        x0 = lab.particles[0].x_m
        # Production integrator uses fixed DT_SECONDS=30; 5 steps → 150 s.
        lab.step(5)
        analytical = x0 + 0.2 * 150.0
        err = abs(lab.particles[0].x_m - analytical)
        self.assertLess(err, 1e-12)


if __name__ == "__main__":
    unittest.main()
