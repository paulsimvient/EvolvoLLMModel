"""Fixed mathematical social-learning models, on an abstract scalar estimation task.

No movement, control policies, training, optimization or generated source.
Conditions differ only in predeclared belief-update rules and observation noise.
"""
from __future__ import annotations

import random
from statistics import fmean, pstdev
from typing import Literal

from evostrategy.studio.collective_game import Action, CLUES, ROUNDS, SIZE, simulate

Condition = Literal["homogeneous", "diverse_rules", "diverse_quality"]
CONDITIONS = ("homogeneous", "diverse_rules", "diverse_quality")
MODEL = "collective_estimation_diversity_v2"

# Fixed convex coefficients: previous belief, peer mean, private observation,
# public evidence. The memory model uses the mean of all received public clues.
# Coefficients are illustrative experimental assumptions, not estimated traits.
RULES = {
    "balanced": {
        "discuss": (.50,.35,.15,0.),
        "reveal": (.30,.20,.15,.35),
        "public_memory": False,
    },
    "private_anchor": {
        "discuss": (.40,.15,.45,0.),
        "reveal": (.30,.10,.40,.20),
        "public_memory": False,
    },
    "evidence_memory": {
        "discuss": (.45,.35,.20,0.),
        "reveal": (.30,.20,.15,.35),
        "public_memory": True,
    },
}
MEMORY_DISCUSSION = (.35,.25,.15,.25)


