"""Recorded SciPy numerical evolution experiments (Increments 3–5).

Numerical solver populations are distinct from OpenEvolve program lineages.
Inventory listing never runs the solver; execution is an explicit operation.

Increment 5 uses SciPy's OptimizeResult ``intermediate_result`` callback when
available, copying observed population/energy arrays each generation.
"""
from __future__ import annotations

import json
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

from evostrategy.studio.paths import ROOT
from evostrategy.studio.math_verification import verify_record
from evostrategy.studio.evidence_integrity import (ArtifactError, EVIDENCE_SCHEMA, atomic_record, read_record, provenance, validate_population, validate_experiment)

OBJECTIVE_ID = "fm_sin_cos_quad_v1"
OBJECTIVE_FORMULA = "sin(x)*cos(y)+sin(x*y)+(x^2+y^2)/20"
BOUNDS = [(-5.0, 5.0), (-5.0, 5.0)]
EVOLUTION_ARTIFACTS = ROOT / "artifacts" / "studio" / "evolution"
RECORD_SCHEMA_VERSION = "evo_population_v2"
LEGACY_SCHEMA_NOTE = (
    "Historical best-only records (pre-v2) remain readable; unavailable "
    "per-generation populations are not reconstructed."
)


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


def _quantiles(energies: list[float]) -> dict[str, float] | None:
    if not energies:
        return None
    return {
        "q25": float(np.quantile(energies, 0.25)),
        "q50": float(np.quantile(energies, 0.50)),
        "q75": float(np.quantile(energies, 0.75)),
    }


def _population_snapshot(
    *,
    nit: int | None,
    nfev: int | None,
    pop: np.ndarray | None,
    energies: np.ndarray | None,
    best_x: float | None,
    best_y: float | None,
    best_objective: float | None,
    convergence: float | None,
    provenance: str,
    missing_fields: list[str],
) -> dict[str, Any]:
    """Build one generation observation; arrays must already be copied."""
    candidates: list[dict[str, Any]] | None = None
    energies_f: list[float] | None = None
    validate_population(pop, energies, BOUNDS)
    if pop is not None and energies is not None:
        energies_f = [float(e) for e in energies]
        candidates = [
            {
                "candidate_id": f"nit_{nit if nit is not None else 'unknown'}:{i}",
                "native_iteration": nit,
                "x": float(row[0]),
                "y": float(row[1]),
                "objective": float(e),
                "identity_scope": "generation_population_index",
                "note": (
                    "Identity is scoped to this recorded generation snapshot; "
                    "SciPy DE does not provide persistent ancestry."
                ),
            }
            for i, (row, e) in enumerate(zip(pop, energies, strict=True))
        ]
    elif pop is None or energies is None:
        for name, present in (("population", pop is not None), ("population_energies", energies is not None)):
            if not present and name not in missing_fields:
                missing_fields.append(name)

    return {
        "native_iteration": nit,
        "nfev": nfev,
        "best_x": best_x,
        "best_y": best_y,
        "best_objective": best_objective,
        "median_objective": float(np.median(energies_f)) if energies_f else None,
        "objective_quantiles": _quantiles(energies_f) if energies_f else None,
        "population_dispersion": (
            _pairwise_mean_distance(np.asarray(pop, dtype=float)) if pop is not None else None
        ),
        "objective_dispersion": float(np.std(energies_f)) if energies_f else None,
        "convergence": convergence,
        "population": candidates,
        "population_availability": (
            "copied_from_intermediate_result"
            if candidates is not None
            else "not_available_in_this_observation"
        ),
        "missing_fields": list(missing_fields),
        "observation_provenance": provenance,
        # Legacy-compatible aliases for older UI / records
        "generation": nit,
        "best_objective_alias": best_objective,
    }


