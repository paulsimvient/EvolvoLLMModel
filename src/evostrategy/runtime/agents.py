"""Lightweight multi-agent runtime: shared strategy, independent memory/state."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np


SelectAction = Callable[[Any, dict, list[int], np.random.Generator], tuple[int, dict]]


@dataclass
class Agent:
    agent_id: str
    memory: dict[str, Any] = field(default_factory=dict)
    last_observation: Any | None = None
    last_action: int | None = None


@dataclass
class EpisodeRecord:
    seed: int
    env_name: str
    strategy_sha256: str
    steps: int
    total_reward: dict[str, float]
    sum_reward: float
    observations_sha256: str
    actions_sha256: str
    observations: list[dict[str, list[float]]]
    actions: list[dict[str, int]]


def _sha(obj: Any) -> str:
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str).encode()
    ).hexdigest()


def run_shared_policy_episode(
    *,
    select_action: SelectAction,
    strategy_source: str,
    seed: int,
    max_steps: int = 25,
    env_name: str = "mpe2.simple_tag_v4",
) -> EpisodeRecord:
    """Host rollout for explicitly reviewed trusted fixture callables only."""
    from mpe2 import simple_tag_v4

    env = simple_tag_v4.parallel_env(max_cycles=max_steps)
    obs, _ = env.reset(seed=seed)
    agents = {a: Agent(agent_id=a) for a in env.possible_agents}
    rng = np.random.default_rng(seed)
    total_reward = {a: 0.0 for a in env.possible_agents}
    obs_traj: list[dict[str, list[float]]] = []
    act_traj: list[dict[str, int]] = []
    steps = 0

    while env.agents:
        frame_obs = {
            a: np.asarray(obs[a], dtype=np.float64).ravel().tolist() for a in env.agents
        }
        obs_traj.append(frame_obs)
        actions: dict[str, int] = {}
        for a in env.agents:
            avail = list(range(env.action_space(a).n))
            agents[a].last_observation = obs[a]
            action, agents[a].memory = select_action(
                obs[a], agents[a].memory, avail, rng
            )
            action = int(action)
            if action not in avail:
                action = avail[0]
            actions[a] = action
            agents[a].last_action = action
        act_traj.append(dict(actions))
        obs, rewards, *_ = env.step(actions)
        for a, r in rewards.items():
            total_reward[a] = total_reward.get(a, 0.0) + float(r)
        steps += 1
        if steps >= max_steps:
            break
    env.close()
    return EpisodeRecord(
        seed=seed,
        env_name=env_name,
        strategy_sha256=hashlib.sha256(strategy_source.encode()).hexdigest(),
        steps=steps,
        total_reward={k: float(v) for k, v in total_reward.items()},
        sum_reward=float(sum(total_reward.values())),
        observations_sha256=_sha(obs_traj),
        actions_sha256=_sha(act_traj),
        observations=obs_traj,
        actions=act_traj,
    )


def load_select_action_from_source(
    source: str, *, trusted_fixture: bool = False
) -> SelectAction:
    """Only the exact reviewed handcrafted fixture may execute in the host."""
    approved = "35f06a0177f14f043595415e0275b755e4d07c842ce3ec6594900c04d82108eb"
    if not trusted_fixture or hashlib.sha256(source.encode("utf-8")).hexdigest() != approved:
        raise PermissionError("Host execution is restricted to the explicitly reviewed fixture")
    ns: dict = {}
    exec(compile(source, "<strategy>", "exec"), ns, ns)
    if "select_action" not in ns:
        raise RuntimeError("strategy missing select_action")
    return ns["select_action"]
