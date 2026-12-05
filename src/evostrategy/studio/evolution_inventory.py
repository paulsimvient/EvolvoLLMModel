"""Increment 3 preparation — SciPy numerical evolution inventory (read-only).

Recovers actual SciPy differential_evolution population histories when a live
baseline is run. Distinguishes numerical solver populations from OpenEvolve
program lineages. Does not control geographic entities.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from evostrategy.studio.math_discovery import scipy_numpy_baseline
from evostrategy.studio.paths import ROOT

OBJECTIVE = (
    "f(x,y) = sin(x)*cos(y) + sin(x*y) + (x^2 + y^2)/20 ; bounds [-5,5]^2"
)


def inventory() -> dict[str, Any]:
    """Return workspace-ready inventory; optionally refresh SciPy population history."""
    preserved = _load_preserved_scipy()
    live = scipy_numpy_baseline()
    return {
        "workspace": "Evolution (Increment 3 preparation)",
        "coupled_to_maritime": False,
        "coupled_to_entity_control": False,
        "kind": "numerical_solver_population",
        "not_openevolve_program_lineage": True,
        "objective": OBJECTIVE,
        "preserved_experimental_results": preserved,
        "live_scipy_baseline": live,
        "ui_fields_planned": [
            "candidate_population",
            "generation_timeline",
            "objective_distributions",
            "best_and_median_objective",
            "population_diversity",
            "candidate_characteristics",
            "actual_evaluation_counts",
        ],
        "blocker": None
        if live.get("generation_history")
        else "Generation history requires SciPy callback capture (now included in live baseline).",
    }


def _load_preserved_scipy() -> list[dict[str, Any]]:
    """Scan studio math artifacts for prior SciPy baseline summaries."""
    out: list[dict[str, Any]] = []
    roots = [
        ROOT / "artifacts" / "studio" / "math_discovery",
        ROOT / "artifacts" / "studio",
    ]
    for root in roots:
        if not root.is_dir():
            continue
        for path in sorted(root.rglob("*.json")):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if data.get("engine") != "scipy.optimize.differential_evolution":
                continue
            out.append(
                {
                    "path": str(path),
                    "value": data.get("value"),
                    "nfev": data.get("nfev"),
                    "x": data.get("x"),
                    "y": data.get("y"),
                    "success": data.get("success"),
                    "sha256": _sha256_file(path),
                }
            )
    return out


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()
