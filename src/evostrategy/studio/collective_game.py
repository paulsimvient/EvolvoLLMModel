"""Standalone abstract social-learning game; no geographic or evolved-code control."""
from __future__ import annotations

import math
import random
from statistics import fmean, pstdev
from typing import Literal

Action = Literal["discuss", "reveal"]
ROUNDS = 12
CLUES = 3
SIZE = 12
MODEL = "collective_estimation_fixed_v1"


def simulate(seed: int = 42, actions: list[Action] | None = None) -> dict:
    """Recompute an immutable action prefix; no hidden mutable server session.

    Each agent holds a fixed private observation and a changing scalar estimate.
    Neighbors form an undirected abstract ring, not a physical movement network.
    Synchronous updates use previous estimates, never partially updated values.
    """
    actions = list(actions or [])
    if type(seed) is not int or not 0 <= seed <= 2**32-1:
        raise ValueError("seed outside allowed range")
    if len(actions) > ROUNDS or any(a not in ("discuss", "reveal") for a in actions):
        raise ValueError("invalid round actions")
    if actions.count("reveal") > CLUES:
        raise ValueError("public clue budget exhausted")
    rng = random.Random(seed)
    truth = rng.uniform(20, 80)
    private = [max(0., min(100., truth+rng.gauss(0, 18))) for _ in range(SIZE)]
    clues = [max(0., min(100., truth+rng.gauss(0, 8))) for _ in range(CLUES)]
    beliefs = private.copy()
    frames = []
    used = 0
    def neighbors(i: int) -> list[int]:
        return [(i-1) % SIZE, (i+1) % SIZE]
    def frame(action: str, prior: list[float], clue: float | None) -> dict:
        agents = []
        for i, b in enumerate(beliefs):
            ns = neighbors(i)
            agents.append({
                "id": f"A{i+1:02d}", "belief": b, "private_observation": private[i],
                "previous_belief": prior[i],
                "neighbor_ids": [f"A{j+1:02d}" for j in ns],
                "neighbor_mean_before_round": fmean(prior[j] for j in ns),
                "change": b-prior[i], "absolute_error": abs(b-truth),
            })
        return {"round": len(frames), "action": action, "public_clue": clue,
                "clues_remaining": CLUES-used, "agents": agents,
                "group_estimate": fmean(beliefs),
                "mean_absolute_error": fmean(abs(b-truth) for b in beliefs),
                "group_absolute_error": abs(fmean(beliefs)-truth),
                "disagreement": pstdev(beliefs)}
    frames.append(frame("initial", beliefs.copy(), None))
    for action in actions:
        prior = beliefs.copy()
        clue = clues[used] if action == "reveal" else None
        if clue is not None:
            used += 1
        # Fixed convex weights; no policy fitting, training or model evolution.
        beliefs = []
        for i, b in enumerate(prior):
            peer = fmean(prior[j] for j in neighbors(i))
            if clue is None:
                new = .50*b + .35*peer + .15*private[i]
            else:
                new = .30*b + .20*peer + .15*private[i] + .35*clue
            beliefs.append(new)
        frames.append(frame(action, prior, clue))
    return {"model_id": MODEL, "seed": seed, "actions": actions,
            "round_limit": ROUNDS, "clue_budget": CLUES, "truth": truth,
            "complete": len(actions) == ROUNDS, "frames": frames,
            "edges": [[f"A{i+1:02d}",f"A{(i+1)%SIZE+1:02d}"] for i in range(SIZE)],
            "units": "dimensionless estimate, 0–100",
            "coupled_to_maritime": False, "coupled_to_openevolve": False,
            "generated_source_executed": False,
            "limitations": "Synthetic private/public measurements; fixed update rules; abstract social network; not a validated human behavior model."}