def _is_optimize_result_like(obj: Any) -> bool:
    return hasattr(obj, "x") and (hasattr(obj, "population") or hasattr(obj, "fun"))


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
    callback_mode = "intermediate_result"
    # Fingerprints of prior population copies — verified after later callbacks mutate solver state.
    _prior_pop_fingerprints: list[tuple[int, str]] = []
    callback_elapsed = 0.0
    _copy_isolation_ok: list[bool] = []
    _prior_records_stable: list[bool] = []

    def _fingerprint(arr: np.ndarray) -> str:
        return np.asarray(arr, dtype=float).tobytes().hex()

    def _capture(intermediate_result: Any) -> bool:
        """Single-argument callback so SciPy 1.17+ passes OptimizeResult.

        SciPy selects intermediate_result vs legacy (xk, convergence) from the
        callable signature arity — a second parameter forces the legacy path.
        """
        nonlocal callback_mode
        missing: list[str] = []

        if isinstance(intermediate_result, np.ndarray):
            # Unexpected legacy dispatch with a 1-arg callback — record honestly.
            callback_mode = "legacy_xk_only_unexpected"
            xk = intermediate_result
            generation_records.append(
                _population_snapshot(
                    nit=None,
                    nfev=None,
                    pop=None,
                    energies=None,
                    best_x=float(xk[0]),
                    best_y=float(xk[1]),
                    best_objective=float(objective_fn(np.asarray(xk, dtype=float))),
                    convergence=None,
                    provenance=(
                        f"received ndarray in 1-arg callback — population not available "
                        f"(scipy {scipy.__version__})"
                    ),
                    missing_fields=[
                        "population",
                        "population_energies",
                        "nfev",
                        "convergence",
                        "native_nit_from_solver",
                    ],
                )
            )
            return False

        if not _is_optimize_result_like(intermediate_result):
            callback_mode = "unrecognized_callback_payload"
            generation_records.append(
                _population_snapshot(
                    nit=None,
                    nfev=None,
                    pop=None,
                    energies=None,
                    best_x=None,
                    best_y=None,
                    best_objective=None,
                    convergence=None,
                    provenance=f"unrecognized callback payload type={type(intermediate_result).__name__}",
                    missing_fields=["population", "population_energies", "x", "fun", "nit", "nfev"],
                )
            )
            return False

        callback_mode = "intermediate_result"
        ir = intermediate_result
        nit = int(ir.nit) if getattr(ir, "nit", None) is not None else None
        nfev = int(ir.nfev) if getattr(ir, "nfev", None) is not None else None
        conv = getattr(ir, "convergence", None)
        if conv is not None:
            conv = float(conv)
        else:
            missing.append("convergence")

        pop_raw = getattr(ir, "population", None)
        eng_raw = getattr(ir, "population_energies", None)
        # Copy so later solver mutations cannot alter prior observations.
        pop = np.array(pop_raw, dtype=float, copy=True) if pop_raw is not None else None
        energies = np.array(eng_raw, dtype=float, copy=True) if eng_raw is not None else None
        if pop is not None and pop_raw is not None:
            _copy_isolation_ok.append(not np.shares_memory(pop, np.asarray(pop_raw)))
        x = getattr(ir, "x", None)
        fun = getattr(ir, "fun", None)
        best_x = float(x[0]) if x is not None else None
        best_y = float(x[1]) if x is not None else None
        best_obj = float(fun) if fun is not None else (
            float(objective_fn(np.asarray(x, dtype=float))) if x is not None else None
        )
        snap = _population_snapshot(
            nit=nit,
            nfev=nfev,
            pop=pop,
            energies=energies,
            best_x=best_x,
            best_y=best_y,
            best_objective=best_obj,
            convergence=conv,
            provenance=(
                f"scipy.optimize.differential_evolution intermediate_result "
                f"callback (scipy {scipy.__version__})"
            ),
            missing_fields=missing,
        )
        generation_records.append(snap)
        if pop is not None:
            _prior_pop_fingerprints.append((len(generation_records) - 1, _fingerprint(pop)))
        return False

    def _callback(intermediate_result: Any) -> bool:
        nonlocal callback_elapsed
        started = time.perf_counter()
        try:
            outcome = _capture(intermediate_result)
            generation_records[-1]["callback_sequence"] = len(generation_records)
            return outcome
        finally:
            callback_elapsed += time.perf_counter() - started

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
    analysis_start = time.perf_counter()
    # Verify each retained snapshot once, after solver termination.
    for idx, fp in _prior_pop_fingerprints:
        prev = generation_records[idx].get("population")
        if prev is not None:
            coords = np.array([[c["x"], c["y"]] for c in prev], dtype=float)
            _prior_records_stable.append(_fingerprint(coords) == fp)

    # Terminal population from final OptimizeResult (copied)
    terminal_population: list[dict[str, Any]] | None = None
    energies_f: list[float] | None = None
    pop = getattr(result, "population", None)
    energies = getattr(result, "population_energies", None)
    pop_copy = np.array(pop, dtype=float, copy=True) if pop is not None else None
    eng_copy = np.array(energies, dtype=float, copy=True) if energies is not None else None
    validate_population(pop_copy, eng_copy, BOUNDS)
    if pop_copy is not None and eng_copy is not None:
        energies_f = [float(e) for e in eng_copy]
        nit_term = int(getattr(result, "nit", len(generation_records)))
        terminal_population = [
            {
                "candidate_id": f"gen_terminal:{i}",
                "native_iteration": nit_term,
                "generation": nit_term,
                "x": float(row[0]),
                "y": float(row[1]),
                "objective": float(e),
                "identity_scope": "terminal_population_index",
                "note": (
                    "Identity is scoped to the terminal population snapshot; "
                    "SciPy DE does not provide persistent ancestry."
                ),
            }
            for i, (row, e) in enumerate(zip(pop_copy, eng_copy, strict=True))
        ]

    # Agreement between last callback population and terminal when both exist
    terminal_vs_last: dict[str, Any] | None = None
    if generation_records and terminal_population:
        last = generation_records[-1]
        last_pop = last.get("population")
        if last_pop is not None:
            last_coords = np.array([[c["x"], c["y"]] for c in last_pop], dtype=float)
            term_coords = np.array([[c["x"], c["y"]] for c in terminal_population], dtype=float)
            if last_coords.shape == term_coords.shape:
                terminal_vs_last = {
                    "max_abs_coord_diff": float(np.max(np.abs(last_coords - term_coords))),
                    "max_abs_objective_diff": float(
                        np.max(
                            np.abs(
                                np.array([c["objective"] for c in last_pop])
                                - np.array([c["objective"] for c in terminal_population])
                            )
                        )
                    ),
                    "note": (
                        "Compares last intermediate_result population copy to final "
                        "OptimizeResult population copy."
                    ),
                }

    best_hist = [g["best_objective"] for g in generation_records if g.get("best_objective") is not None]
    median_hist = [g.get("median_objective") for g in generation_records]
    disp_hist = [g.get("population_dispersion") for g in generation_records]
    nfev_hist = [g.get("nfev") for g in generation_records]
    native_iters = [g.get("native_iteration") for g in generation_records]

    char: dict[str, Any] = {
        "definitions": {
            "best_objective": (
                "Solver-reported best objective (OptimizeResult.fun) at the callback, "
                "or objective of best vector for legacy callbacks."
            ),
            "median_objective": "Median of copied population_energies at that generation when available.",
            "objective_quantiles": "Empirical quantiles of copied population energies.",
            "population_dispersion": (
                "Mean pairwise Euclidean distance in (x,y) of the copied population "
                "(parameter space, units of decision variables)."
            ),
            "objective_dispersion": (
                "Standard deviation of copied population energies (objective units)."
            ),
            "computational_effort": "SciPy nfev when exposed by intermediate_result / final result.",
            "native_iteration": (
                "OptimizeResult.nit from the callback — first completed generation is "
                "typically nit>=1, not the unevaluated initial population."
            ),
            "normalization": "None applied — raw objective and parameter units.",
            "convergence_vs_cost_vs_quality": (
                "convergence (solver metric), nfev/wall_time_s (computational cost), "
                "and best_objective (mathematical solution quality) are distinct and "
                "are not aggregated into a composite score."
            ),
        },
        "best_objective_history": best_hist,
        "median_objective_history": median_hist,
        "population_dispersion_history": disp_hist,
        "nfev_history": nfev_hist,
        "native_iteration_history": native_iters,
        "best_objective_final": float(result.fun),
        "median_objective_terminal": float(np.median(energies_f)) if energies_f else None,
        "objective_quantiles_terminal": _quantiles(energies_f) if energies_f else None,
        "population_dispersion_terminal": (
            _pairwise_mean_distance(pop_copy) if pop_copy is not None else None
        ),
        "objective_dispersion_terminal": float(np.std(energies_f)) if energies_f else None,
        "computational_effort_nfev": int(result.nfev),
    }

    recomputed = float(objective_fn(np.asarray(result.x, dtype=float)))
    record = {
        "schema_version": RECORD_SCHEMA_VERSION,
        "evidence_schema": EVIDENCE_SCHEMA,
        "provenance": provenance(ROOT),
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
            "callback_mode": callback_mode,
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
        "population_snapshot_count": sum(
            1 for g in generation_records if g.get("population") is not None
        ),
        "candidate_observation_count": sum(
            len(g["population"]) for g in generation_records if g.get("population")
        ),
        "nit_solver": int(getattr(result, "nit", len(generation_records))),
        "terminal_population": terminal_population,
        "terminal_vs_last_callback": terminal_vs_last,
        "array_copy_integrity": {
            "copy_isolation_probes": len(_copy_isolation_ok),
            "copies_do_not_share_memory_with_solver": (
                all(_copy_isolation_ok) if _copy_isolation_ok else None
            ),
            "prior_record_stability_checks": len(_prior_records_stable),
            "prior_records_unchanged_after_later_iterations": (
                all(_prior_records_stable) if _prior_records_stable else None
            ),
        },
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
            "note": (
                "success/convergence status is distinct from nfev (cost) and "
                "result.value (solution quality)."
            ),
        },
        "wall_time_s": round(wall, 4),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
        "engine": "scipy.optimize.differential_evolution",
        "coupled_to_maritime": False,
        "coupled_to_entity_control": False,
        "legacy_records_note": LEGACY_SCHEMA_NOTE,
    }

    record["verification"] = verify_record(record)
    record["timing"] = {"solver_including_callback_s": wall, "callback_recording_s": callback_elapsed,
                        "solver_excluding_callback_estimate_s": max(0.0, wall-callback_elapsed),
                        "post_solver_analysis_s": time.perf_counter()-analysis_start}
    validate_experiment(record)
    persist_start = time.perf_counter()
    sealed = atomic_record(EVOLUTION_ARTIFACTS, experiment_id, record)
    return {**sealed, "artifact_path": str(EVOLUTION_ARTIFACTS / f"{experiment_id}.json"),
            "persistence_elapsed_s_response_only": time.perf_counter()-persist_start}


