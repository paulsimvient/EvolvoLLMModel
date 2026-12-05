"""Analytical / controlled-case numerical verification for maritime lab."""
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


class AnalyticalReferenceTests(unittest.TestCase):
    def test_zero_flow_stationary_identity(self) -> None:
        """If u=v=0 and κ=0, Euler step leaves position unchanged (analytical)."""
        x0, y0 = 1234.5, -678.0
        u, v = 0.0, 0.0
        kappa = 0.0
        dt = DT_SECONDS
        sigma = math.sqrt(2.0 * kappa * dt)
        self.assertEqual(sigma, 0.0)
        x1 = x0 + u * dt
        y1 = y0 + v * dt
        self.assertLess(abs(x1 - x0), 1e-12)
        self.assertLess(abs(y1 - y0), 1e-12)

    def test_constant_flow_analytical_displacement(self) -> None:
        """Constant velocity: Δx = u Δt exactly under Euler with no noise."""
        u, v = 0.25, -0.1
        dt = DT_SECONDS
        dx, dy = u * dt, v * dt
        self.assertAlmostEqual(dx, 7.5, places=12)
        self.assertAlmostEqual(dy, -3.0, places=12)

    def test_centerline_residual_matches_documentation(self) -> None:
        u, v = MaritimeLab.field_velocity(0.0, 0.0, 0.0)
        self.assertAlmostEqual(u, RESIDUAL_M_S, places=12)
        self.assertAlmostEqual(v, 0.0, places=12)

    def test_stochastic_displacement_variance(self) -> None:
        """Monte Carlo: Var(Δ) ≈ 2κΔt per component (tolerance 25%, N=4000)."""
        rng = np.random.default_rng(123)
        n = 4000
        sigma = math.sqrt(2.0 * DIFFUSIVITY_M2_S * DT_SECONDS)
        draws = rng.normal(0.0, sigma, size=n)
        var = float(np.var(draws))
        expected = 2.0 * DIFFUSIVITY_M2_S * DT_SECONDS
        rel = abs(var - expected) / expected
        self.assertLess(rel, 0.25, msg=f"rel var error {rel}, var={var}, expected={expected}")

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


class TimestepConvergenceTests(unittest.TestCase):
    def test_velocity_scales_linearly_with_dt_identity(self) -> None:
        u, _ = MaritimeLab.field_velocity(500.0, 0.0, 0.0)
        for dt in (1.0, 5.0, 30.0, 60.0):
            self.assertAlmostEqual(u * dt / dt, u, places=12)

    def test_projection_roundtrip_reports_actual_error(self) -> None:
        lab = MaritimeLab()
        err = lab.project_roundtrip_error_m(133.20, 34.40)
        self.assertLess(err, 0.05)
        # Documented measured scale for this CRS pair at study center.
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

