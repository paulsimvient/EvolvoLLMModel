"""Read-only evidence ledger for two historical standalone mathematics runs.

Parse observed log entries and reconcile them with archived checkpoint metadata.
No candidate code execution, new generation, training or control integration.
"""
from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path
from typing import Any

from evostrategy.studio.paths import ROOT
from evostrategy.studio.lineage_inventory import inventory

LOGS = {
    "openevolve_diff_run": "openevolve_20261204_133550.log",
    "openevolve_full_rewrite_run": "openevolve_20261204_133715.log",
}
MAX_LOG_BYTES = 1_000_000
PROCESS = re.compile(r"^.+? - openevolve\.process_parallel - (?:INFO|WARNING|ERROR) - (.*)$")
PLANNED = re.compile(r"Starting process-based evolution from iteration (\d+) for (\d+) iterations \(total: (\d+)\)")
TOKEN_TAIL = r"\| tokens: (\d+) \(prompt: (\d+), completion: (\d+)\)$"
CANDIDATE = re.compile(r"Iteration (\d+): Program ([\w-]+) \(parent: ([\w-]+)\) completed in (\d+(?:\.\d+)?)s "+TOKEN_TAIL)
FAILURE = re.compile(r"Iteration (\d+) error \[([^\]]+)\]: (.*?) "+TOKEN_TAIL)
TOTAL = re.compile(r".*Total LLM Token Usage \((\d+) calls\): total_tokens=(\d+) \(prompt_tokens=(\d+), completion_tokens=(\d+)\)")
BASELINE = re.compile(r"^.+? - openevolve\.evaluator - INFO - Evaluated program ([\w-]+) in (\d+(?:\.\d+)?)s: (.*)$")


def _tokens(total, prompt, completion):
    return {"total":int(total),"prompt":int(prompt),"completion":int(completion)}


def parse_log(text: str) -> dict[str, Any]:
    attempts=[]
    issues=[]
    plan=None
    totals=None
    baseline=[]
    active=None
    completion_observed=False
    for number,line in enumerate(text.splitlines(),1):
        initial=BASELINE.fullmatch(line)
        if initial:
            pid,seconds,metrics=initial.groups()
            baseline.append({"program_id":pid,"reported_duration_s":float(seconds),
                             "recorded_metrics_text":metrics,"line":number})
        match=PROCESS.fullmatch(line)
        if not match:
            continue
        message=match.group(1)
        planned=PLANNED.fullmatch(message)
        if planned:
            if plan is not None:
                issues.append("multiple iteration-plan entries")
            first,count,end=map(int,planned.groups())
            plan={"first_iteration":first,"attempt_count":count,"reported_total":end,"line":number}
            continue
        candidate=CANDIDATE.fullmatch(message)
        failed=FAILURE.fullmatch(message)
        if candidate or failed:
            if candidate:
                iteration,pid,parent,seconds,total,prompt,completion=candidate.groups()
                record={"iteration":int(iteration),"kind":"candidate_recorded","program_id":pid,
                        "parent_id":parent,"reported_iteration_duration_s":float(seconds),
                        "generation_error":None,"generation_error_type":None}
            else:
                iteration,mode,error,total,prompt,completion=failed.groups()
                record={"iteration":int(iteration),"kind":"generation_failed","program_id":None,
                        "parent_id":None,"reported_iteration_duration_s":None,
                        "generation_error":error,"generation_error_type":mode}
            record.update({"tokens":_tokens(total,prompt,completion),"line":number,
                           "evaluation_line":None,"recorded_metrics_text":None})
            attempts.append(record)
            active=record if candidate else None
            if record["tokens"]["total"]!=record["tokens"]["prompt"]+record["tokens"]["completion"]:
                issues.append(f"token arithmetic mismatch at line {number}")
            continue
        if message.startswith("Metrics: "):
            if active is None:
                issues.append(f"unassociated evaluation line {number}")
            elif active["evaluation_line"] is not None:
                issues.append(f"duplicate evaluation line {number}")
            else:
                active["evaluation_line"]=number
                active["recorded_metrics_text"]=message[len("Metrics: "):]
            continue
        total=TOTAL.fullmatch(message)
        if total:
            if totals is not None:
                issues.append("multiple token-summary entries")
            calls,all_tokens,prompt,completion=total.groups()
            totals={"reported_calls":int(calls),**_tokens(all_tokens,prompt,completion),"line":number}
            continue
        if "Evolution completed - " in message:
            completion_observed=True
        if message.startswith("Iteration ") and (" error " in message or ": Program " in message):
            issues.append(f"unrecognized attempt entry at line {number}")
    observed=[a["iteration"] for a in attempts]
    if plan is None:
        issues.append("iteration plan not recorded")
    elif plan["attempt_count"]>10_000 or observed!=list(range(plan["first_iteration"],plan["first_iteration"]+plan["attempt_count"])):
        issues.append("attempt sequence does not reconcile with recorded plan")
    if not completion_observed:
        issues.append("run completion not observed")
    sums={k:sum(a["tokens"][k] for a in attempts) for k in ("total","prompt","completion")}
    if totals is None:
        issues.append("run token summary not recorded")
    elif any(totals[k]!=sums[k] for k in sums) or totals["reported_calls"]!=len(attempts):
        issues.append("attempt tokens or count differ from reported run summary")
    if len(baseline)!=1:
        issues.append("expected one recorded baseline evaluation")
    for a in attempts:
        if a["kind"]=="candidate_recorded" and a["evaluation_line"] is None:
            issues.append(f"candidate evaluation missing in log at iteration {a['iteration']}")
    return {"plan":plan,"attempts":attempts,"baseline_evaluations":baseline,
            "reported_token_summary":totals,"summed_attempt_tokens":sums,
            "completion_observed":completion_observed,"issues":issues}