def list_recorded_experiments() -> list[dict[str, Any]]:
    """Read-only inventory — does not execute the solver."""
    EVOLUTION_ARTIFACTS.mkdir(parents=True, exist_ok=True)
    items: list[dict[str, Any]] = []
    for path in sorted(EVOLUTION_ARTIFACTS.glob("*.json"), reverse=True):
        try:
            data = read_record(EVOLUTION_ARTIFACTS, path.stem, "experiment_id")
            if data is None:
                continue
            validate_experiment(data)
        except (ArtifactError, TypeError, KeyError) as e:
            items.append(
                {
                    "path": str(path),
                    "error": f"malformed: {e}",
                    "experiment_id": path.stem,
                }
            )
            continue
        term = data.get("termination") or {}
        result = data.get("result") or {}
        items.append(
            {
                "experiment_id": data.get("experiment_id", path.stem),
                "path": str(path),
                "schema_version": data.get("schema_version", "legacy_best_only"),
                "objective_id": data.get("objective_id"),
                "seed": data.get("seed"),
                "nfev": result.get("nfev"),
                "value": result.get("value"),
                "success": term.get("success"),
                "termination_reason": term.get("reason"),
                "wall_time_s": data.get("wall_time_s"),
                "generation_count_callback": data.get("generation_count_callback"),
                "population_snapshot_count": data.get("population_snapshot_count"),
                "candidate_observation_count": data.get("candidate_observation_count"),
                "callback_mode": (data.get("solver") or {}).get("callback_mode"),
                "recorded_at": data.get("recorded_at"),
                "kind": data.get("kind"),
            }
        )
    return items


