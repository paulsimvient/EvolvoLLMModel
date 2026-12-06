"""Independent verification of fixed abstract scalar belief models.

The protocol is fixed in source before execution; no parameter search,
policy selection, geographical state, generated source or training.
The reference shares Python's seeded random-number generator with the
production model but implements its mathematical transitions separately.
"""
from __future__ import annotations

import argparse
import math
import random
import time
import uuid
from pathlib import Path
from statistics import fmean, median
from typing import Any

from evostrategy.studio.collective_diversity import study
from evostrategy.studio.evidence_integrity import atomic_record, provenance
from evostrategy.studio.paths import ROOT

PROTOCOL_ID = "abstract_collective_validation_v1"
SEEDS = tuple(range(32))
CONDITIONS = ("homogeneous", "diverse_rules", "diverse_quality")
SCHEDULES = {
    "discussion_only": ("discuss",)*12,
    "three_public_observations": tuple("reveal" if i in (0,4,8) else "discuss" for i in range(12)),
}
TOLERANCE = 1e-10
METRICS = ("mean_absolute_error","group_absolute_error","disagreement")


def reference(seed: int, actions: tuple[str,...], condition: str) -> dict:
    """Independent scalar reference; no imports of production rule tables."""
    rng = random.Random(seed)
    truth = rng.uniform(20,80)
    errors = [rng.gauss(0,18) for _ in range(12)]
    clip = lambda x: max(0.,min(100.,x))
    public = [clip(truth+rng.gauss(0,8)) for _ in range(3)]
    private = [clip(truth+e*((12 if i in (0,1,2,6,7,8) else 24)/18 if condition=="diverse_quality" else 1)) for i,e in enumerate(errors)]
    values = private.copy()
    received = []
    frames = []
    def append(clue):
        mean = math.fsum(values)/12
        frames.append({"beliefs":values.copy(),"public_clue":clue,
                       "group_estimate":mean,
                       "mean_absolute_error":math.fsum(abs(x-truth) for x in values)/12,
                       "group_absolute_error":abs(mean-truth),
                       "disagreement":math.sqrt(math.fsum((x-mean)**2 for x in values)/12),
                       "received":received.copy()})
    append(None)
    for action in actions:
        clue = public[len(received)] if action=="reveal" else None
        if clue is not None:
            received.append(clue)
        before = values.copy()
        values = []
        for i,b in enumerate(before):
            p = (before[(i+11)%12]+before[(i+1)%12])/2
            o = private[i]
            kind = 0 if condition=="homogeneous" else i%3
            if kind == 0:
                x = .5*b+.35*p+.15*o if clue is None else .3*b+.2*p+.15*o+.35*clue
            elif kind == 1:
                x = .4*b+.15*p+.45*o if clue is None else .3*b+.1*p+.4*o+.2*clue
            elif not received:
                x = .45*b+.35*p+.2*o
            else:
                mean_public = math.fsum(received)/len(received)
                x = (.35*b+.25*p+.15*o+.25*mean_public if clue is None
                     else .3*b+.2*p+.15*o+.35*mean_public)
            values.append(x)
        append(clue)
    return {"truth":truth,"private":private,"frames":frames}


def verify_trial(actual: dict, expected: dict, seed: int, condition: str,
                 actions: tuple[str,...]) -> dict:
    """Check completeness, matched inputs, each belief, and independently calculated metrics."""
    issues: list[str] = []
    max_error = 0.
    checks = 0
    def numeric(a,b,label):
        nonlocal max_error,checks
        checks += 1
        if type(a) not in (int,float) or type(b) not in (int,float) or not math.isfinite(a) or not math.isfinite(b):
            issues.append(label+": invalid numerical value")
            return
        err=abs(a-b)
        max_error=max(max_error,err)
        if err>TOLERANCE:
            issues.append(label+": numerical discrepancy")
    if actual.get("seed")!=seed or actual.get("condition")!=condition or actual.get("actions")!=list(actions):
        issues.append("trial identity mismatch")
    numeric(actual.get("truth"),expected["truth"],"truth")
    frames=actual.get("frames") or []
    if len(frames)!=len(actions)+1:
        issues.append("frame count mismatch")
    for k,(f,r) in enumerate(zip(frames,expected["frames"])):
        label=f"round {k}"
        if f.get("round")!=k or f.get("action")!=("initial" if k==0 else actions[k-1]):
            issues.append(label+": identity mismatch")
        if f.get("clues_remaining")!=3-len(r["received"]):
            issues.append(label+": clue count mismatch")
        if r["public_clue"] is None:
            if f.get("public_clue") is not None:
                issues.append(label+": unexpected public observation")
        else:
            numeric(f.get("public_clue"),r["public_clue"],label+": public observation")
        for metric in ("group_estimate",*METRICS):
            numeric(f.get(metric),r[metric],label+": "+metric)
        agents=f.get("agents") or []
        if len(agents)!=12:
            issues.append(label+": agent count mismatch")
        for i,(a,b) in enumerate(zip(agents,r["beliefs"])):
            tag=f"{label}/agent {i+1}"
            if a.get("id")!=f"A{i+1:02d}":
                issues.append(tag+": agent identity mismatch")
            numeric(a.get("belief"),b,tag+": belief")
            numeric(a.get("private_observation"),expected["private"][i],tag+": private observation")
            numeric(a.get("absolute_error"),abs(b-expected["truth"]),tag+": individual error")
            if a.get("public_observation_history")!=r["received"]:
                issues.append(tag+": public observation history mismatch")
            if k>0:
                prev=expected["frames"][k-1]["beliefs"]
                numeric(a.get("previous_belief"),prev[i],tag+": previous belief")
                numeric(a.get("neighbor_mean_before_round"),(prev[(i+11)%12]+prev[(i+1)%12])/2,tag+": peer mean")
            if condition=="homogeneous" and all(v=="discuss" for v in actions):
                numeric(f["group_estimate"],expected["frames"][0]["group_estimate"],tag+": conserved group mean")
    return {"verified":not issues,"checks":checks,"max_abs_error":max_error,
            "issues":issues,"tolerance":TOLERANCE}


