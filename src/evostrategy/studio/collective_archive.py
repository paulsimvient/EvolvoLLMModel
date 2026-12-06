"""Read-only archive of recorded abstract collective-estimation validation reports.

No simulator, solver, source execution or report generation is called here.
A content hash detects changes; it is not an authenticity certificate.
"""
from __future__ import annotations

import math
from pathlib import Path
from statistics import fmean, median, pstdev

from evostrategy.studio.evidence_integrity import ArtifactError, artifact_path, read_record
from evostrategy.studio.paths import ROOT

REPORTS = ROOT / "artifacts" / "studio" / "collective-validation"
PROTOCOL = "abstract_collective_validation_v1"
SEEDS = list(range(32))
CONDITIONS = ("homogeneous", "diverse_rules", "diverse_quality")
SCHEDULES = {
    "discussion_only": ["discuss"]*12,
    "three_public_observations": ["reveal" if i in (0,4,8) else "discuss" for i in range(12)],
}
METRICS = ("mean_absolute_error","group_absolute_error","disagreement")
TOL = 1e-10
MAX_BYTES = 8*1024*1024


def inventory() -> dict:
    # Inventory does not open records, launch computations or create directories.
    paths = sorted(REPORTS.glob("validation-*.json"))
    return {"items":[{"report_id":p.stem} for p in paths[:100]],
            "total":len(paths),"truncated":len(paths)>100,"read_only":True}


def _number(x):
    if type(x) not in (int,float) or not math.isfinite(x):
        raise ArtifactError("invalid numerical observation")
    return x


def _equal(a,b):
    return abs(_number(a)-_number(b)) <= TOL


def _summary(values):
    ordered=sorted(values)
    def quantile(q):
        at=(len(ordered)-1)*q
        i=int(at)
        return ordered[i]+(at-i)*(ordered[min(i+1,len(ordered)-1)]-ordered[i])
    return {"n":len(values),"mean":fmean(values),"median":median(values),
            "q25":quantile(.25),"q75":quantile(.75),"min":ordered[0],"max":ordered[-1]}


def _check_frame(f, truth, index):
    if f["round"]!=index or not isinstance(f["beliefs"],list) or len(f["beliefs"])!=12:
        raise ArtifactError("incomplete or misidentified agent observation")
    b=[_number(v) for v in f["beliefs"]]
    if any(not -TOL<=v<=100+TOL for v in b):
        raise ArtifactError("belief outside synthetic domain")
    if f["public_clue"] is not None:
        if not 0<=_number(f["public_clue"])<=100:
            raise ArtifactError("public observation outside synthetic domain")
    mean=fmean(b)
    derived={"mean_absolute_error":fmean(abs(v-truth) for v in b),
             "group_absolute_error":abs(mean-truth),"disagreement":pstdev(b)}
    for k,v in derived.items():
        if not _equal(f[k],v):
            raise ArtifactError("inconsistent recorded frame metric: "+k)
    return derived