def _metric_issues(text: str, metrics: Any) -> list[str]:
    if not isinstance(metrics, dict):
        return ["checkpoint metrics absent"]
    # The archived logs print four-decimal numeric fields; error is the final
    # free-text field. Compare every recorded key, not the success flag alone.
    numeric, sep, diagnostic = text.partition(", error=")
    fields = {}
    for item in numeric.split(", "):
        m = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_]*)=(-?\d+\.\d{4})", item)
        if not m or m.group(1) in fields:
            return ["unrecognized or duplicate logged metric"]
        fields[m.group(1)] = float(m.group(2))
    expected = {k for k in metrics if k != "error"}
    issues = []
    if set(fields) != expected:
        issues.append("logged metric keys differ from checkpoint")
    for k,v in fields.items():
        actual = metrics.get(k)
        if type(actual) not in (int,float) or not math.isfinite(actual) or abs(v-actual)>0.00005+1e-12:
            issues.append("logged metric differs: "+k)
    if (diagnostic if sep else None) != metrics.get("error"):
        issues.append("recorded diagnostic differs")
    return issues


def reconcile(parsed: dict, programs: list[dict]) -> dict:
    issues=list(parsed["issues"])
    by_id={p["program_id"]:p for p in programs}
    linked=set()
    for baseline in parsed["baseline_evaluations"]:
        p=by_id.get(baseline["program_id"])
        if not p or p.get("parent_id") is not None or p.get("conflicts"):
            issues.append("baseline checkpoint absent or ambiguous")
        else:
            linked.add(p["program_id"])
            issues.extend("baseline: "+x for x in _metric_issues(baseline["recorded_metrics_text"],p.get("metrics")))
    for a in parsed["attempts"]:
        a["checkpoint_status"]="not_applicable"
        a["recorded_evaluation_status"]=None
        a["evaluation_diagnostic"]=None
        if a["kind"]!="candidate_recorded":
            continue
        p=by_id.get(a["program_id"])
        if not p:
            a["checkpoint_status"]="missing"
            issues.append(f"candidate absent from checkpoints at iteration {a['iteration']}")
            continue
        linked.add(p["program_id"])
        if p.get("conflicts") or p.get("parent_id")!=a["parent_id"] or p.get("iteration_found")!=a["iteration"]:
            a["checkpoint_status"]="conflict"
            issues.append(f"candidate identity or checkpoint conflict at iteration {a['iteration']}")
            continue
        a["checkpoint_status"]="matched_identity"
        a["recorded_evaluation_status"]=p.get("evaluation_status")
        a["evaluation_diagnostic"]=p.get("evaluation_diagnostic")
        differences = _metric_issues(a["recorded_metrics_text"] or "", p.get("metrics"))
        if differences:
            issues.extend(f"iteration {a['iteration']}: {x}" for x in differences)
            a["checkpoint_status"]="conflict"
    unlinked=sorted(set(by_id)-linked)
    if unlinked:
        issues.append("checkpoint program identities not linked to observed log entries")
    parsed["issues"]=issues
    parsed["unlinked_checkpoint_program_ids"]=unlinked
    parsed["status"]="reconciled" if not issues else "incomplete_or_conflicting"
    return parsed


def historical_attempts(run: str) -> dict:
    if run not in LOGS:
        raise ValueError("unsupported standalone mathematical run")
    rel=Path("artifacts")/"phase0"/run/"logs"/LOGS[run]
    path=ROOT/rel
    try:
        if not path.resolve().is_relative_to(ROOT.resolve()) or path.is_symlink() or path.stat().st_size>MAX_LOG_BYTES:
            raise ValueError("log outside permitted archive or too large")
        raw=path.read_bytes()
        if len(raw)>MAX_LOG_BYTES:
            raise ValueError("log too large")
        parsed=parse_log(raw.decode("utf-8"))
    except (OSError,UnicodeError,ValueError) as exc:
        return {"run":run,"status":"unavailable","source_executed":False,
                "attempts":[],"issues":[str(exc)],"log_path":str(rel)}
    inv=inventory(run_filter=run)
    result=reconcile(parsed,inv["programs"])
    log_sha=hashlib.sha256(raw).hexdigest()
    sources=inv["evaluator_provenance"].get(run,{}).get("sources",[])
    if not sources or sources[0].get("sha256")!=log_sha:
        result["issues"].append("log changed during evidence scan")
        result["status"]="incomplete_or_conflicting"
    if inv["malformed_artifacts"]:
        result["issues"].append("malformed checkpoint observations")
        result["status"]="incomplete_or_conflicting"
    return {"run":run,"protocol":"historical_math_attempts_v1","source_executed":False,
            "snapshot_id":inv["snapshot_id"],
            "log_path":str(rel),"log_sha256":hashlib.sha256(raw).hexdigest(),
            "scope":"historical log and checkpoint metadata reconciliation only",
            "limitations":["No program source executed; no historical execution authenticity established.",
                           "Reported iteration duration includes unspecified work; not isolated LLM or evaluator latency.",
                           "Generation failures do not have candidate source or an evaluation score.",
                           "Checkpoint match establishes identity and rounded logged metric consistency, not evaluator equivalence.",
                           "Token counts are historical reported usage, not independently measured or a cost estimate."],
            **result}
