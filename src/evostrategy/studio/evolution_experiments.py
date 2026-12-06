"""Recorded SciPy numerical evolution experiments (Increment 3).

Numerical solver populations are distinct from OpenEvolve program lineages.
Inventory listing never runs the solver; execution is an explicit operation.
"""
from __future__ import annotations

import json
import math
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from evostrategy.studio.paths import ROOT

OBJECTIVE_ID = "fm_sin_cos_quad_v1"
OBJECTIVE_FORMULA = "sin(x)*cos(y)+sin(x*y)+(x^2+y^2)/20"
BOUNDS = [(-5.0, 5.0), (-5.0, 5.0)]
EVOLUTION_ARTIFACTS = ROOT / "artifacts" / "studio" / "evolution"


def objective_fn(xy: np.ndarray) -> float:
    x, y = float(xy[0]), float(xy[1])
    return float(np.sin(x) * np.cos(y) + np.sin(x * y) + (x**2 + y**2) / 20.0)


def _source_revision() -> str | None:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=str(ROOT),
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _pairwise_mean_distance(coords: np.ndarray) -> float | None:
    if len(coords) < 2:
        return None
    diffs = coords[:, None, :] - coords[None, :, :]
    dists = np.sqrt(np.sum(diffs**2, axis=-1))
    iu = np.triu_indices(len(coords), k=1)
    if iu[0].size == 0:
        return None
    return float(np.mean(dists[iu]))


def run_and_record_scipy_evolution(
    *,
    seed: int = 42,
    maxiter: int = 40,
    popsize: int = 15,
    polish: bool = False,
) -> dict[str, Any]:
    """Explicit numerical experiment execution — persists a recorded artifact."""
    import scipy
    from scipy.optimize import differential_evolution

    EVOLUTION_ARTIFACTS.mkdir(parents=True, exist_ok=True)
    experiment_id = (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    )
    generation_records: list[dict[str, Any]] = []

    def _callback(xk: np.ndarray, convergence: float) -> bool:
        # SciPy's supported callback exposes the best vector only — not the full
        # population. Full population is recorded at termination when available.
        generation_records.append(
            {
                "generation": len(generation_records),
                "best_x": float(xk[0]),
                "best_y": float(xk[1]),
                "best_objective": float(objective_fn(xk)),
                "convergence": float(convergence),
                "population": None,
                "population_availability": (
                    "not_provided_by_scipy_callback — only best vector is exposed per generation"
                ),
            }
        )
        return False

    t0 = time.perf_counter()
    result = differential_evolution(
        objective_fn,
        bounds=BOUNDS,
        seed=int(seed),
        maxiter=int(maxiter),
        popsize=int(popsize),
        callback=_callback,
        polish=bool(polish),
    )
    wall = time.perf_counter() - t0

    terminal_population: list[dict[str, Any]] | None = None
    energies_f: list[float] | None = None
    pop = getattr(result, "population", None)
    energies = getattr(result, "population_energies", None)
    if pop is not None and energies is not None:
        energies_f = [float(e) for e in energies]
        terminal_population = [
            {
                "candidate_id": f"gen_terminal:{i}",
                "generation": int(getattr(result, "nit", len(generation_records))),
                "x": float(row[0]),
                "y": float(row[1]),
                "objective": float(e),
                "identity_scope": "terminal_population_index",
                "note": "Identity is scoped to the terminal population snapshot; SciPy DE does not provide persistent ancestry.",
            }
            for i, (row, e) in enumerate(zip(pop, energies, strict=False))
        ]

    best_hist = [g["best_objective"] for g in generation_records]
    char: dict[str, Any] = {
        "definitions": {
            "best_objective": "Minimum objective among evaluated points known to the solver callback at that generation (SciPy best vector).",
            "median_objective_terminal": "Median of terminal population_energies when SciPy exposes them.",
            "objective_quantiles_terminal": "Empirical quantiles of terminal population energies.",
            "population_dispersion_terminal": "Mean pairwise Euclidean distance in (x,y) of the terminal population (parameter space, units of decision variables).",
            "objective_dispersion_terminal": "Standard deviation of terminal population energies (objective units, dimensionless for this f).",
            "computational_effort": "SciPy nfev (actual evaluation count reported by the solver).",
            "normalization": "None applied — raw objective and parameter units.",
        },
        "best_objective_history": best_hist,
        "best_objective_final": float(result.fun),
        "median_objective_terminal": float(np.median(energies_f)) if energies_f else None,
        "objective_quantiles_terminal": (
            {
                "q25": float(np.quantile(energies_f, 0.25)),
                "q50": float(np.quantile(energies_f, 0.50)),
                "q75": float(np.quantile(energies_f, 0.75)),
            }
            if energies_f
            else None
        ),
        "population_dispersion_terminal": (
            _pairwise_mean_distance(np.asarray(pop, dtype=float)) if pop is not None else None
        ),
        "objective_dispersion_terminal": (
            float(np.std(energies_f)) if energies_f else None
        ),
        "computational_effort_nfev": int(result.nfev),
    }

    # Independent recomputation check for terminal best
    recomputed = float(objective_fn(np.asarray(result.x, dtype=float)))
    record = {
        "experiment_id": experiment_id,
        "kind": "numerical_solver_population",
        "not_openevolve_program_lineage": True,
        "not_autonomous_agents": True,
        "objective_id": OBJECTIVE_ID,
        "objective_formula": OBJECTIVE_FORMULA,
        "bounds": BOUNDS,
        "seed": int(seed),
        "solver": {
            "name": "scipy.optimize.differential_evolution",
            "scipy_version": scipy.__version__,
            "config": {
                "maxiter": int(maxiter),
                "popsize": int(popsize),
                "polish": bool(polish),
                "seed": int(seed),
            },
        },
        "dependencies": {
            "numpy": np.__version__,
            "scipy": scipy.__version__,
        },
        "source_revision": _source_revision(),
        "generation_records": generation_records,
        "generation_count_callback": len(generation_records),
        "nit_solver": int(getattr(result, "nit", len(generation_records))),
        "terminal_population": terminal_population,
        "characteristics": char,
        "result": {
            "x": float(result.x[0]),
            "y": float(result.x[1]),
            "value": float(result.fun),
            "value_recomputed": recomputed,
            "value_recompute_abs_err": abs(recomputed - float(result.fun)),
            "success": bool(result.success),
            "message": str(getattr(result, "message", "")),
            "nfev": int(result.nfev),
        },
        "termination": {
            "success": bool(result.success),
            "reason": str(getattr(result, "message", "")),
            "nfev": int(result.nfev),
            "nit": int(getattr(result, "nit", len(generation_records))),
        },
        "wall_time_s": round(wall, 4),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "engine": "scipy.optimize.differential_evolution",
        "coupled_to_maritime": False,
        "coupled_to_entity_control": False,
    }

    path = EVOLUTION_ARTIFACTS / f"{experiment_id}.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    record["artifact_path"] = str(path)
    return record