def load_experiment(experiment_id: str) -> dict[str, Any] | None:
    data = read_record(EVOLUTION_ARTIFACTS, experiment_id, "experiment_id")
    if data is None:
        return None
    validate_experiment(data)
    # Annotate legacy readability without reconstructing populations.
    if data.get("schema_version") != RECORD_SCHEMA_VERSION:
        data.setdefault("schema_version", "legacy_best_only")
        data["legacy_record"] = True
        data["legacy_records_note"] = LEGACY_SCHEMA_NOTE
        for g in data.get("generation_records") or []:
            if "population" not in g:
                g["population"] = None
            if "population_availability" not in g:
                g["population_availability"] = (
                    "legacy_best_only — population not recorded"
                )
            if "native_iteration" not in g:
                g["native_iteration"] = None  # legacy index is not a native solver iteration
        data["load_time_numerical_check"] = {
            "status": "not_applicable",
            "note": "Legacy best-only records are not subject to full population recomputation.",
        }
        return data

    # Sealed evo_evidence_v1 / v2 records: content hash proves integrity of bytes,
    # not numerical consistency. Reject resealed but scientifically inconsistent data.
    live = verify_record(data)
    recorded = data.get("verification") if isinstance(data.get("verification"), dict) else None
    data["load_time_numerical_check"] = {
        "status": live.get("status"),
        "max_abs_error": live.get("max_abs_error"),
        "issues": live.get("issues"),
        "note": (
            "Independent scalar recomputation performed while loading. "
            "Distinct from content_sha256 integrity and from any recorded verification claim."
        ),
        "recorded_verification_status": (recorded or {}).get("status"),
    }
    if live.get("status") == "failed":
        raise ArtifactError(
            "numerical inconsistency detected on load despite matching content hash "
            f"(max_abs_error={live.get('max_abs_error')}; issues={live.get('issues')})"
        )
    if recorded and recorded.get("status") == "verified" and live.get("status") != "verified":
        raise ArtifactError(
            "recorded verification claim disagrees with load-time recomputation"
        )
    return data


