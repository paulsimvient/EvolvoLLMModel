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
        frames_a = len(a.lab.frames)
        b.lab.reset(seed=99, population=8, max_steps=30)
        self.assertEqual(a.lab.step_index, step_a)
        self.assertEqual(len(a.lab.frames), frames_a)
        self.assertEqual(a.lab.seed, 11)
        self.assertEqual(b.lab.seed, 99)
        self.assertEqual(b.lab.step_index, 0)

    def test_advance_one_session_does_not_affect_another(self) -> None:
        a = self.store.create(seed=7, population=10, max_steps=50)
        b = self.store.create(seed=7, population=10, max_steps=50)
        # Identical config → identical starting particles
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

    def test_identical_configs_reproduce(self) -> None:
        a = self.store.create(seed=42, population=15, max_steps=40)
        b = self.store.create(seed=42, population=15, max_steps=40)
        a.lab.step(6)
        b.lab.step(6)
        pa = a.lab.state()["particles"]["features"]
        pb = b.lab.state()["particles"]["features"]
        for fa, fb in zip(pa, pb, strict=True):
            self.assertEqual(fa["geometry"]["coordinates"], fb["geometry"]["coordinates"])

    def test_playback_seek_does_not_mutate_recorded_frames(self) -> None:
        rec = self.store.create(seed=3, population=8, max_steps=30)
        rec.lab.step(6)
        n_frames = len(rec.lab.frames)
        snap = [
            f["particles"]["features"][0]["geometry"]["coordinates"]
            for f in rec.lab.frames
        ]
        restored = rec.lab.seek_frame(2)
        self.assertEqual(restored["mode"], "playback")
        self.assertEqual(len(rec.lab.frames), n_frames)
        snap_after = [
            f["particles"]["features"][0]["geometry"]["coordinates"]
            for f in rec.lab.frames
        ]
        self.assertEqual(snap, snap_after)
        # Inspector particle coords match sought frame
        mid = rec.lab.frames[2]
        detail = rec.lab.particle("tr-0000")
        assert detail is not None
        self.assertAlmostEqual(detail["lon"], mid["particles"]["features"][0]["geometry"]["coordinates"][0], places=9)
        self.assertAlmostEqual(detail["lat"], mid["particles"]["features"][0]["geometry"]["coordinates"][1], places=9)

    def test_advance_after_seek_truncates_divergent_future(self) -> None:
        rec = self.store.create(seed=5, population=6, max_steps=40)
        rec.lab.step(8)
        rec.lab.seek_frame(3)
        self.assertEqual(rec.lab.step_index, 3)
        rec.lab.step(1)
        self.assertEqual(rec.lab.step_index, 4)
        # Frames should be contiguous 0..4 (5 frames)
        self.assertEqual(len(rec.lab.frames), 5)
        indices = [f["step_index"] for f in rec.lab.frames]
        self.assertEqual(indices, [0, 1, 2, 3, 4])

    def test_bounded_session_storage(self) -> None:
        store = SessionStore(max_sessions=3)
        ids = []
        for i in range(5):
            rec = store.create(seed=i, population=4, max_steps=10)
            ids.append(rec.session_id)
        self.assertLessEqual(len(store.list_ids()), 3)


if __name__ == "__main__":
    unittest.main()