def load(report_id: str) -> dict | None:
    """Validate the seal and recorded observations without regenerating a trial."""
    path=artifact_path(REPORTS,report_id)
    if not path.is_file():
        return None
    try:
        if path.stat().st_size>MAX_BYTES:
            raise ArtifactError("report exceeds size limit")
        r=read_record(REPORTS,report_id,"report_id")
        if r is None:
            return None
        if not r.get("content_sha256") or r.get("protocol_id")!=PROTOCOL:
            raise ArtifactError("unsealed or unsupported report")
        if r["seeds"]!=SEEDS or r["conditions"]!=list(CONDITIONS) or r["schedules"]!=SCHEDULES:
            raise ArtifactError("report protocol mismatch")
        expected={(s,c,i) for s in SCHEDULES for c in CONDITIONS for i in SEEDS}
        seen=set()
        verified=[]
        groups={(s,c):[] for s in SCHEDULES for c in CONDITIONS}
        if not isinstance(r["trials"],list) or len(r["trials"])!=len(expected):
            raise ArtifactError("trial inventory incomplete")
        for t in r["trials"]:
            identity=(t["schedule"],t["condition"],t["seed"])
            if type(t["seed"]) is not int or identity not in expected or identity in seen:
                raise ArtifactError("invalid or duplicate trial identity")
            seen.add(identity)
            if t["status"] not in ("verified","verification_failed","failed"):
                raise ArtifactError("unsupported trial status")
            if t["status"]!="verified":
                continue
            check=t["verification"]
            if check["verified"] is not True or check["issues"] or not 0<=_number(check["max_abs_error"])<=TOL:
                raise ArtifactError("inconsistent recorded verification status")
            if type(check["checks"]) is not int or check["checks"]<=0:
                raise ArtifactError("invalid verification check count")
            truth=_number(t["truth"])
            if not 20<=truth<=80 or len(t["private"])!=12 or any(not 0<=_number(v)<=100 for v in t["private"]):
                raise ArtifactError("invalid recorded initial observations")
            frames=t["frames"]
            if len(frames)!=13 or any(not _equal(a,b) for a,b in zip(frames[0]["beliefs"],t["private"])):
                raise ArtifactError("incomplete round history or inconsistent initial observations")
            for i,f in enumerate(frames):
                _check_frame(f,truth,i)
                has_clue=i>0 and SCHEDULES[t["schedule"]][i-1]=="reveal"
                if has_clue!=(f["public_clue"] is not None):
                    raise ArtifactError("public observation does not match protocol")
            verified.append(t)
            groups[identity[:2]].append(t)
        if seen!=expected:
            raise ArtifactError("missing trial identities")
        counts={"expected_trials":len(expected),"verified_trials":len(verified),
                "all_verified":len(verified)==len(expected),
                "recorded_agent_states":sum(len(f["beliefs"]) for t in verified for f in t["frames"]),
                "numerical_checks":sum(t["verification"]["checks"] for t in verified),
                "maximum_abs_recomputation_error":max((t["verification"]["max_abs_error"] for t in verified),default=None)}
        for k,v in counts.items():
            if r[k]!=v:
                raise ArtifactError("inconsistent recorded total: "+k)
        summaries={(s["schedule"],s["condition"]):s for s in r["summaries"]}
        if len(r["summaries"])!=len(groups) or set(summaries)!=set(groups):
            raise ArtifactError("incomplete or duplicate summary")
        for identity,trials in groups.items():
            s=summaries[identity]
            if s["verified_trials"]!=len(trials) or s["expected_trials"]!=len(SEEDS):
                raise ArtifactError("summary count mismatch")
            for name,index in (("initial",0),("final",-1)):
                if not trials:
                    if s[name] is not None:
                        raise ArtifactError("unexpected aggregate with no verified observations")
                    continue
                for metric in METRICS:
                    for k,v in _summary([t["frames"][index][metric] for t in trials]).items():
                        if not _equal(s[name][metric][k],v):
                            raise ArtifactError("summary does not match recorded observations")
            examples=[t["seed"] for t in trials if _counterexample(t)]
            if s["lower_disagreement_higher_group_error_count"]!=len(examples):
                raise ArtifactError("counterexample count mismatch")
        if not isinstance(r["limitations"],list) or not all(isinstance(x,str) for x in r["limitations"]):
            raise ArtifactError("missing research limitations")
        if not isinstance(r["provenance"],dict):
            raise ArtifactError("missing provenance")
        return r
    except (KeyError,TypeError,ValueError,IndexError,OSError,OverflowError) as exc:
        if isinstance(exc,ArtifactError):
            raise
        raise ArtifactError("malformed validation report") from exc


def _counterexample(t):
    a,b=t["frames"][0],t["frames"][-1]
    return (b["disagreement"]<a["disagreement"]-TOL
            and b["group_absolute_error"]>a["group_absolute_error"]+TOL)


def overview(r):
    summaries=[]
    for s in r["summaries"]:
        seeds=[t["seed"] for t in r["trials"] if t["status"]=="verified"
               and t["schedule"]==s["schedule"] and t["condition"]==s["condition"] and _counterexample(t)]
        summaries.append({**s,"counterexample_seeds":seeds})
    return {**{k:v for k,v in r.items() if k not in ("trials","summaries")},
            "summaries":summaries,
            "trial_index":[{"schedule":t["schedule"],"condition":t["condition"],"seed":t["seed"],
                            "status":t["status"],"counterexample":_counterexample(t) if t["status"]=="verified" else None}
                           for t in r["trials"]],
            "verification_layers": {
                "recorded_at_capture": (
                    "Per-trial verification objects written when the protocol originally ran "
                    "(belief recomputation vs independent reference)."
                ),
                "archive_inspection_now": (
                    "Seal/hash, protocol identity, trial inventory, frame metric consistency, "
                    "and aggregate summary recomputation while loading — no simulation rerun."
                ),
                "still_unverified": (
                    "Historical authenticity of execution environment; bit-identical RNG across "
                    "platforms; empirical validity for real human groups."
                ),
            },
            "archive_check":"seal, fixed protocol, recorded frame metrics and aggregate consistency checked; no simulation rerun",
            "authenticity":"content integrity only; execution provenance is recorded, not independently authenticated"}


def trial(r,schedule,condition,seed):
    return next((t for t in r["trials"] if (t["schedule"],t["condition"],t["seed"])==(schedule,condition,seed)),None)