def compare_experiments(experiment_ids: list[str]) -> dict[str, Any]:
    """Side-by-side recorded numerical experiments — no composite score."""
    rows: list[dict[str, Any]] = []
    for eid in experiment_ids:
        try:
            data = load_experiment(eid)
        except ArtifactError as exc:
            rows.append({"experiment_id": eid, "error": str(exc)})
            continue
        if data is None:
            rows.append({"experiment_id": eid, "error": "not_found"})
            continue
        char = data.get("characteristics") or {}
        rows.append(
            {
                "experiment_id": data.get("experiment_id"),
                "schema_version": data.get("schema_version"),
                "seed": data.get("seed"),
                "objective_id": data.get("objective_id"),
                "objective_formula": data.get("objective_formula"),
                "bounds": data.get("bounds"),
                "solver_config": {k:v for k,v in (data.get("solver") or {}).get("config", {}).items() if k != "seed"},
                "dependencies": data.get("dependencies"),
                "value": (data.get("result") or {}).get("value"),
                "nfev": (data.get("result") or {}).get("nfev"),
                "wall_time_s": data.get("wall_time_s"),
                "termination_success": (data.get("termination") or {}).get("success"),
                "termination_reason": (data.get("termination") or {}).get("reason"),
                "nit": (data.get("termination") or {}).get("nit"),
                "population_snapshot_count": data.get("population_snapshot_count"),
                "candidate_observation_count": data.get("candidate_observation_count"),
                "population_dispersion_terminal": char.get("population_dispersion_terminal"),
                "median_objective_terminal": char.get("median_objective_terminal"),
                "callback_mode": (data.get("solver") or {}).get("callback_mode"),
                "dimensions": {
                    "solution_quality": (data.get("result") or {}).get("value"),
                    "computational_cost_nfev": (data.get("result") or {}).get("nfev"),
                    "computational_cost_wall_s": data.get("wall_time_s"),
                    "convergence_success": (data.get("termination") or {}).get("success"),
                },
            }
        )
    valid = [r for r in rows if "error" not in r]
    keys = ("objective_id", "objective_formula", "bounds", "solver_config", "dependencies")
    compatibility = {k: len(valid) >= 2 and all(r.get(k) is not None and r.get(k) == valid[0].get(k) for r in valid) for k in keys}
    return {
        "compatibility": compatibility,
        "comparison_design": "descriptive only; no paired inference",
        "kind": "numerical_experiment_comparison",
        "composite_score": None,
        "note": (
            "Solution quality (objective), computational cost (nfev / wall time), "
            "and convergence success are reported separately — not aggregated."
        ),
        "coupled_to_maritime": False,
        "experiments": rows,
    }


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
