"""Retention-boundary tests for absolute vs retained observation indices."""
from __future__ import annotations

import unittest

import evostrategy.studio.geo.maritime_lab as ml
from evostrategy.studio.geo.maritime_lab import MaritimeLab


class RetentionBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._orig = ml.MAX_RECORDED_STEPS
        ml.MAX_RECORDED_STEPS = 5

    def tearDown(self) -> None:
        ml.MAX_RECORDED_STEPS = self._orig

    def test_before_retention_boundary(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=1, population=3, max_steps=40)
        lab.step(3)  # absolute steps 0..3 retained; window len 4
        self.assertEqual(lab.retained_first_step, 0)
        self.assertEqual(len(lab.observations), 4)
        snap = lab.recorded_observation_copy(2)
        assert snap is not None
        self.assertEqual(snap[0].step_index, 2)
        live = lab.state()
        self.assertEqual(live["step_index"], 3)
        self.assertEqual(live["retained_first_step"], 0)
        self.assertIsNone(live.get("error"))

    def test_at_retention_boundary(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=2, population=2, max_steps=40)
        # MAX=5 ⇒ retain steps 0..4 after 4 advances (5 frames: 0,1,2,3,4)
        lab.step(4)
        self.assertEqual(len(lab.observations), 5)
        self.assertEqual(lab.retained_first_step, 0)
        self.assertEqual(lab.step_index, 4)
        self.assertIsNotNone(lab.recorded_observation_copy(0))
        self.assertIsNotNone(lab.recorded_observation_copy(4))

    def test_after_retention_eviction(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=3, population=2, max_steps=40)
        lab.step(7)  # absolute 0..7; retain last 5 ⇒ first_step=3, abs 3..7
        self.assertEqual(lab.step_index, 7)
        self.assertEqual(len(lab.observations), 5)
        self.assertEqual(lab.retained_first_step, 3)
        self.assertIsNone(lab.recorded_observation_copy(0))
        self.assertIsNone(lab.recorded_observation_copy(2))
        mid = lab.recorded_observation_copy(5)
        assert mid is not None
        self.assertEqual(mid[0].step_index, 5)
        live = lab.state()
        self.assertEqual(live["step_index"], 7)
        self.assertEqual(live["retained_first_step"], 3)
        # Live presentation must use absolute→list mapping, not list[abs_step].
        self.assertEqual(
            live["particles"]["features"][0]["properties"]["step_index"], 7
        )

    def test_seek_does_not_substitute_unavailable_frame(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=4, population=2, max_steps=40)
        lab.step(6)
        # Retained window indices are 0..4 only.
        unavailable = lab.seek_frame(99)
        self.assertEqual(unavailable.get("error"), "observation_unavailable")
        self.assertNotEqual(unavailable.get("mode"), "playback")
        # Absolute step that was evicted.
        gone = lab.seek_absolute_step(0)
        self.assertEqual(gone.get("error"), "observation_unavailable")
        # Valid retained-window seek.
        ok = lab.seek_frame(0)
        self.assertNotIn("error", ok)
        self.assertEqual(ok["mode"], "playback")
        self.assertEqual(ok["step_index"], lab.retained_first_step)
        detail = lab.particle("tr-0000")
        assert detail is not None
        self.assertEqual(detail["step_index"], lab.retained_first_step)

    def test_historical_cursor_cleared_when_evicted(self) -> None:
        lab = MaritimeLab()
        lab.reset(seed=5, population=2, max_steps=40)
        lab.step(2)
        lab.seek_frame(0)  # absolute step 0
        self.assertEqual(lab.view_index, 0)
        lab.clear_view()
        lab.step(6)  # evict early frames
        # Re-seek window 0 (now absolute retained_first_step), then force eviction
        # while viewing an index that will become negative.
        lab.seek_frame(0)
        viewed_abs = lab.state()["step_index"]
        # Advance enough to drop the viewed frame out of the window.
        while lab.retained_first_step <= viewed_abs:
            lab.step(1)
            if lab.view_index is None:
                break
        # Either cursor cleared or still valid; never points at wrong abs step silently.
        if lab.view_index is not None:
            self.assertGreaterEqual(lab.view_index, 0)
            self.assertEqual(
                lab.observations[lab.view_index][0].step_index,
                lab.state()["step_index"],
            )


if __name__ == "__main__":
    unittest.main()