def study(seed: int = 42, actions: list[Action] | None = None,
          condition: Condition = "homogeneous") -> dict:
    """Record a deterministic replay of fixed rules and exogenous observations."""
    if condition not in CONDITIONS:
        raise ValueError("unknown study condition")
    actions = list(actions or [])
    # Homogeneous control still executes the original v1 simulator for an
    # independent bit-level match. Diverse conditions intentionally skip that
    # duplicate full simulation and regenerate the matched RNG draws once.
    original = simulate(seed, actions) if condition == "homogeneous" else None
    rng = random.Random(seed)
    truth = rng.uniform(20,80)
    noise = [rng.gauss(0,18) for _ in range(SIZE)]
    clues = [max(0.,min(100.,truth+rng.gauss(0,8))) for _ in range(CLUES)]
    # Noise groups are crossed with rule groups, not confounded: each rule has
    # four agents, two with each noise scale in the diverse_quality condition.
    sigma = [12. if (i//3)%2 == 0 else 24. for i in range(SIZE)] if condition == "diverse_quality" else [18.]*SIZE
    private = [max(0.,min(100.,truth+n*(s/18.))) for n,s in zip(noise,sigma)]
    models = ["balanced"]*SIZE if condition=="homogeneous" else [("balanced","private_anchor","evidence_memory")[i%3] for i in range(SIZE)]
    beliefs = private.copy()
    frames: list[dict] = []
    public_history: list[float] = []
    def neighbors(i: int) -> tuple[int,int]:
        return ((i-1)%SIZE,(i+1)%SIZE)

    def record(action: str, prior: list[float], clue: float | None, updates: list[dict]) -> None:
        agents=[]
        for i,b in enumerate(beliefs):
            ns=neighbors(i)
            agents.append({"id":f"A{i+1:02d}","model":models[i],"belief":b,
                "private_observation":private[i],"private_noise_sigma":sigma[i],
                "previous_belief":prior[i],"neighbor_ids":[f"A{j+1:02d}" for j in ns],
                "neighbor_mean_before_round":fmean(prior[j] for j in ns),
                "change":b-prior[i],"absolute_error":abs(b-truth),
                "public_observation_history":public_history.copy(),
                "update":updates[i] if updates else None})
        groups=[]
        for name in RULES:
            members=[a for a in agents if a["model"]==name]
            if members:
                groups.append({"model":name,"count":len(members),
                    "mean_belief":fmean(a["belief"] for a in members),
                    "mean_absolute_error":fmean(a["absolute_error"] for a in members),
                    "disagreement":pstdev(a["belief"] for a in members)})
        frames.append({"round":len(frames),"action":action,"public_clue":clue,
            "clues_remaining":CLUES-len(public_history),"agents":agents,
            "group_estimate":fmean(beliefs),"mean_absolute_error":fmean(abs(b-truth) for b in beliefs),
            "group_absolute_error":abs(fmean(beliefs)-truth),"disagreement":pstdev(beliefs),
            "model_groups":groups})

    record("initial",beliefs.copy(),None,[])
    for action in actions:
        prior=beliefs.copy()
        clue=clues[len(public_history)] if action=="reveal" else None
        if clue is not None:
            public_history.append(clue)
        beliefs=[]
        updates=[]
        for i,b in enumerate(prior):
            rule=RULES[models[i]]
            weights=rule[action]
            peer=fmean(prior[j] for j in neighbors(i))
            evidence=clue
            source="new_public_clue" if clue is not None else "none"
            if rule["public_memory"] and public_history:
                evidence=fmean(public_history)
                source="mean_of_received_public_clues"
                if action=="discuss":
                    weights=MEMORY_DISCUSSION
            values=(b,peer,private[i],evidence)
            keys=("prior","peers","private","public")
            terms=[]
            for key,w,v in zip(keys,weights,values):
                terms.append({"input":key,"value":v,"weight":w,"contribution":w*v if v is not None else 0.})
            # Same arithmetic order as v1 for the homogeneous control.
            new=sum(t["contribution"] for t in terms)
            beliefs.append(new)
            updates.append({"public_input_source":source,"terms":terms,"output":new})
        record(action,prior,clue,updates)

    # Preserve the old result as the authoritative control for compatibility.
    if condition == "homogeneous":
        assert original is not None
        for before, after in zip(original["frames"], frames):
            if any(
                abs(a["belief"] - b["belief"]) > 1e-12
                for a, b in zip(before["agents"], after["agents"])
            ):
                raise RuntimeError("homogeneous control no longer matches v1")
        base = dict(original)
    else:
        # Matched metadata without replaying the homogeneous v1 update loop.
        base = {
            "model_id": MODEL,
            "seed": seed,
            "actions": actions,
            "round_limit": ROUNDS,
            "clue_budget": CLUES,
            "truth": truth,
            "complete": len(actions) == ROUNDS,
            "edges": [[f"A{i+1:02d}", f"A{(i+1)%SIZE+1:02d}"] for i in range(SIZE)],
            "units": "dimensionless estimate, 0–100",
            "coupled_to_maritime": False,
            "coupled_to_openevolve": False,
            "generated_source_executed": False,
        }
    return {
        **base,
        "model_id": MODEL,
        "condition": condition,
        "frames": frames,
        "reference_role": "observer-visible synthetic truth; never an input to update rules",
        "condition_description": {
            "homogeneous": "Original balanced rule; uniform private noise.",
            "diverse_rules": "Three fixed rules; identical private observations to control.",
            "diverse_quality": "Same three rules; crossed private noise levels, common standardized draws.",
        }[condition],
        "limitations": (
            "Synthetic assumptions, fixed ring and fixed update rules. "
            "No fitted human behavior, learning of rules, or empirical validation. "
            "diverse_quality changes average pre-clipping observation variance as well as "
            "heterogeneity — do not interpret that contrast as pure heterogeneity."
        ),
    }


def compare(seed: int, actions: list[Action]) -> dict:
    """Matched descriptive comparison of the same user-selected evidence prefix.

    This is not a search over interventions or an inference about real people.
    """
    studies=[study(seed,actions,c) for c in CONDITIONS]
    rows=[]
    for s in studies:
        rows.append({"condition":s["condition"],
            "description":s["condition_description"],
            "frames":[{k:f[k] for k in ("round","mean_absolute_error","group_absolute_error","disagreement")} for f in s["frames"]]})
    return {"model_id":MODEL,"seed":seed,"actions":list(actions),
            "design":"matched synthetic truth, standardized observation draws, public clues, graph and action sequence",
            "conditions":rows,
            "limitations":"Single-seed descriptive comparison; model contrasts are not population effect estimates. No automatic intervention selection."}
