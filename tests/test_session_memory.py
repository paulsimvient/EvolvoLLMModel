"""Measured process memory for representative maritime session workloads."""
from __future__ import annotations

import resource
import unittest

from evostrategy.studio.geo.maritime_lab import MaritimeLab
from evostrategy.studio.geo.sessions import SessionStore


def _rss_bytes() -> int:
    usage = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    # macOS: bytes; Linux: kilobytes
    import sys

    if sys.platform == "darwin":
        return int(usage)
    return int(usage) * 1024


class SessionMemoryTests(unittest.TestCase):
    def test_rss_grows_during_session_advancement(self) -> None:
        """Measure max RSS before/after growing retained observations (not creation-only)."""
        baseline = _rss_bytes()
        store = SessionStore(max_sessions=4)
        rec = store.create(seed=1, population=80, max_steps=400)
        after_create = _rss_bytes()
        rec.lab.step(200)
        after_growth = _rss_bytes()
        stats = rec.lab.memory_stats()
        self.assertEqual(stats["recorded_steps"], 201)
        self.assertGreater(stats["approx_observation_payload_bytes"], 0)
        # Record measured values for the delivery report (platform-dependent).
        self.assertGreaterEqual(after_create, baseline)
        self.assertGreaterEqual(after_growth, after_create)
        print(
            "MEMORY_MEASUREMENT",
            {
                "platform_rss_baseline_bytes": baseline,
                "platform_rss_after_create_bytes": after_create,
                "platform_rss_after_200_steps_bytes": after_growth,
                "delta_growth_bytes": after_growth - after_create,
                "structural_observation_bytes": stats["approx_observation_payload_bytes"],
                "population": 80,
                "steps": 200,
            },
        )

    def test_budget_enforced_during_get_after_growth(self) -> None:
        store = SessionStore(max_sessions=8, max_total_obs_bytes=80_000)
        a = store.create(seed=1, population=40, max_steps=100)
        b = store.create(seed=2, population=40, max_steps=100)
        a.lab.step(30)
        b.lab.step(30)
        # Combined structural payload exceeds budget; accessing A protects A and
        # should evict older/other sessions during get().
        self.assertGreater(
            a.lab.memory_stats()["approx_observation_payload_bytes"]
            + b.lab.memory_stats()["approx_observation_payload_bytes"],
            store.max_total_obs_bytes,
        )
        store.get(a.session_id)
        ids = set(store.list_ids())
        self.assertIn(a.session_id, ids)
        self.assertNotIn(b.session_id, ids)


if __name__ == "__main__":
    unittest.main()
