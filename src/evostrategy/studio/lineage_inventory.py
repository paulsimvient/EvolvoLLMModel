"""Increment 4 — read-only OpenEvolve program lineage inventory.

Does NOT import, compile-for-execution, or run archived program source.
Generated-code HOLD remains in force. Distinguishes OpenEvolve artifacts from
SciPy numerical solver populations.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
from evostrategy.studio.structural_diff import compare_source
from evostrategy.studio.historical_math_evidence import bounded_bytes, strict_json, provenance_inventory, scalar_check, MATH_LOGS
from collections import defaultdict
from pathlib import Path
from typing import Any

from evostrategy.studio.paths import ROOT

RUNS = (
    ROOT / "artifacts" / "phase0" / "openevolve_full_rewrite_run",
    ROOT / "artifacts" / "phase0" / "openevolve_diff_run",
    ROOT / "artifacts" / "phase0_1" / "openevolve_mpe2_run",
)

EVAL_SUCCESSFUL = "successful"
EVAL_FAILED = "failed"
EVAL_PARTIAL = "partial"
EVAL_UNKNOWN = "unknown"
EVAL_NOT_EVALUATED = "not_evaluated"


class SnapshotChanged(ValueError):
    """Requested observed archive content no longer matches."""


def inventory(*, run_filter: str | None = None, eval_filter: str | None = None, _captured: dict | None = None) -> dict[str, Any]:
    """Scan native OpenEvolve checkpoints; dedupe program identities; report conflicts."""
    observations: list[dict[str, Any]] = []
    best_pointers: list[dict[str, Any]] = []
    malformed: list[dict[str, Any]] = []

    for run in RUNS:
        if not run.is_dir():
            continue
        if run_filter and run.name != run_filter:
            continue
        for prog in sorted(run.glob("checkpoints/checkpoint_*/programs/*.json")):
            rec = _safe_program_observation(run, prog, _captured=_captured)
            if rec.get("malformed"):
                malformed.append(rec)
            else:
                observations.append(rec)
        best_info = run / "best" / "best_program_info.json"
        if best_info.is_file():
            best_pointers.append(_best_pointer(run, best_info))

    by_id: dict[tuple[str,str], list[dict[str, Any]]] = defaultdict(list)
    for obs in observations:
        pid = obs.get("program_id")
        if isinstance(pid, str) and pid:
            by_id[(obs['run'],pid)].append(obs)

    programs: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    for (run_name,pid), obs_list in sorted(by_id.items()):
        unique = _dedupe_program(pid, obs_list)
        programs.append(unique)
        if unique.get("conflicts"):
            conflicts.append(
                {
                    "program_id": pid,
                    "run": run_name,
                    "conflict_fields": unique["conflicts"],
                    "observation_count": len(obs_list),
                }
            )

    missing_parents = _missing_parent_refs(programs)
    all_programs = programs
    if eval_filter:
        programs = [p for p in programs if p.get("evaluation_status") == eval_filter]

    provenance = {r.name: provenance_inventory(r.name) for r in RUNS if r.name in MATH_LOGS and r.is_dir() and (not run_filter or r.name == run_filter)}
    # Bind the unfiltered observed scope, including every observation and known
    # provenance file. No assertion of an atomic filesystem transaction.
    manifest = {"run_filter": run_filter or "", "observations": [(o["run"], o["checkpoint"], o["program_id"], o["artifact_sha256"]) for o in observations], "malformed": malformed, "best_pointers": best_pointers, "provenance": provenance}
    snapshot_id = hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    return {
        "snapshot_id": snapshot_id,
        "snapshot_scope": run_filter or "",
        "snapshot_semantics": "content identity of observed scan, not an atomic filesystem transaction or authenticity proof",
        "evaluator_provenance": provenance,
        "workspace": "Program lineage",
        "read_only": True,
        "source_execution": "HOLD — program source is not executed, imported, or compiled for execution",
        "coupled_to_maritime": False,
        "coupled_to_entity_control": False,
        "kind": "openevolve_program_lineage",
        "not_numerical_solver_population": True,
        "runs_scanned": [str(r) for r in RUNS if r.is_dir() and (not run_filter or r.name==run_filter)],
        "available_runs": [r.name for r in RUNS if r.is_dir()],
        "observation_count": len(observations),
        "unique_program_count": len(by_id),
        "program_count": len(programs),
        "repeated_checkpoint_membership_count": sum(
            1 for p in all_programs if len(p.get("checkpoint_membership") or []) > 1
        ),
        "programs": programs,
        "best_pointers": best_pointers,
        "malformed_artifacts": malformed,
        "conflicts": conflicts,
        "missing_parents": missing_parents,
        "evaluation_status_values": [
            EVAL_SUCCESSFUL,
            EVAL_FAILED,
            EVAL_PARTIAL,
            EVAL_UNKNOWN,
            EVAL_NOT_EVALUATED,
        ],
        "filters_applied": {"run": run_filter, "evaluation_status": eval_filter},
        "blocker": (
            None
            if observations or best_pointers
            else "No OpenEvolve checkpoint artifacts found under artifacts/phase0*."
        ),
    }


def get_program(program_id: str, *, run: str | None = None, snapshot_id: str | None = None, snapshot_scope: str | None = None) -> dict[str, Any] | None:
    """Read detail from the same captured bytes as the observed inventory."""
    captured: dict = {}
    scope = (snapshot_scope or None) if snapshot_id is not None else run
    inv = inventory(run_filter=scope, _captured=captured)
    if snapshot_id is not None and inv["snapshot_id"] != snapshot_id:
        raise SnapshotChanged("Archive changed; refresh evidence before selecting a program.")
    matches = [p for p in inv["programs"] if p.get("program_id") == program_id and (run is None or p.get("run") == run)]
    if len(matches)!=1:
        return None
    match=matches[0]
    # Conflicting source/metrics records cannot support a canonical comparison.
    # Attach source from first readable observation path (not executed).
    source_path = match.get("canonical_source_path")
    code = ""
    raw: dict[str, Any] = {}
    if source_path:
        raw = captured.get(source_path, {})
        if raw.get("id") != program_id:
            return {**match, "load_error": "captured source unavailable or mismatched", "snapshot_id": inv["snapshot_id"], "source_executed": False}
        code = raw.get("code") if isinstance(raw.get("code"), str) else ""
    structural = structural_analysis(code)
    parent_id = match.get("parent_id")
    parent_code = None
    parent_diff = None
    parent = None
    structural_comparison = None
    if parent_id:
        parent = next((p for p in inv["programs"] if p.get("program_id") == parent_id and p.get("run")==match.get("run")), None)
        if parent and (parent.get("conflicts") or match.get("conflicts")):
            parent_diff={"error":"conflicting archive observations; comparison withheld"}
        elif parent and parent.get("canonical_source_path"):
            pdata = captured.get(parent["canonical_source_path"], {})
            if pdata.get("id") != parent_id or not isinstance(pdata.get("code"), str) or not isinstance(raw.get("code"), str):
                parent_diff = {"error": "captured parent or child source unavailable"}
            else:
                parent_code = pdata["code"]
                parent_diff = _unified_diff_summary(parent_code, code)
                if match.get("run") in MATH_LOGS:
                    structural_comparison = compare_source(parent_code, code)
        else:
            parent_diff = {"error": "missing_parent", "parent_id": parent_id}

    descendants = [
        p["program_id"]
        for p in inv["programs"]
        if p.get("parent_id") == program_id and p.get("run")==match.get("run")
    ]

    metrics = match.get("metrics") if isinstance(match.get("metrics"), dict) else {}
    parent_metrics = None
    if parent_id:
        parent = next((p for p in inv["programs"] if p.get("program_id") == parent_id and p.get("run")==match.get("run")), None)
        if parent and isinstance(parent.get("metrics"), dict):
            parent_metrics = parent.get("metrics")

    recorded_improvement = _recorded_objective_improvement(metrics, parent_metrics)
    if match.get("conflicts") or (parent and parent.get("conflicts")):
        recorded_improvement={"status":"unknown","evidence":"conflicting_archive_observations"}

    # Benchmark / experiment identity from run path — do not rank across runs.
    run_name = match.get("run")
    return {
        **match,
        "snapshot_id": inv["snapshot_id"],
        "snapshot_scope": inv["snapshot_scope"],
        "evaluator_provenance": inv["evaluator_provenance"].get(run_name, {"status":"outside_standalone_mathematical_scope"}),
        "scalar_verification": scalar_check(raw, run_name, conflicting=bool(match.get("conflicts"))),
        "code": code,
        "code_rendering": "text_escaped_by_client — server returns raw string as JSON text; do not eval",
        "source_generation": {
            "iteration_found": match.get("iteration_found"),
            "generation": match.get("generation"),
            "run": run_name,
            "checkpoint_membership": match.get("checkpoint_membership"),
        },
        "parse_status": structural.get("parse_status"),
        "recorded_execution_status": {
            "source_executed_in_studio": False,
            "hold": "HOLD — archived source is inert text; not imported, compiled, or run",
            "archive_runs_successfully_field": (
                metrics.get("runs_successfully") if isinstance(metrics, dict) else None
            ),
            "note": (
                "Archive runs_successfully is recorded OpenEvolve evaluator evidence, "
                "not Studio execution."
            ),
        },
        "recorded_evaluation_status": match.get("evaluation_status"),
        "recorded_objective_improvement": recorded_improvement,
        "independent_validation_status": {
            "status": "not_performed_in_studio",
            "note": (
                "Studio does not re-execute programs. Successful recorded evaluation "
                "does not establish improvement or independent validation."
            ),
        },
        "benchmark_separation": {
            "run": run_name,
            "ranking_across_runs": "forbidden — incompatible objectives must not be ranked together",
        },
        "structural_analysis": structural,
        "native_openevolve_complexity": match.get("complexity"),
        "native_openevolve_diversity": match.get("diversity"),
        "structural_vs_native_note": (
            "Independently calculated AST/structural measurements are distinct from "
            "native OpenEvolve complexity/diversity metadata. Neither is a measure of intelligence."
        ),
        "parent_id": parent_id,
        "descendants": descendants,
        "parent_source_diff": parent_diff,
        "structural_comparison": structural_comparison,
        "parent_code_present": parent_code is not None,
        "source_executed": False,
        "raw_keys": sorted(raw.keys()) if isinstance(raw, dict) else [],
    }


def lineage_graph(*, run_filter: str | None = None, eval_filter: str | None = None) -> dict[str, Any]:
    """Nodes on the native iteration axis with recorded parent edges only."""
    inv = inventory(run_filter=run_filter, eval_filter=eval_filter)
    return graph_from_inventory(inv)


def graph_from_inventory(inv: dict[str, Any]) -> dict[str, Any]:
    nodes = []
    edges = []
    ids = {(p["run"],p["program_id"]) for p in inv["programs"]}
    missing={(m["run"],m["parent_id"]) for m in inv["missing_parents"]}
    for p in inv["programs"]:
        nodes.append(
            {
                "program_id": p["program_id"],
                "run": p.get("run"),
                "iteration_found": p.get("iteration_found"),
                "generation": p.get("generation"),
                "evaluation_status": p.get("evaluation_status"),
                "checkpoint_membership": p.get("checkpoint_membership"),
            }
        )
        parent = p.get("parent_id")
        if parent:
            edges.append(
                {
                    "run":p["run"],
                    "parent_id": parent,
                    "child_id": p["program_id"],
                    "parent_present": (p["run"],parent) in ids,
                    "relationship": "missing_parent" if (p["run"],parent) in missing else "recorded" if (p["run"],parent) in ids else "parent_filtered",
                }
            )
    return {
        "snapshot_id": inv["snapshot_id"],
        "kind": "openevolve_program_lineage_graph",
        "source_executed": False,
        "nodes": nodes,
        "edges": edges,
        "missing_parents": inv["missing_parents"],
        "note": "No generations or descendants are manufactured beyond recorded parent_id links.",
    }


def _recorded_objective_improvement(
    child_metrics: Any, parent_metrics: Any
) -> dict[str, Any]:
    """Compare recorded scores only — success ≠ improvement."""
    if not isinstance(child_metrics, dict):
        return {
            "status": "unknown",
            "evidence": "child_metrics_absent",
            "note": "Successful evaluation does not establish improvement.",
        }
    if classify_evaluation(child_metrics)["evaluation_status"]!=EVAL_SUCCESSFUL or classify_evaluation(parent_metrics)["evaluation_status"]!=EVAL_SUCCESSFUL:
        return {"status":"not_comparable","evidence":"both_successful_evaluations_required","note":"Failed or missing evaluations are not algorithm-quality measurements."}
    child_score = child_metrics.get("combined_score")
    if child_score is None:
        return {
            "status": "unknown",
            "evidence": "combined_score_absent",
            "note": "Successful evaluation does not establish improvement.",
        }
    if not isinstance(parent_metrics, dict) or parent_metrics.get("combined_score") is None:
        return {
            "status": "unknown",
            "evidence": "parent_score_absent",
            "child_combined_score": child_score,
            "note": "Cannot claim improvement without a recorded parent score.",
        }
    parent_score = parent_metrics.get("combined_score")
    try:
        if type(child_score) not in (float,int) or type(parent_score) not in (float,int) or not math.isfinite(child_score) or not math.isfinite(parent_score):
            raise ValueError("nonfinite or invalid score")
        delta = float(child_score) - float(parent_score)
    except (TypeError, ValueError):
        return {
            "status": "unknown",
            "evidence": "non_numeric_scores",
            "note": "Successful evaluation does not establish improvement.",
        }
    return {
        "status": "recorded_score_difference_only",
        "evidence": "evaluator_protocol_comparability_not_independently_established",
        "child_combined_score": float(child_score),
        "parent_combined_score": float(parent_score),
        "delta_combined_score": delta,
        "note": (
            "Delta of recorded combined_score only — not an independent validation, "
            "and not comparable across incompatible benchmarks/runs."
        ),
    }


def structural_analysis(code: str) -> dict[str, Any]:
    """Static characteristics without executing source."""
    out: dict[str, Any] = {
        "source_length_chars": len(code),
        "function_count": None,
        "branch_count": None,
        "loop_count": None,
        "ast_node_count": None,
        "parse_status": "empty" if not code else "pending",
        "not_a_measure_of_intelligence": True,
    }
    if not code:
        return out
    if len(code)>100_000:
        out["parse_status"]="source_limit"
        return out
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError, RecursionError, OverflowError) as e:
        out["parse_status"] = "parse_error"
        out["parse_error"] = str(e)
        return out

    funcs = 0
    branches = 0
    loops = 0
    nodes = 0
    for node in ast.walk(tree):
        nodes += 1
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            funcs += 1
        if isinstance(node, (ast.If, ast.IfExp, ast.Match)):
            branches += 1
        if isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            loops += 1
    out.update(
        {
            "parse_status": "ok",
            "function_count": funcs,
            "branch_count": branches,
            "loop_count": loops,
            "ast_node_count": nodes,
        }
    )
    return out


def classify_evaluation(metrics: Any) -> dict[str, Any]:
    """Explicit evaluation evidence classification — missing success is not success."""
    if metrics is None:
        return {
            "evaluation_status": EVAL_NOT_EVALUATED,
            "evidence": "metrics_absent",
        }
    if not isinstance(metrics, dict):
        return {
            "evaluation_status": EVAL_UNKNOWN,
            "evidence": f"metrics_type_{type(metrics).__name__}",
        }
    if not metrics:
        return {
            "evaluation_status": EVAL_NOT_EVALUATED,
            "evidence": "metrics_empty",
        }

    rs = metrics.get("runs_successfully")
    error = metrics.get("error")
    has_scores = any(
        k in metrics for k in ("combined_score", "value_score", "distance_score", "score")
    )

    if rs is None and error is None and not has_scores:
        return {
            "evaluation_status": EVAL_NOT_EVALUATED,
            "evidence": "no_success_or_score_fields",
            "metrics": metrics,
        }
    if rs is None:
        return {
            "evaluation_status": EVAL_UNKNOWN,
            "evidence": "success_metadata_missing",
            "metrics": metrics,
            "diagnostic": error,
        }
    try:
        rs_f = float(rs)
    except (TypeError, ValueError):
        return {
            "evaluation_status": EVAL_UNKNOWN,
            "evidence": "runs_successfully_non_numeric",
            "metrics": metrics,
        }

    if not math.isfinite(rs_f) or rs_f<0 or rs_f>1 or (error and rs_f==1):
        return {"evaluation_status":EVAL_UNKNOWN,"evidence":"invalid_or_conflicting_success_metadata","metrics":metrics,"diagnostic":error}
    if rs_f >= 1.0:
        status = EVAL_SUCCESSFUL
        evidence = "runs_successfully>=1"
    elif rs_f <= 0.0:
        status = EVAL_FAILED
        evidence = "runs_successfully<=0"
    else:
        status = EVAL_PARTIAL
        evidence = "0<runs_successfully<1"

    return {
        "evaluation_status": status,
        "evidence": evidence,
        "metrics": metrics,
        "diagnostic": error,
        "failed_evaluation_retained": status in (EVAL_FAILED, EVAL_PARTIAL),
    }


def _safe_program_observation(run: Path, path: Path, *, _captured: dict | None = None) -> dict[str, Any]:
    try:
        payload = bounded_bytes(path, run)
        raw = strict_json(payload)
    except (OSError, ValueError, UnicodeError, RecursionError) as e:
        return {
            "malformed": True,
            "run": run.name,
            "path": str(path),
            "error": str(e),
            "source_executed": False,
        }
    if not isinstance(raw, dict):
        return {
            "malformed": True,
            "run": run.name,
            "path": str(path),
            "error": f"JSON root must be object, got {type(raw).__name__}",
            "source_executed": False,
        }

    if not isinstance(raw.get("id"),str) or not raw["id"] or raw["id"]!=path.stem:
        return {"malformed":True,"run":run.name,"path":str(path),"error":"missing or mismatched native program identity","source_executed":False}
    code = raw.get("code")
    if code is not None and not isinstance(code, str):
        return {
            "malformed": True,
            "run": run.name,
            "path": str(path),
            "error": f"code must be string, got {type(code).__name__}",
            "source_executed": False,
        }
    code_s = code or ""
    metrics = raw.get("metrics")
    eval_info = classify_evaluation(metrics)
    parent = raw.get("parent_id")
    if parent is not None and not isinstance(parent, str):
        parent = str(parent)

    if _captured is not None:
        _captured[str(path)] = raw
    return {
        "kind": "program_observation",
        "malformed": False,
        "run": run.name,
        "program_id": raw.get("id") if isinstance(raw.get("id"), str) else None,
        "parent_id": parent,
        "iteration_found": raw.get("iteration_found"),
        "generation": raw.get("generation"),
        "checkpoint": path.parent.parent.name,
        "metrics": metrics if isinstance(metrics, dict) else metrics,
        "evaluation_status": eval_info["evaluation_status"],
        "evaluation_evidence": eval_info.get("evidence"),
        "evaluation_diagnostic": eval_info.get("diagnostic"),
        "failed_evaluation": eval_info["evaluation_status"]
        in (EVAL_FAILED, EVAL_PARTIAL),
        "complexity": raw.get("complexity"),
        "diversity": raw.get("diversity"),
        "language": raw.get("language"),
        "changes_description": raw.get("changes_description") or None,
        "point_artifact_sha256": hashlib.sha256(raw["artifacts_json"].encode()).hexdigest() if isinstance(raw.get("artifacts_json"), str) else None,
        "code_sha256": hashlib.sha256(code_s.encode("utf-8")).hexdigest() if code_s else None,
        "code_length": len(code_s),
        "artifact_sha256": hashlib.sha256(payload).hexdigest(),
        "source_path": str(path),
        "source_executed": False,
        "structural_preview": structural_analysis(code_s),
    }


def _dedupe_program(pid: str, obs_list: list[dict[str, Any]]) -> dict[str, Any]:
    """Merge repeated checkpoint observations for one program id; detect conflicts."""
    conflict_fields: list[str] = []
    def _values(key: str) -> set[str]:
        vals = set()
        for o in obs_list:
            v = o.get(key)
            vals.add(json.dumps(v, sort_keys=True, default=str))
        return vals

    for key in (
        "code_sha256",
        "parent_id",
        "iteration_found",
        "generation",
        "evaluation_status",
        "metrics",
        "point_artifact_sha256",
        "complexity",
        "diversity",
    ):
        if len(_values(key)) > 1:
            conflict_fields.append(key)

    # Prefer earliest checkpoint name as canonical for path; keep all membership.
    ordered = sorted(obs_list, key=lambda o: (str(o.get("checkpoint") or ""), str(o.get("source_path"))))
    base = dict(ordered[0])
    base["kind"] = "program"
    base["program_id"] = pid
    base["checkpoint_membership"] = [
        {
            "checkpoint": o.get("checkpoint"),
            "run": o.get("run"),
            "source_path": o.get("source_path"),
            "artifact_sha256": o.get("artifact_sha256"),
            "evaluation_status": o.get("evaluation_status"),
        }
        for o in ordered
    ]
    base["observation_count"] = len(obs_list)
    base["canonical_source_path"] = base.get("source_path")
    base["conflicts"] = conflict_fields or None
    # Collect evaluation history across observations
    base["evaluation_history"] = [
        {
            "checkpoint": o.get("checkpoint"),
            "evaluation_status": o.get("evaluation_status"),
            "evidence": o.get("evaluation_evidence"),
            "diagnostic": o.get("evaluation_diagnostic"),
            "metrics": o.get("metrics"),
        }
        for o in ordered
    ]
    base.pop("malformed", None)
    return base


def _missing_parent_refs(programs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ids = {(p.get("run"),p.get("program_id")) for p in programs if p.get("program_id")}
    missing = []
    for p in programs:
        parent = p.get("parent_id")
        if parent and (p.get("run"),parent) not in ids:
            missing.append(
                {
                    "program_id": p.get("program_id"),
                    "parent_id": parent,
                    "run": p.get("run"),
                }
            )
    return missing


def _best_pointer(run: Path, path: Path) -> dict[str, Any]:
    try:
        payload = bounded_bytes(path, run)
        info = strict_json(payload)
    except (OSError, ValueError, UnicodeError, RecursionError) as e:
        return {
            "kind": "best_pointer",
            "run": run.name,
            "path": str(path),
            "malformed": True,
            "error": str(e),
            "source_executed": False,
        }
    return {
        "kind": "best_pointer",
        "run": run.name,
        "path": str(path),
        "info": info if isinstance(info, dict) else {"_non_object": True, "value": info},
        "artifact_sha256": hashlib.sha256(payload).hexdigest(),
        "source_executed": False,
    }


def _unified_diff_summary(a: str, b: str) -> dict[str, Any]:
    import difflib

    if len(a)>100_000 or len(b)>100_000 or max(len(a.splitlines()),len(b.splitlines()))>4000:
        return {"error":"source exceeds bounded diff limits"}
    lines = list(
        difflib.unified_diff(
            a.splitlines(),
            b.splitlines(),
            fromfile="parent",
            tofile="child",
            lineterm="",
            n=3,
        )
    )
    return {
        "diff_line_count": len(lines),
        "diff": "\n".join(lines[:400]),
        "truncated": len(lines) > 400,
        "identical": a == b,
    }


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()
