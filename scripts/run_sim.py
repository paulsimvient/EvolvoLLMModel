#!/usr/bin/env python3
"""Automatic trusted multi-agent simulation runner (benign MPE2 simple_tag).

Runs shared-policy episodes with independent per-agent memory. Does not execute
untrusted/generated candidates and does not lift the generated-code HOLD.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from evostrategy.runtime.agents import (  # noqa: E402
    load_select_action_from_source,
    run_shared_policy_episode,
)
from evostrategy.viz.trajectory_html import render_episode_html  # noqa: E402

# Exact reviewed handcrafted fixture (host allowlist in runtime.agents).
APPROVED_FIXTURE_SHA256 = (
    "35f06a0177f14f043595415e0275b755e4d07c842ce3ec6594900c04d82108eb"
)
APPROVED_FIXTURE = (
    ROOT / "experiments" / "phase0_1_openevolve_mpe2" / "initial_program.py"
)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--episodes", type=int, default=3, help="number of episodes to run")
    p.add_argument("--max-steps", type=int, default=25)
    p.add_argument("--seed", type=int, default=42, help="base seed; episode i uses seed+i")
    p.add_argument(
        "--out",
        type=Path,
        default=ROOT / "artifacts" / "sim_runs" / "latest",
        help="output directory for records and visualization",
    )
    p.add_argument(
        "--loop-seconds",
        type=float,
        default=0.0,
        help="if >0, repeat episode batches forever with this pause between batches",
    )
    p.add_argument(
        "--retain-batches",
        type=int,
        default=30,
        help="in loop mode, keep this many batches in the cumulative replay window",
    )
    args = p.parse_args()

    source = APPROVED_FIXTURE.read_text(encoding="utf-8")
    # Host allowlist: exact reviewed fixture only (trusted_fixture assertion).
    select_action = load_select_action_from_source(source, trusted_fixture=True)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)

    cumulative_observations: list[dict] = []
    cumulative_actions: list[dict] = []
    cumulative_steps = 0

    def run_batch(batch_id: int) -> dict:
        nonlocal cumulative_observations, cumulative_actions, cumulative_steps
        episodes = []
        last_record = None
        for i in range(args.episodes):
            seed = args.seed + i
            ep = run_shared_policy_episode(
                select_action=select_action,
                strategy_source=source,
                seed=seed,
                max_steps=args.max_steps,
            )
            record = {
                "seed": ep.seed,
                "env_name": ep.env_name,
                "steps": ep.steps,
                "sum_reward": ep.sum_reward,
                "total_reward": ep.total_reward,
                "strategy_sha256": ep.strategy_sha256,
                "observations_sha256": ep.observations_sha256,
                "actions_sha256": ep.actions_sha256,
                "observations": ep.observations,
                "actions": ep.actions,
            }
            episodes.append(
                {k: v for k, v in record.items() if k not in ("observations", "actions")}
            )
            last_record = record

        # Keep cumulative replay in loop mode so frames continue beyond one episode.
        if args.loop_seconds > 0 and last_record is not None:
            cumulative_observations.extend(last_record["observations"])
            cumulative_actions.extend(last_record["actions"])
            cumulative_steps += int(last_record["steps"])
            if args.retain_batches > 0:
                max_frames = args.retain_batches * args.max_steps
                if len(cumulative_observations) > max_frames:
                    cumulative_observations = cumulative_observations[-max_frames:]
                if len(cumulative_actions) > max_frames:
                    cumulative_actions = cumulative_actions[-max_frames:]
            replay = {
                **last_record,
                "seed": f"batch-{batch_id}",
                "steps": len(cumulative_observations),
                "observations": cumulative_observations,
                "actions": cumulative_actions,
            }
            render_episode_html(replay, out / "trajectory.html")
            (out / "replay_full.json").write_text(json.dumps(replay, indent=2))
        elif last_record is not None:
            render_episode_html(last_record, out / "trajectory.html")
            (out / "replay_full.json").write_text(json.dumps(last_record, indent=2))

        summary = {
            "mode": "trusted_shared_policy_sim",
            "generated_execution": False,
            "batch_id": batch_id,
            "episodes": episodes,
            "frame_count": len(cumulative_observations) if args.loop_seconds > 0 else (
                int(last_record["steps"]) if last_record else 0
            ),
            "cumulative_steps": cumulative_steps if args.loop_seconds > 0 else (
                int(last_record["steps"]) if last_record else 0
            ),
            "visualization": str(out / "trajectory.html"),
            "wall_time_s": None,
        }
        return summary

    batch = 0
    while True:
        t0 = time.time()
        summary = run_batch(batch)
        summary["wall_time_s"] = round(time.time() - t0, 4)
        (out / "summary.json").write_text(json.dumps(summary, indent=2))
        print(json.dumps(summary, indent=2))
        print(f"SIM_OK batch={batch} viz={out / 'trajectory.html'}", flush=True)
        if args.loop_seconds <= 0:
            break
        batch += 1
        time.sleep(args.loop_seconds)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