def list_recorded_experiments() -> list[dict[str, Any]]:
    """Read-only inventory — does not execute the solver."""
    EVOLUTION_ARTIFACTS.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []
    for path in sorted(EVOLUTION_ARTIFACTS.glob("*.json"), reverse=True):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            items.append(
                {
                    "path": str(path),
                    "error": f"malformed: {e}",
                    "experiment_id": path.stem,
                }
            )
            continue
        items.append(
            {
                "experiment_id": data.get("experiment_id", path.stem),
                "path": str(path),
                "objective_id": data.get("objective_id"),
                "seed": data.get("seed"),
                "nfev": (data.get("result") or {}).get("nfev"),
                "value": (data.get("result") or {}).get("value"),
                "success": (data.get("termination") or {}).get("success"),
                "generation_count_callback": data.get("generation_count_callback"),
                "recorded_at": data.get("recorded_at"),
                "kind": data.get("kind"),
            }
        )
    return items


def load_experiment(experiment_id: str) -> dict[str, Any] | None:
    path = EVOLUTION_ARTIFACTS / f"{experiment_id}.json"
    if not path.is_file():
        # allow path stem match
        for p in EVOLUTION_ARTIFACTS.glob("*.json"):
            if p.stem == experiment_id or experiment_id in p.stem:
                path = p
                break
        else:
            return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def objective_grid(n: int = 81) -> dict[str, Any]:
    """Dense grid of the documented objective for contour visualization (not a solver run)."""
    xs = np.linspace(BOUNDS[0][0], BOUNDS[0][1], n)
    ys = np.linspace(BOUNDS[1][0], BOUNDS[1][1], n)
    z = np.zeros((n, n), dtype=float)
    for iy, y in enumerate(ys):
        for ix, x in enumerate(xs):
            z[iy, ix] = objective_fn(np.array([x, y], dtype=float))
    return {
        "objective_id": OBJECTIVE_ID,
        "objective_formula": OBJECTIVE_FORMULA,
        "x": xs.tolist(),
        "y": ys.tolist(),
        "z": z.tolist(),
        "bounds": BOUNDS,
        "note": "Deterministic evaluation of the documented objective on a grid — not experimental population data.",
    }
