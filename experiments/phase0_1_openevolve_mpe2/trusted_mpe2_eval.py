"""Trusted MPE2 simple_tag evaluation harness (host-side, for Docker-isolated candidate).

Loads a candidate module that exposes select_action(obs, memory, available_actions, rng)
and runs a fixed-horizon episode of simple_tag_v4 with a shared policy across all agents.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import traceback
from pathlib import Path

import numpy as np


def load_candidate(path: Path):
    spec = importlib.util.spec_from_file_location("candidate_policy", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load candidate: {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    if not hasattr(mod, "select_action"):
        raise RuntimeError("candidate missing select_action")
    return mod


def run_episode(mod, seed: int, max_steps: int = 25) -> dict:
    from mpe2 import simple_tag_v4

    env = simple_tag_v4.parallel_env(max_cycles=max_steps)
    obs, _ = env.reset(seed=seed)
    rng = np.random.default_rng(seed)
    memories = {a: {} for a in env.agents}
    total_reward = {a: 0.0 for a in env.possible_agents}
    steps = 0
    while env.agents:
        actions = {}
        for agent in env.agents:
            avail = list(range(env.action_space(agent).n))
            action, memories[agent] = mod.select_action(
                obs[agent], memories[agent], avail, rng
            )
            action = int(action)
            if action not in avail:
                action = avail[0]
            actions[agent] = action
        obs, rewards, terminations, truncations, _ = env.step(actions)
        for a, r in rewards.items():
            total_reward[a] = total_reward.get(a, 0.0) + float(r)
        steps += 1
        if steps >= max_steps:
            break
    env.close()
    return {
        "seed": seed,
        "steps": steps,
        "total_reward": {k: float(v) for k, v in total_reward.items()},
        "sum_reward": float(sum(total_reward.values())),
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--candidate", required=True)
    p.add_argument("--seeds", default="0,1,2")
    p.add_argument("--max-steps", type=int, default=25)
    p.add_argument("--out", default="-")
    args = p.parse_args()
    candidate = Path(args.candidate)
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()]
    try:
        mod = load_candidate(candidate)
        episodes = [run_episode(mod, seed=s, max_steps=args.max_steps) for s in seeds]
        mean_sum = float(np.mean([e["sum_reward"] for e in episodes]))
        result = {
            "ok": True,
            "mean_sum_reward": mean_sum,
            "episodes": episodes,
            "metrics": {
                "combined_score": mean_sum,
                "mean_sum_reward": mean_sum,
                "n_episodes": len(episodes),
            },
        }
        code = 0
    except Exception as e:
        result = {
            "ok": False,
            "error": str(e),
            "traceback": traceback.format_exc(),
            "metrics": {"combined_score": -1e9, "error": str(e)},
        }
        code = 1
    text = json.dumps(result, indent=2)
    if args.out == "-":
        print(text)
    else:
        Path(args.out).write_text(text)
    return code


if __name__ == "__main__":
    sys.exit(main())
