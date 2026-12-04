"""Strategy registry + deterministic shared-policy replay."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evostrategy.registry.store import StrategyRegistry
from evostrategy.runtime.agents import (
    load_select_action_from_source,
    run_shared_policy_episode,
)
from evostrategy.viz.trajectory_html import render_episode_html

POLICY = '''
def select_action(observation, memory, available_actions, rng):
    import numpy as np
    memory = dict(memory or {})
    memory["steps"] = int(memory.get("steps", 0)) + 1
    obs = np.asarray(observation, dtype=np.float64).ravel()
    actions = list(available_actions)
    if obs.size >= 2:
        idx = int((abs(obs[0]) + abs(obs[1])) * 10) % len(actions)
    else:
        idx = 0
    return int(actions[idx]), memory
'''


def test_registry_accept_reject_rollback(tmp_path):
    reg = StrategyRegistry(tmp_path / "reg")
    a = reg.register_candidate(POLICY, notes="incumbent")
    reg.accept(a.strategy_id)
    assert reg.active().strategy_id == a.strategy_id

    worse = POLICY.replace("abs(obs[0]) + abs(obs[1])", "0")
    b = reg.register_candidate(worse, parent_id=a.strategy_id)
    reg.reject(b.strategy_id, notes="no improvement")
    assert reg._read()["strategies"][b.strategy_id]["status"] == "rejected"

    better_parent = POLICY
    c = reg.register_candidate(better_parent + "\n# v2\n", parent_id=a.strategy_id)
    reg.accept(c.strategy_id)
    assert reg.active().strategy_id == c.strategy_id
    rolled = reg.rollback()
    assert rolled.strategy_id == a.strategy_id
    assert reg.active().strategy_id == a.strategy_id


def test_deterministic_replay_and_viz(tmp_path):
    fn = load_select_action_from_source(POLICY)
    r1 = run_shared_policy_episode(
        select_action=fn, strategy_source=POLICY, seed=42, max_steps=10
    )
    fn2 = load_select_action_from_source(POLICY)
    r2 = run_shared_policy_episode(
        select_action=fn2, strategy_source=POLICY, seed=42, max_steps=10
    )
    assert r1.observations_sha256 == r2.observations_sha256
    assert r1.actions_sha256 == r2.actions_sha256
    assert r1.sum_reward == r2.sum_reward

    html = render_episode_html(
        {
            "seed": r1.seed,
            "steps": r1.steps,
            "sum_reward": r1.sum_reward,
            "strategy_sha256": r1.strategy_sha256,
            "observations_sha256": r1.observations_sha256,
            "actions_sha256": r1.actions_sha256,
            "env_name": r1.env_name,
            "observations": r1.observations,
            "actions": r1.actions,
        },
        tmp_path / "traj.html",
    )
    assert html.exists()
    text = html.read_text()
    assert "actual" in text.lower()
    assert r1.observations_sha256 in text
