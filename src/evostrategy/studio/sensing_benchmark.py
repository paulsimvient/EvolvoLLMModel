"""Fixed, offline synthetic instrument benchmark, not a robot controller.

Eight stationary virtual instruments measure a common constant temperature.
No physical coordinates, motion, inter-robot commands, adaptive behavior,
hardware interface, or linkage to geographical or generated-code systems.
"""
from __future__ import annotations

import math
import random
import uuid
from statistics import fmean
from pathlib import Path

from evostrategy.studio.evidence_integrity import atomic_record, provenance
from evostrategy.studio.paths import ROOT

PROTOCOL = "stationary_instrument_agreement_v1"
SEEDS = tuple(range(32))
CHANNELS = 8
SAMPLES = 16
REFERENCE_C = 22.0
SIGMA_C = 1.0
CONDITIONS = {"independent": 0.0, "common_mode": 0.75}
ARCHIVE = ROOT / "artifacts" / "studio" / "sensing-benchmark"
TOLERANCE = 1e-10


def run_protocol() -> dict:
    """Fixed matched-noise observations and offline arithmetic summaries."""
    trials = []
    for seed in SEEDS:
        rng = random.Random(seed)
        # Matched standard-normal draws for both conditions.
        draws = [(rng.gauss(0,1), [rng.gauss(0,1) for _ in range(CHANNELS)])
                 for _ in range(SAMPLES)]
        for condition,rho in CONDITIONS.items():
            frames=[]
            for index,(common,private) in enumerate(draws):
                readings=[REFERENCE_C+SIGMA_C*(math.sqrt(rho)*common+math.sqrt(1-rho)*z)
                          for z in private]
                pooled=fmean(readings)
                frames.append({"sample":index,"readings_c":readings,
                               "mean_c":pooled,"mean_error_c":pooled-REFERENCE_C})
            trials.append({"seed":seed,"condition":condition,"frames":frames})
    report={"protocol_id":PROTOCOL,"seeds":list(SEEDS),"samples_per_trial":SAMPLES,
            "channels":[f"S{i+1:02d}" for i in range(CHANNELS)],
            "reference_c":REFERENCE_C,"nominal_sensor_sigma_c":SIGMA_C,
            "conditions":[{"id":c,"nominal_pairwise_correlation":rho,
                          "theoretical_mean_rmse_c":SIGMA_C*math.sqrt(rho+(1-rho)/CHANNELS)}
                         for c,rho in CONDITIONS.items()],
            "trials":trials,"limitations":[
                "All temperatures and noise are synthetic; no calibrated physical sensors or robot dynamics.",
                "A single constant scalar reference; no navigation, spatial inference or control.",
                "Independent and common-mode Gaussian assumptions are fixed, not estimated from real measurements.",
                "The shared-noise comparison uses matched random draws; the sample RMSE is descriptive.",
                "Offline arithmetic means are not a robot coordination or command algorithm."]}
    report["summaries"]=summarize(report)
    report["verification"]=verify(report)
    return report


def summarize(report: dict) -> list[dict]:
    rows=[]
    for condition in CONDITIONS:
        frames=[f for t in report["trials"] if t["condition"]==condition for f in t["frames"]]
        ref=report["reference_c"]
        individual=[x-ref for f in frames for x in f["readings_c"]]
        pooled=[f["mean_c"]-ref for f in frames]
        rows.append({"condition":condition,"samples":len(frames),
                     "sensor_readings":len(individual),
                     "individual_rmse_c":math.sqrt(fmean(x*x for x in individual)),
                     "mean_rmse_c":math.sqrt(fmean(x*x for x in pooled)),
                     "mean_bias_c":fmean(pooled)})
    return rows


