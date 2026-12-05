"""Independent simulation session isolation tests."""
from __future__ import annotations

import unittest

from evostrategy.studio.geo.sessions import SessionStore


class SessionIsolationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.store = SessionStore(max_sessions=8)

    def test_reset_one_session_does_not_affect_another(self) -> None:
        a = self.store.create(seed=11, population=12, max_steps=40)
        b = self.store.create(seed=22, population=12, max_steps=40)
        a.lab.step(5)
        step_a = a.lab.step_index
        n_obs_a = len(a.lab.observations)
        exp_a = a.lab.experiment_id
        b.lab.reset(seed=99, population=8, max_steps=30)
        self.assertEqual(a.lab.step_index, step_a)
        self.assertEqual(len(a.lab.observations), n_obs_a)
        self.assertEqual(a.lab.experiment_id, exp_a)
        self.assertEqual(a.lab.seed, 11)
        self.assertEqual(b.lab.seed, 99)
        self.assertEqual(b.lab.step_index, 0)
        self.assertNotEqual(a.lab.experiment_id, b.lab.experiment_id)

    def test_advance_one_session_does_not_affect_another(self) -> None:
        a = self.store.create(seed=7, population=10, max_steps=50)
        b = self.store.create(seed=7, population=10, max_steps=50)
        coords_b0 = [
            f["geometry"]["coordinates"]
            for f in b.lab.state()["particles"]["features"]
        ]
        a.lab.step(8)
        coords_b1 = [
            f["geometry"]["coordinates"]
            for f in b.lab.state()["particles"]["features"]
        ]
        self.assertEqual(coords_b0, coords_b1)
        self.assertEqual(b.lab.step_index, 0)
        self.assertEqual(a.lab.step_index, 8)

    def test_identical_configs_reproduce_positions(self) -> None:
        a = self.store.create(seed=42, population=15, max_steps=40)
        b = self.store.create(seed=42, population=15, max_steps=40)
        a.lab.step(6)
        b.lab.step(6)
        pa = a.lab.state()["particles"]["features"]
        pb = b.lab.state()["particles"]["features"]
        for fa, fb in zip(pa, pb, strict=True):
            self.assertEqual(fa["geometry"]["coordinates"], fb["geometry"]["coordinates"])
        self.assertNotEqual(a.lab.experiment_id, b.lab.experiment_id)

    def test_playback_seek_does_not_mutate_recorded_observations(self) -> None:
        rec = self.store.create(seed=3, population=8, max_steps=30)
        rec.lab.step(6)
        n_obs = len(rec.lab.observations)
        snap = rec.lab.recorded_observation_copy(2)
        assert snap is not None
        coords = [(o.lon, o.lat) for o in snap]
        restored = rec.lab.seek_frame(2)
        self.assertEqual(restored["mode"], "playback")
        self.assertEqual(len(rec.lab.observations), n_obs)
        after = rec.lab.recorded_observation_copy(2)
        assert after is not None
        self.assertEqual([(o.lon, o.lat) for o in after], coords)
        detail = rec.lab.particle("tr-0000")
        assert detail is not None
        self.assertAlmostEqual(detail["lon"], snap[0].lon, places=12)
        self.assertAlmostEqual(detail["lat"], snap[0].lat, places=12)

    def test_get_state_is_read_only(self) -> None:
        rec = self.store.create(seed=5, population=6, max_steps=40)
        rec.lab.play()
        step0 = rec.lab.step_index
        # state() must not advance even while playing
        rec.lab.state()
        rec.lab.state()
        self.assertEqual(rec.lab.step_index, step0)
        rec.lab.tick_if_playing()
        self.assertEqual(rec.lab.step_index, step0 + 1)

    def test_bounded_session_storage(self) -> None:
        store = SessionStore(max_sessions=3)
        for i in range(5):
            store.create(seed=i, population=4, max_steps=10)
        self.assertLessEqual(len(store.list_ids()), 3)


if __name__ == "__main__":
    unittest.main()
