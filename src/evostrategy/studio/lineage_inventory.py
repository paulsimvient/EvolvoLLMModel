"""Increment 4 preparation — read-only OpenEvolve program lineage inventory.

Does NOT execute imported program source. Generated-code HOLD remains in force.
Distinguishes OpenEvolve artifacts from SciPy numerical solver populations.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from evostrategy.studio.paths import ROOT

RUNS = (
    ROOT / "artifacts" / "phase0" / "openevolve_full_rewrite_run",
    ROOT / "artifacts" / "phase0" / "openevolve_diff_run",
)


def inventory() -> dict[str, Any]:
    programs: list[dict[str, Any]] = []
    for run in RUNS:
        if not run.is_dir():
            continue
        for prog in sorted(run.glob("checkpoints/checkpoint_*/programs/*.json")):
            programs.append(_program_record(run, prog))
        best_info = run / "best" / "best_program_info.json"
        if best_info.is_file():
            programs.append(
                {
                    "kind": "best_pointer",
                    "run": run.name,
                    "path": str(best_info),
                    "info": json.loads(best_info.read_text(encoding="utf-8")),
                    "artifact_sha256": _sha256_file(best_info),
                    "source_executed": False,
                }
            )

    return {
        "workspace": "Executable model lineage (Increment 4 preparation)",
        "read_only": True,
        "source_execution": "HOLD — program source is not executed",
        "coupled_to_maritime": False,
        "kind": "openevolve_program_lineage",
        "not_numerical_solver_population": True,
        "runs_scanned": [str(r) for r in RUNS if r.is_dir()],
        "program_count": sum(1 for p in programs if p.get("kind") == "program"),
        "programs": programs,
        "ui_fields_planned": [
            "program_identity",
            "parent_identity",
            "iteration",
            "source_differences",
            "structural_characteristics",
            "recorded_evaluation_results",
            "failed_evaluations",
            "artifact_hashes",
        ],
        "blocker": (
            None
            if programs
            else "No OpenEvolve checkpoint artifacts found under artifacts/phase0."
        ),
    }


def _program_record(run: Path, path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    code = data.get("code") or ""
    metrics = data.get("metrics") or {}
    failed = False
    if isinstance(metrics, dict):
        rs = metrics.get("runs_successfully")
        if rs is not None and float(rs) < 1.0:
            failed = True
    parent = data.get("parent_id")
    return {
        "kind": "program",
        "run": run.name,
        "program_id": data.get("id"),
        "parent_id": parent,
        "iteration_found": data.get("iteration_found"),
        "generation": data.get("generation"),
        "checkpoint": path.parent.parent.name,
        "metrics": metrics,
        "failed_evaluation": failed,
        "complexity": data.get("complexity"),
        "diversity": data.get("diversity"),
        "language": data.get("language"),
        "changes_description": data.get("changes_description") or None,
        "code_sha256": hashlib.sha256(code.encode("utf-8")).hexdigest() if code else None,
        "code_length": len(code),
        "artifact_sha256": _sha256_file(path),
        "source_path": str(path),
        "source_executed": False,
        "source_diff_vs_parent": (
            "available_when_parent_loaded" if parent else "root_or_no_parent"
        ),
    }


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()