def _summary(values: list[float]) -> dict:
    ordered=sorted(values)
    def q(p):
        k=(len(ordered)-1)*p
        i=int(k)
        return ordered[i]+(k-i)*(ordered[min(i+1,len(ordered)-1)]-ordered[i])
    return {"n":len(values),"mean":fmean(values),"median":median(values),
            "q25":q(.25),"q75":q(.75),"min":ordered[0],"max":ordered[-1]}


def run_protocol() -> dict[str,Any]:
    """Execute only the predeclared abstract validation protocol."""
    started=time.perf_counter()
    trials=[]
    for schedule,actions in SCHEDULES.items():
        for seed in SEEDS:
            for condition in CONDITIONS:
                try:
                    actual=study(seed,list(actions),condition)
                    expected=reference(seed,actions,condition)
                    checked=verify_trial(actual,expected,seed,condition,actions)
                    trials.append({"seed":seed,"condition":condition,"schedule":schedule,
                        "status":"verified" if checked["verified"] else "verification_failed",
                        "verification":checked,"truth":actual["truth"],
                        "private":[a["private_observation"] for a in actual["frames"][0]["agents"]],
                        "frames":[{"round":f["round"],"public_clue":f["public_clue"],
                            "beliefs":[a["belief"] for a in f["agents"]],
                            **{k:f[k] for k in METRICS}} for f in actual["frames"]]})
                except Exception as exc:
                    trials.append({"seed":seed,"condition":condition,"schedule":schedule,
                                   "status":"failed","error":f"{type(exc).__name__}: {exc}"})
    summaries=[]
    for schedule in SCHEDULES:
        for condition in CONDITIONS:
            subset=[t for t in trials if t["schedule"]==schedule and t["condition"]==condition and t["status"]=="verified"]
            summaries.append({"schedule":schedule,"condition":condition,
                "verified_trials":len(subset),"expected_trials":len(SEEDS),
                "initial":{k:_summary([t["frames"][0][k] for t in subset]) for k in METRICS} if subset else None,
                "final":{k:_summary([t["frames"][-1][k] for t in subset]) for k in METRICS} if subset else None,
                "lower_disagreement_higher_group_error_count":sum(
                    t["frames"][-1]["disagreement"]<t["frames"][0]["disagreement"]-TOLERANCE
                    and t["frames"][-1]["group_absolute_error"]>t["frames"][0]["group_absolute_error"]+TOLERANCE
                    for t in subset)})
    verified=[t for t in trials if t["status"]=="verified"]
    return {"protocol_id":PROTOCOL_ID,"seeds":list(SEEDS),"schedules":SCHEDULES,
            "conditions":list(CONDITIONS),"metric_definitions":{
                "mean_absolute_error":"mean absolute individual error against synthetic truth",
                "group_absolute_error":"absolute error of the group mean against synthetic truth",
                "disagreement":"population standard deviation of individual estimates"},
            "trials":trials,"summaries":summaries,"expected_trials":len(SEEDS)*len(CONDITIONS)*len(SCHEDULES),
            "verified_trials":len(verified),"all_verified":len(verified)==len(trials),
            "recorded_agent_states":sum(len(f["beliefs"]) for t in verified for f in t["frames"]),
            "numerical_checks":sum(t["verification"]["checks"] for t in verified),
            "maximum_abs_recomputation_error":max((t["verification"]["max_abs_error"] for t in verified),default=None),
            "elapsed_seconds":time.perf_counter()-started,"provenance":provenance(ROOT),
            "limitations":["Reference shares Python RNG semantics with production model; not an independent validation of the random generator.",
                "Predeclared seeds and two fixed evidence conditions are descriptive; no inference about people, no optimization or intervention selection.",
                "Mixed private noise has average pre-clipping variance 360 versus control 324; its contrast does not isolate heterogeneity.",
                "The fixed ring and cyclic model assignment constrain results; this is not empirical human-behavior validation.",
                "Numerical agreement verifies internal computation, not model realism."]}


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=ROOT/"artifacts"/"studio"/"collective-validation")
    args=parser.parse_args()
    report=run_protocol()
    rid="validation-"+uuid.uuid4().hex
    record=atomic_record(args.output_dir,rid,{"report_id":rid,**report})
    print("Validation:",record["verified_trials"],"/",record["expected_trials"],
          "agent states:",record["recorded_agent_states"],"numeric checks:",record["numerical_checks"],
          "max error:",record["maximum_abs_recomputation_error"],"seconds:",record["elapsed_seconds"])
    for s in record["summaries"]:
        print(s["schedule"],s["condition"],
              {k:round(v["mean"],8) for k,v in (s["final"] or {}).items()},
              "disagreement down / group error up:",s["lower_disagreement_higher_group_error_count"])
    print("Report:",args.output_dir/(rid+".json"),"SHA256:",record["content_sha256"])
    if not record["all_verified"]:
        raise SystemExit(1)


if __name__=="__main__":
    main()
