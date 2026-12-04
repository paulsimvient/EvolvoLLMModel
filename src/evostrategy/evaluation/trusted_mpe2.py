"""Trusted MPE2 evaluation — never exec's untrusted candidate code in-process.

Owns the environment, reward accumulation, and evidence. Obtains actions only
via the untrusted Docker action worker (JSON-line IPC).
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from evostrategy.security.isolation import (
    IsolationUnavailableError,
    UntrustedActionSession,
    require_isolation_for_untrusted,
)


@dataclass
class EpisodeResult:
    seed: int
    steps: int
    total_reward: dict[str, float]
    sum_reward: float
    action_trajectory_sha256: str
    observation_trajectory_sha256: str


def _sha256_json(obj: Any) -> str:
    blob = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode()).hexdigest()


def run_trusted_episode(
    session: UntrustedActionSession,
    *,
    seed: int,
    max_steps: int = 25,
) -> EpisodeResult:
    from mpe2 import simple_tag_v4

    env = simple_tag_v4.parallel_env(max_cycles=max_steps)
    obs, _ = env.reset(seed=seed)
    memories: dict[str, dict] = {a: {} for a in env.agents}
    total_reward = {a: 0.0 for a in env.possible_agents}
    action_traj: list[dict[str, int]] = []
    obs_traj: list[dict[str, list[float]]] = []
    steps = 0
    rng_counter = seed * 10_000

    while env.agents:
        obs_traj.append(
            {a: np.asarray(o, dtype=np.float64).ravel().tolist() for a, o in obs.items()}
        )
        actions: dict[str, int] = {}
        for agent in list(env.agents):
            avail = list(range(env.action_space(agent).n))
            rng_counter += 1
            resp = session.act(
                observation=np.asarray(obs[agent], dtype=np.float64).ravel().tolist(),
                memory=memories.get(agent, {}),
                available_actions=avail,
                rng_seed=rng_counter,
            )
            if not resp.get("ok"):
                env.close()
                raise RuntimeError(f"untrusted act failed for {agent}: {resp.get('error')}")
            action = int(resp["action"])
            if action not in avail:
                action = avail[0]
            actions[agent] = action
            memories[agent] = dict(resp.get("memory") or {})
        action_traj.append(dict(actions))
        obs, rewards, terminations, truncations, _ = env.step(actions)
        for a, r in rewards.items():
            total_reward[a] = total_reward.get(a, 0.0) + float(r)
        steps += 1
        if steps >= max_steps:
            break
    env.close()
    return EpisodeResult(
        seed=seed,
        steps=steps,
        total_reward={k: float(v) for k, v in total_reward.items()},
        sum_reward=float(sum(total_reward.values())),
        action_trajectory_sha256=_sha256_json(action_traj),
        observation_trajectory_sha256=_sha256_json(obs_traj),
    )


def evaluate_candidate_file(
    candidate_path: Path | str,
    *,
    seeds: list[int] | None = None,
    max_steps: int = 25,
    image: str = "evostrategy-phase01-untrusted:latest",
    evidence_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Trusted evaluation entrypoint. Fail-closed if isolation unavailable."""
    require_isolation_for_untrusted(trusted_fixture=False)
    candidate_path = Path(candidate_path).resolve()
    seeds = seeds or [0, 1, 2]
    code = candidate_path.read_text(encoding="utf-8")
    code_sha = hashlib.sha256(code.encode()).hexdigest()

    t0 = time.time()
    episodes: list[EpisodeResult] = []
    with UntrustedActionSession(candidate_code=code, image=image) as session:
        for seed in seeds:
            episodes.append(
                run_trusted_episode(session, seed=seed, max_steps=max_steps)
            )
    elapsed = time.time() - t0
    mean_sum = float(np.mean([e.sum_reward for e in episodes]))

    # Trusted metrics only — never read candidate-authored score files.
    result = {
        "ok": True,
        "trust_boundary": {
            "untrusted": "docker_action_worker_jsonl",
            "trusted": "host_mpe2_env_and_scoring",
            "candidate_exec_in_trusted_process": False,
            "scores_from_candidate": False,
        },
        "candidate_sha256": code_sha,
        "mean_sum_reward": mean_sum,
        "metrics": {
            "combined_score": mean_sum,
            "mean_sum_reward": mean_sum,
            "n_episodes": len(episodes),
        },
        "episodes": [
            {
                "seed": e.seed,
                "steps": e.steps,
                "total_reward": e.total_reward,
                "sum_reward": e.sum_reward,
                "action_trajectory_sha256": e.action_trajectory_sha256,
                "observation_trajectory_sha256": e.observation_trajectory_sha256,
            }
            for e in episodes
        ],
        "wall_time_s": elapsed,
        "isolation": "docker",
        "image": image,
    }

    if evidence_dir is not None:
        ed = Path(evidence_dir)
        ed.mkdir(parents=True, exist_ok=True)
        out = ed / f"eval_{code_sha[:12]}.json"
        out.write_text(json.dumps(result, indent=2))
        result["evidence_path"] = str(out)
        # Integrity seal over trusted evidence
        seal = hashlib.sha256(out.read_bytes()).hexdigest()
        (ed / f"eval_{code_sha[:12]}.sha256").write_text(seal + "\n")
        result["evidence_sha256"] = seal

    return result
