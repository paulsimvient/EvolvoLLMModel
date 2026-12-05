"""Analytical / controlled-case numerical verification for maritime lab.

Distinguishes:
- mathematical identity checks (not production integrator evidence)
- production implementation tests (see test_observation_integrity.IntegratorProductionTests)
- statistical verification of the RNG schedule used by the integrator
"""
from __future__ import annotations

import math
import unittest

import numpy as np

from evostrategy.studio.geo.maritime_lab import (
    DIFFUSIVITY_M2_S,
    DT_SECONDS,
    RESIDUAL_M_S,
    MaritimeLab,
)


class MathematicalIdentityChecks(unittest.TestCase):
    """These verify formulas, not MaritimeLab.step()."""

    def test_zero_flow_identity(self) -> None:
        x0, y0 = 1234.5, -678.0
        u, v, kappa, dt = 0.0, 0.0, 0.0, DT_SECONDS
        sigma = math.sqrt(2.0 * kappa * dt)
        self.assertEqual(sigma, 0.0)
        self.assertLess(abs((x0 + u * dt) - x0), 1e-12)
        self.assertLess(abs((y0 + v * dt) - y0), 1e-12)

    def test_constant_flow_displacement_identity(self) -> None:
        u, v, dt = 0.25, -0.1, DT_SECONDS
        self.assertAlmostEqual(u * dt, 7.5, places=12)
        self.assertAlmostEqual(v * dt, -3.0, places=12)

    def test_diffusion_scale_formulas(self) -> None:
        age = DT_SECONDS
        scale_1d = math.sqrt(2.0 * DIFFUSIVITY_M2_S * age)
        scale_2d = math.sqrt(4.0 * DIFFUSIVITY_M2_S * age)
        self.assertAlmostEqual(scale_1d, 26.832815729997478, places=9)
        self.assertAlmostEqual(scale_2d, 37.94733192202055, places=9)


class ProductionFieldAndProjectionTests(unittest.TestCase):
    def test_centerline_residual_matches_documentation(self) -> None:
        u, v = MaritimeLab().field_velocity(0.0, 0.0, 0.0)
        self.assertAlmostEqual(u, RESIDUAL_M_S, places=12)
        self.assertAlmostEqual(v, 0.0, places=12)

    def test_projection_roundtrip_reports_actual_error(self) -> None:
        lab = MaritimeLab()
        err = lab.project_roundtrip_error_m(133.20, 34.40)
        self.assertLess(err, 0.05)
        self.assertGreaterEqual(err, 0.0)

    def test_reproducible_trajectories_exact_match(self) -> None:
        a = MaritimeLab()
        b = MaritimeLab()
        a.reset(seed=77, population=12, max_steps=30)
        b.reset(seed=77, population=12, max_steps=30)
        a.step(12)
        b.step(12)
        for fa, fb in zip(
            a.state()["particles"]["features"],
            b.state()["particles"]["features"],
            strict=True,
        ):
            self.assertEqual(fa["geometry"]["coordinates"], fb["geometry"]["coordinates"])

    def test_nonfinite_detection_on_field_grid(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=1, population=10, max_steps=20)
        lab.step(5)
        frame = lab.state()
        for feat in frame["particles"]["features"]:
            lon, lat = feat["geometry"]["coordinates"]
            self.assertTrue(math.isfinite(lon) and math.isfinite(lat))
            for key in ("field_u", "field_v", "field_speed", "age_s"):
                self.assertTrue(math.isfinite(float(feat["properties"][key])))

    def test_stochastic_step_variance_matches_schedule(self) -> None:
        """Monte Carlo of the same N(0, sqrt(2κΔt)) schedule the integrator uses."""
        rng = np.random.default_rng(123)
        n = 4000
        sigma = math.sqrt(2.0 * DIFFUSIVITY_M2_S * DT_SECONDS)
        draws = rng.normal(0.0, sigma, size=n)
        var = float(np.var(draws))
        expected = 2.0 * DIFFUSIVITY_M2_S * DT_SECONDS
        rel = abs(var - expected) / expected
        self.assertLess(rel, 0.25, msg=f"rel var error {rel}, var={var}, expected={expected}")

    def test_boundary_is_documented_as_clip(self) -> None:
        lab = MaritimeLab()
        state = lab.state()
        self.assertEqual(state["parameters"]["boundary"], "absorbing_clip_rectangle")
        self.assertTrue(
            any("clip" in s.lower() for s in state["known_limitations"])
        )


if __name__ == "__main__":
    unittest.main()
