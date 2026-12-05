"""Numerical and simulation verification for the Kuroshima Channel lab."""
from __future__ import annotations

import math
import unittest

import numpy as np

from evostrategy.studio.geo.maritime_lab import (
    DIFFUSIVITY_M2_S,
    DT_SECONDS,
    MODEL_ID,
    RESIDUAL_M_S,
    STUDY_CENTER_LAT,
    STUDY_CENTER_LON,
    MaritimeLab,
)


class ProjectionTests(unittest.TestCase):
    def test_roundtrip_projection_error_below_tolerance(self) -> None:
        lab = MaritimeLab()
        samples = [
            (STUDY_CENTER_LON, STUDY_CENTER_LAT),
            (STUDY_CENTER_LON + 0.05, STUDY_CENTER_LAT + 0.03),
            (STUDY_CENTER_LON - 0.08, STUDY_CENTER_LAT - 0.04),
        ]
        for lon, lat in samples:
            err = lab.project_roundtrip_error_m(lon, lat)
            self.assertLess(err, 0.05, msg=f"roundtrip error {err} m at {lon},{lat}")


class FieldTests(unittest.TestCase):
    def test_field_is_finite_and_si(self) -> None:
        lab = MaritimeLab()
        for t in (0.0, 3600.0, 6 * 3600.0):
            for x in (-5000.0, 0.0, 5000.0):
                for y in (-3000.0, 0.0, 3000.0):
                    u, v = lab.field_velocity(x, y, t)
                    self.assertTrue(math.isfinite(u) and math.isfinite(v))
                    self.assertLess(abs(u), 2.0)
                    self.assertLess(abs(v), 1.0)

    def test_centerline_residual_matches_documented_value(self) -> None:
        u, v = MaritimeLab().field_velocity(0.0, 0.0, 0.0)
        self.assertAlmostEqual(u, RESIDUAL_M_S, places=6)
        self.assertAlmostEqual(v, -0.0, places=6)


class SimulationTests(unittest.TestCase):
    def test_deterministic_seed_reproduces_positions(self) -> None:
        a = MaritimeLab()
        b = MaritimeLab()
        a.reset(seed=99, population=20, max_steps=40)
        b.reset(seed=99, population=20, max_steps=40)
        a.step(10)
        b.step(10)
        pa = a.state()["particles"]["features"]
        pb = b.state()["particles"]["features"]
        self.assertEqual(len(pa), len(pb))
        for fa, fb in zip(pa, pb, strict=True):
            self.assertEqual(fa["geometry"]["coordinates"], fb["geometry"]["coordinates"])

    def test_persistent_entity_identity(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=1, population=5, max_steps=20)
        ids0 = [f["properties"]["particle_id"] for f in lab.state()["particles"]["features"]]
        lab.step(7)
        ids1 = [f["properties"]["particle_id"] for f in lab.state()["particles"]["features"]]
        self.assertEqual(ids0, ids1)
        self.assertTrue(all(i.startswith("tr-") for i in ids0))

    def test_seek_replay_is_read_only_view(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=2, population=8, max_steps=30)
        lab.step(5)
        live_step = lab.step_index
        mid = lab.observations[2]
        restored = lab.seek_frame(2)
        self.assertEqual(restored["mode"], "playback")
        self.assertEqual(restored["step_index"], 2)
        self.assertEqual(lab.step_index, live_step)
        self.assertEqual(
            restored["particles"]["features"][0]["geometry"]["coordinates"],
            [mid[0].lon, mid[0].lat],
        )

    def test_no_source_code_on_particles(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=3, population=3, max_steps=10)
        detail = lab.particle("tr-0000")
        assert detail is not None
        self.assertIsNone(detail["source_code"])
        self.assertEqual(detail["model_id"], MODEL_ID)
        self.assertIn("SYNTHETIC", detail["note"])
        self.assertIn("diffusion_scale_1d_m", detail)

    def test_diffusivity_parameter_positive(self) -> None:
        self.assertGreater(DIFFUSIVITY_M2_S, 0.0)
        self.assertEqual(DT_SECONDS, 30.0)


class FrameIntegrityTests(unittest.TestCase):
    def test_frame_geojson_valid_and_finite(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=5, population=15, max_steps=25)
        lab.step(3)
        frame = lab.state()
        self.assertFalse(frame["coupled_to_openevolve"])
        self.assertIn("SYNTHETIC", frame["environmental_data"])
        self.assertEqual(frame["evidence"], "immutable_particle_observations")
        for feat in frame["particles"]["features"]:
            lon, lat = feat["geometry"]["coordinates"]
            self.assertTrue(math.isfinite(lon) and math.isfinite(lat))
            self.assertTrue(132.5 < lon < 134.0)
            self.assertTrue(33.8 < lat < 35.0)
        speeds = [float(f["properties"]["speed"]) for f in frame["field"]["features"]]
        self.assertTrue(np.all(np.isfinite(speeds)))


if __name__ == "__main__":
    unittest.main()
