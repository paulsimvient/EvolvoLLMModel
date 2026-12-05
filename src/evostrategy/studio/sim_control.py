"""Trusted MPE2 simulation control (separate from OpenEvolve math discovery).

Uses only the reviewed host fixture. Does not execute generated candidates.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any

from evostrategy.runtime.agents import (
    load_select_action_from_source,
    run_shared_policy_episode,
)
from evostrategy.studio.paths import APPROVED_FIXTURE, APPROVED_FIXTURE_SHA256, SIM_ARTIFACTS
from evostrategy.viz.trajectory_html import render_episode_html

_loop_stop = threading.Event()
_loop_thread: threading.Thread | None = None
_loop_lock = threading.Lock()
_loop_state: dict[str, Any] = {
    "running": False,
    "batch_id": 0,
    "cumulative_steps": 0,
    "last_summary": None,
}


def run_trusted_batch(
    episodes: int = 3,
    max_steps: int = 25,
    seed: int = 42,
    out: Path | None = None,
    *,
    cumulative_observations: list[dict] | None = None,
    cumulative_actions: list[dict] | None = None,
    retain_frames: int = 5000,
    batch_id: int = 0,
) -> dict[str, Any]:
    out = out or SIM_ARTIFACTS
    out.mkdir(parents=True, exist_ok=True)

    source = APPROVED_FIXTURE.read_text(encoding="utf-8")
    select_action = load_select_action_from_source(source, trusted_fixture=True)

    t0 = time.perf_counter()
    episode_summaries: list[dict[str, Any]] = []
    last_record: dict[str, Any] | None = None
    cum_obs = cumulative_observations if cumulative_observations is not None else []
    cum_act = cumulative_actions if cumulative_actions is not None else []

    for i in range(episodes):
        ep = run_shared_policy_episode(
            select_action=select_action,
            strategy_source=source,
            seed=seed + i,
            max_steps=max_steps,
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
        episode_summaries.append(
            {k: v for k, v in record.items() if k not in ("observations", "actions")}
        )
        last_record = record
        if cumulative_observations is not None and last_record is not None:
            cum_obs.extend(last_record["observations"])
            cum_act.extend(last_record["actions"])
            if retain_frames > 0 and len(cum_obs) > retain_frames:
                del cum_obs[:-retain_frames]
                del cum_act[:-retain_frames]

    if last_record is not None:
        if cumulative_observations is not None:
            replay = {
                **last_record,
                "seed": f"batch-{batch_id}",
                "steps": len(cum_obs),
                "observations": cum_obs,
                "actions": cum_act,
            }
        else:
            replay = last_record
        render_episode_html(replay, out / "trajectory.html")
        (out / "replay_full.json").write_text(json.dumps(replay, indent=2), encoding="utf-8")

    summary = {
        "mode": "trusted_shared_policy_sim",
        "track": "simulation_control",
        "coupled_to_math_discovery": False,
        "generated_execution": False,
        "continuous": cumulative_observations is not None,
        "batch_id": batch_id,
        "fixture_sha256": APPROVED_FIXTURE_SHA256,
        "episodes": episode_summaries,
        "frame_count": len(cum_obs)
        if cumulative_observations is not None
        else (int(last_record["steps"]) if last_record else 0),
        "visualization": str(out / "trajectory.html"),
        "wall_time_s": round(time.perf_counter() - t0, 4),
        "library": {"pettingzoo": True, "mpe2": True, "env": "simple_tag"},
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def continuous_loop_status() -> dict[str, Any]:
    with _loop_lock:
        return {
            "running": _loop_state["running"],
            "batch_id": _loop_state["batch_id"],
            "cumulative_steps": _loop_state["cumulative_steps"],
            "last_summary": _loop_state["last_summary"],
        }


def start_continuous_loop(
    *,
    interval_seconds: float = 2.0,
    max_steps: int = 25,
    retain_frames: int = 5000,
    seed_base: int = 42,
) -> dict[str, Any]:
    """Start always-on trusted sim batches inside the Studio process."""
    global _loop_thread
    with _loop_lock:
        if _loop_state["running"]:
            return continuous_loop_status()
        _loop_stop.clear()
        _loop_state["running"] = True
        _loop_state["batch_id"] = 0
        _loop_state["cumulative_steps"] = 0

    def _worker() -> None:
        cum_obs: list[dict] = []
        cum_act: list[dict] = []
        batch = 0
        while not _loop_stop.is_set():
            try:
                summary = run_trusted_batch(
                    episodes=1,
                    max_steps=max_steps,
                    seed=seed_base + batch,
                    cumulative_observations=cum_obs,
                    cumulative_actions=cum_act,
                    retain_frames=retain_frames,
                    batch_id=batch,
                )
                with _loop_lock:
                    _loop_state["batch_id"] = batch
                    _loop_state["cumulative_steps"] = int(summary.get("frame_count") or 0)
                    _loop_state["last_summary"] = {
                        k: v for k, v in summary.items() if k != "episodes"
                    }
            except Exception as e:  # noqa: BLE001 — keep loop alive
                with _loop_lock:
                    _loop_state["last_summary"] = {"error": str(e), "batch_id": batch}
            batch += 1
            _loop_stop.wait(interval_seconds)
        with _loop_lock:
            _loop_state["running"] = False

    _loop_thread = threading.Thread(
        target=_worker, name="studio-continuous-sim", daemon=True
    )
    _loop_thread.start()
    return continuous_loop_status()


def stop_continuous_loop() -> dict[str, Any]:
    _loop_stop.set()
    thread = _loop_thread
    if thread is not None and thread.is_alive():
        thread.join(timeout=10.0)
    return continuous_loop_status()


def latest_status(out: Path | None = None) -> dict[str, Any]:
    out = out or SIM_ARTIFACTS
    summary_path = out / "summary.json"
    viz = out / "trajectory.html"
    loop = continuous_loop_status()
    if not summary_path.is_file():
        return {
            "available": False,
            "visualization": str(viz) if viz.is_file() else None,
            "continuous_loop": loop,
        }
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["available"] = True
    summary["visualization_exists"] = viz.is_file()
    summary["continuous_loop"] = loop
    return summary