def verify(report: dict) -> dict:
    """Independently check completeness, exact observation replay and summaries.

    Uses scalar arithmetic and the same stdlib RNG semantics, not an independent
    RNG or empirical physical validation.
    """
    issues=[]
    checks=0
    maximum=0.
    def check(actual,expected,label):
        nonlocal checks,maximum
        checks+=1
        if type(actual) not in (float,int) or not math.isfinite(actual):
            issues.append(label+": nonfinite or invalid")
            return
        delta=abs(actual-expected)
        maximum=max(maximum,delta)
        if delta>TOLERANCE:
            issues.append(label+": discrepancy")
    try:
        if report["protocol_id"]!=PROTOCOL or report["seeds"]!=list(SEEDS) or report["samples_per_trial"]!=SAMPLES:
            issues.append("protocol identity mismatch")
        if report["channels"]!=[f"S{i+1:02d}" for i in range(CHANNELS)]:
            issues.append("channel identity mismatch")
        check(report["reference_c"],REFERENCE_C,"reference")
        check(report["nominal_sensor_sigma_c"],SIGMA_C,"sensor sigma")
        expected={(s,c) for s in SEEDS for c in CONDITIONS}
        seen=set()
        totals={c:{"individual":[],"pooled":[]} for c in CONDITIONS}
        for t in report["trials"]:
            seed,condition=t["seed"],t["condition"]
            key=(seed,condition)
            if type(seed) is not int or key not in expected or key in seen:
                issues.append("invalid or duplicate trial identity")
                continue
            seen.add(key)
            rho=CONDITIONS[condition]
            rng=random.Random(seed)
            if len(t["frames"])!=SAMPLES:
                issues.append("sample count mismatch")
            for i,f in enumerate(t["frames"]):
                common=rng.gauss(0,1)
                individual=[rng.gauss(0,1) for _ in range(CHANNELS)]
                if f["sample"]!=i or len(f["readings_c"])!=CHANNELS:
                    issues.append("incomplete or misidentified sample")
                    continue
                for j,(observed,z) in enumerate(zip(f["readings_c"],individual)):
                    predicted=22.0+math.sqrt(rho)*common+math.sqrt(1-rho)*z
                    check(observed,predicted,f"{seed}/{condition}/{i}/{j}")
                    totals[condition]["individual"].append(observed-22.)
                mean=math.fsum(f["readings_c"])/CHANNELS
                check(f["mean_c"],mean,"sample mean")
                check(f["mean_error_c"],mean-22.,"sample error")
                totals[condition]["pooled"].append(mean-22.)
        if seen!=expected or len(report["trials"])!=len(expected):
            issues.append("trial inventory incomplete")
        summaries={s["condition"]:s for s in report["summaries"]}
        if len(report["summaries"])!=len(CONDITIONS) or set(summaries)!=set(CONDITIONS):
            issues.append("summary identity mismatch")
        for c,v in totals.items():
            s=summaries[c]
            a,b=v["individual"],v["pooled"]
            if not a or not b or s["samples"]!=len(b) or s["sensor_readings"]!=len(a):
                issues.append("summary count mismatch")
                continue
            check(s["individual_rmse_c"],math.sqrt(math.fsum(x*x for x in a)/len(a)),"individual RMSE")
            check(s["mean_rmse_c"],math.sqrt(math.fsum(x*x for x in b)/len(b)),"mean RMSE")
            check(s["mean_bias_c"],math.fsum(b)/len(b),"mean bias")
        metadata={c["id"]:c for c in report["conditions"]}
        if len(report["conditions"])!=len(CONDITIONS) or set(metadata)!=set(CONDITIONS):
            issues.append("condition metadata mismatch")
        for c,rho in CONDITIONS.items():
            check(metadata[c]["nominal_pairwise_correlation"],rho,"correlation assumption")
            check(metadata[c]["theoretical_mean_rmse_c"],math.sqrt(rho+(1-rho)/8),"analytic RMSE")
    except (ValueError,TypeError,KeyError,IndexError,OverflowError,ZeroDivisionError) as exc:
        issues.append("malformed record: "+type(exc).__name__)
    return {"verified":not issues,"numerical_checks":checks,"max_abs_discrepancy":maximum,
            "tolerance":TOLERANCE,"issues":issues,
            "scope":"independent arithmetic and seeded replay; shared Python RNG; no physical validation"}


def record_protocol(root: Path | None = None) -> dict:
    report=run_protocol()
    rid="sensing-"+uuid.uuid4().hex
    return atomic_record(ARCHIVE if root is None else root,rid,
                         {"report_id":rid,**report,"provenance":provenance(ROOT)})


if __name__=="__main__":
    r=record_protocol()
    print("Sensing benchmark:",len(r["trials"]),"trials",
          sum(s["sensor_readings"] for s in r["summaries"]),"readings",
          "verification:",r["verification"])
    for s in r["summaries"]:
        print(s)
    print("Report:",r["report_id"],"SHA256:",r["content_sha256"])
    if not r["verification"]["verified"]:
        raise SystemExit(1)
