"""Strategy registry + deterministic shared-policy replay."""

from __future__ import annotations

import sys
import inspect
import pytest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evostrategy.registry.store import StrategyRegistry
from evostrategy.runtime.agents import (
    load_select_action_from_source,
    run_shared_policy_episode,
)
from evostrategy.viz.trajectory_html import render_episode_html

def select_action(observation, memory, available_actions, rng):
    memory = dict(memory or {})
    memory["steps"] = int(memory.get("steps", 0)) + 1
    return int(available_actions[0]), memory


POLICY = inspect.getsource(select_action)



def test_registry_accept_reject_rollback(tmp_path):
    reg = StrategyRegistry(tmp_path / "reg")
    a = reg.register_candidate(POLICY, notes="incumbent", trusted_fixture=True)
    reg.accept(a.strategy_id)
    assert reg.active().strategy_id == a.strategy_id

    worse = POLICY + "\n# untrusted fixture marker\n"
    b = reg.register_candidate(worse, parent_id=a.strategy_id)
    reg.reject(b.strategy_id, notes="no improvement")
    assert reg._read()["strategies"][b.strategy_id]["status"] == "rejected"

    better_parent = POLICY
    c = reg.register_candidate(better_parent + "\n# v2\n", parent_id=a.strategy_id, trusted_fixture=True)
    reg.accept(c.strategy_id)
    assert reg.active().strategy_id == c.strategy_id
    rolled = reg.rollback()
    assert rolled.strategy_id == a.strategy_id
    assert reg.active().strategy_id == a.strategy_id


def test_deterministic_replay_and_viz(tmp_path):
    fn = select_action
    r1 = run_shared_policy_episode(
        select_action=fn, strategy_source=POLICY, seed=42, max_steps=10
    )
    fn2 = select_action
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


def test_host_loader_rejects_unreviewed_source():
    with pytest.raises(PermissionError):
        load_select_action_from_source(POLICY)
    with pytest.raises(PermissionError):
        load_select_action_from_source(POLICY, trusted_fixture=True)


def test_registry_blocks_untrusted_activation_and_rollback(tmp_path):
    reg = StrategyRegistry(tmp_path / "reg")
    fixture = reg.register_candidate(POLICY, trusted_fixture=True)
    reg.accept(fixture.strategy_id)
    untrusted = reg.register_candidate(POLICY + "\n# untrusted\n", parent_id=fixture.strategy_id)
    with pytest.raises(PermissionError):
        reg.accept(untrusted.strategy_id)
    with pytest.raises(PermissionError):
        reg.rollback(untrusted.strategy_id)
    reg.reject(untrusted.strategy_id)
    with pytest.raises(PermissionError):
        reg.rollback(untrusted.strategy_id)
    assert reg.active().strategy_id == fixture.strategy_id


def test_registry_duplicate_and_integrity(tmp_path):
    reg = StrategyRegistry(tmp_path / "reg")
    first = reg.register_candidate(POLICY, trusted_fixture=True)
    reg.accept(first.strategy_id)
    assert reg.register_candidate(POLICY).status == "accepted"
    assert reg.active().strategy_id == first.strategy_id
    with pytest.raises(ValueError):
        reg.reject(first.strategy_id)
    path = reg.root / "sources" / (first.strategy_id + ".py")
    path.write_text("tampered")
    with pytest.raises(ValueError, match="hash mismatch"):
        reg.get_source(first.strategy_id)


def test_historical_active_record_is_not_implicitly_trusted(tmp_path):
    reg = StrategyRegistry(tmp_path / "reg")
    fixture = reg.register_candidate(POLICY, trusted_fixture=True)
    reg.accept(fixture.strategy_id)
    data = reg._read()
    del data["strategies"][fixture.strategy_id]["trusted_fixture"]
    reg._write(data)
    with pytest.raises(PermissionError):
        reg.active()


def test_unknown_parent_is_rejected(tmp_path):
    reg = StrategyRegistry(tmp_path / "reg")
    with pytest.raises(ValueError, match="Unknown parent"):
        reg.register_candidate(POLICY, parent_id="missing")
