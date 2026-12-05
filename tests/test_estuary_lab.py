"""Authoritative geospatial estuary lab tests (no browser)."""
from __future__ import annotations

import unittest

from evostrategy.studio.geo.estuary_lab import EstuaryLab, MODEL_ID


class EstuaryLabTests(unittest.TestCase):
    def test_reset_and_step_produce_geojson(self) -> None:
        lab = EstuaryLab()
        frame = lab.reset(seed=7, population=12, max_steps=40)
        self.assertEqual(frame["model_id"], MODEL_ID)
        self.assertFalse(frame["coupled_to_openevolve"])
        self.assertIn("SYNTHETIC", frame["environmental_data"])
        self.assertEqual(len(frame["particles"]["features"]), 12)
        stepped = lab.step(5)
        self.assertEqual(stepped["step_index"], 5)
        self.assertGreater(stepped["sim_time_s"], 0)
        p = lab.particle("p-0000")
        assert p is not None
        self.assertIsNone(p["source_code"])
        self.assertEqual(p["kind"], "geographic_particle")

    def test_seek_enters_playback_mode(self) -> None:
        lab = EstuaryLab()
        lab.reset(seed=1, population=5, max_steps=20)
        lab.step(3)
        frame = lab.seek_frame(1)
        self.assertEqual(frame["mode"], "playback")
        self.assertFalse(frame["playing"])
        self.assertEqual(frame["step_index"], 1)

    def test_particles_remain_inside_boundary_extent(self) -> None:
        lab = EstuaryLab()
        lab.reset(seed=3, population=30, max_steps=100)
        lab.step(50)
        for feat in lab.state()["particles"]["features"]:
            lon, lat = feat["geometry"]["coordinates"]
            self.assertTrue(-77.0 < lon < -75.5)
            self.assertTrue(36.5 < lat < 38.0)


if __name__ == "__main__":
    unittest.main()
