"""Increment 4 — read-only OpenEvolve program lineage inventory.

Does NOT import, compile-for-execution, or run archived program source.
Generated-code HOLD remains in force. Distinguishes OpenEvolve artifacts from
SciPy numerical solver populations.
"""
from __future__ import annotations

import ast
import hashlib
import json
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


def inventory(*, run_filter: str | None = None, eval_filter: str | None = None) -> dict[str, Any]:
    """Scan native OpenEvolve checkpoints; dedupe program identities; report conflicts."""
    observations: list[dict[str, Any]] = []
    best_pointers: list[dict[str, Any]] = []
    malformed: list[dict[str, Any]] = []

    for run in RUNS:
        if not run.is_dir():
            continue
        if run_filter and run.name != run_filter and run_filter not in str(run):
            continue
        for prog in sorted(run.glob("checkpoints/checkpoint_*/programs/*.json")):
            rec = _safe_program_observation(run, prog)
            if rec.get("malformed"):
                malformed.append(rec)
            else:
                observations.append(rec)
        best_info = run / "best" / "best_program_info.json"
        if best_info.is_file():
            best_pointers.append(_best_pointer(run, best_info))

    by_id: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for obs in observations:
        pid = obs.get("program_id")
        if isinstance(pid, str) and pid:
            by_id[pid].append(obs)

    programs: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    for pid, obs_list in sorted(by_id.items()):
        unique = _dedupe_program(pid, obs_list)
        programs.append(unique)
        if unique.get("conflicts"):
            conflicts.append(
                {
                    "program_id": pid,
                    "conflict_fields": unique["conflicts"],
                    "observation_count": len(obs_list),
                }
            )

    missing_parents = _missing_parent_refs(programs)
    if eval_filter:
        programs = [p for p in programs if p.get("evaluation_status") == eval_filter]

    return {
        "workspace": "Program lineage",
        "read_only": True,
        "source_execution": "HOLD — program source is not executed, imported, or compiled for execution",
        "coupled_to_maritime": False,
        "coupled_to_entity_control": False,
        "kind": "openevolve_program_lineage",
        "not_numerical_solver_population": True,
        "runs_scanned": [str(r) for r in RUNS if r.is_dir()],
        "observation_count": len(observations),
        "unique_program_count": len(by_id),
        "program_count": len(programs),
        "repeated_checkpoint_membership_count": sum(
            1 for p in programs if len(p.get("checkpoint_membership") or []) > 1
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


def get_program(program_id: str, *, run: str | None = None) -> dict[str, Any] | None:
    """Load a deduplicated program record including source text (untrusted) and analysis."""
    inv = inventory(run_filter=run)
    match = next((p for p in inv["programs"] if p.get("program_id") == program_id), None)
    if match is None:
        return None
    # Attach source from first readable observation path (not executed).
    source_path = match.get("canonical_source_path")
    code = ""
    raw: dict[str, Any] = {}
    if source_path and Path(source_path).is_file():
        try:
            raw = json.loads(Path(source_path).read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raw = {"_non_object": True}
            code = raw.get("code") if isinstance(raw.get("code"), str) else ""
        except (OSError, json.JSONDecodeError) as e:
            return {
                **match,
                "load_error": str(e),
                "source_executed": False,
            }
    structural = structural_analysis(code)
    parent_id = match.get("parent_id")
    parent_code = None
    parent_diff = None
    if parent_id:
        parent = next((p for p in inv["programs"] if p.get("program_id") == parent_id), None)
        if parent and parent.get("canonical_source_path"):
            try:
                pdata = json.loads(Path(parent["canonical_source_path"]).read_text(encoding="utf-8"))
                parent_code = pdata.get("code") if isinstance(pdata.get("code"), str) else ""
                parent_diff = _unified_diff_summary(parent_code or "", code)
            except (OSError, json.JSONDecodeError):
                parent_diff = {"error": "parent source unreadable"}
        else:
            parent_diff = {"error": "missing_parent", "parent_id": parent_id}

    descendants = [
        p["program_id"]
        for p in inv["programs"]
        if p.get("parent_id") == program_id
    ]

    metrics = match.get("metrics") if isinstance(match.get("metrics"), dict) else {}
    parent_metrics = None
    if parent_id:
        parent = next((p for p in inv["programs"] if p.get("program_id") == parent_id), None)
        if parent and isinstance(parent.get("metrics"), dict):
            parent_metrics = parent.get("metrics")

    recorded_improvement = _recorded_objective_improvement(metrics, parent_metrics)

    # Benchmark / experiment identity from run path — do not rank across runs.
    run_name = match.get("run")
    return {
        **match,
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
        "parent_code_present": parent_code is not None,
        "source_executed": False,
        "raw_keys": sorted(raw.keys()) if isinstance(raw, dict) else [],
    }


def lineage_graph(*, run_filter: str | None = None, eval_filter: str | None = None) -> dict[str, Any]:
    """Nodes on the native iteration axis with recorded parent edges only."""
    inv = inventory(run_filter=run_filter, eval_filter=eval_filter)
    nodes = []
    edges = []
    ids = {p["program_id"] for p in inv["programs"]}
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
                    "parent_id": parent,
                    "child_id": p["program_id"],
                    "parent_present": parent in ids,
                    "relationship": "recorded" if parent in ids else "missing_parent",
                }
            )
    return {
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
        delta = float(child_score) - float(parent_score)
    except (TypeError, ValueError):
        return {
            "status": "unknown",
            "evidence": "non_numeric_scores",
            "note": "Successful evaluation does not establish improvement.",
        }
    return {
        "status": "improved" if delta > 0 else ("regressed" if delta < 0 else "unchanged"),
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
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        out["parse_status"] = "parse_error"
        out["parse_error"] = f"{e.msg} (line {e.lineno})"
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


def _safe_program_observation(run: Path, path: Path) -> dict[str, Any]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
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
        "code_sha256": hashlib.sha256(code_s.encode("utf-8")).hexdigest() if code_s else None,
        "code_length": len(code_s),
        "artifact_sha256": _sha256_file(path),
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
            if v is None:
                continue
            vals.add(json.dumps(v, sort_keys=True, default=str))
        return vals

    for key in (
        "code_sha256",
        "parent_id",
        "iteration_found",
        "generation",
        "evaluation_status",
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
    ids = {p.get("program_id") for p in programs if p.get("program_id")}
    missing = []
    for p in programs:
        parent = p.get("parent_id")
        if parent and parent not in ids:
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
        info = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as e:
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
        "artifact_sha256": _sha256_file(path),
        "source_executed": False,
    }


def _unified_diff_summary(a: str, b: str) -> dict[str, Any]:
    import difflib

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
