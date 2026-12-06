"""Fixed structural-representation comparison: A(x)=a+bx vs B(x)=a+b x^2 on y=x^2.

Demonstrates that computational structure can change error under matched parameter
counts. Does not claim evolutionary discovery, robot control, or geographic coupling.
"""
from __future__ import annotations

import math
import time
import uuid
from pathlib import Path
from typing import Any

import numpy as np

from evostrategy.studio.evidence_integrity import (
    ArtifactError,
    atomic_record,
    content_hash,
    provenance,
    read_record,
)
from evostrategy.studio.paths import ROOT

PROTOCOL_ID = "representation_structure_v1"
EVIDENCE_SCHEMA = "representation_evidence_v1"
TOLERANCE = 1e-10
ARCHIVE = ROOT / "artifacts" / "studio" / "representation"

TRAIN_X = (-2.0, -1.0, 0.0, 1.0, 2.0)
HELD_OUT_X = (-1.5, -0.5, 0.5, 1.5)


def truth(x: float) -> float:
    return x * x


def observations(xs: tuple[float, ...] | list[float]) -> list[dict[str, float]]:
    return [{"x": float(x), "y": float(truth(x))} for x in xs]


def _design_A(x: float) -> tuple[float, float]:
    return (1.0, x)


def _design_B(x: float) -> tuple[float, float]:
    return (1.0, x * x)


def _predict(rep: str, a: float, b: float, x: float) -> float:
    if rep == "A":
        return a + b * x
    if rep == "B":
        return a + b * x * x
    raise ValueError("unknown representation")


def _rmse(preds: list[float], ys: list[float]) -> float:
    return math.sqrt(sum((p - y) ** 2 for p, y in zip(preds, ys)) / len(ys))


def fit_numpy(rep: str, xs: list[float], ys: list[float]) -> dict[str, Any]:
    """Production fit path (NumPy lstsq)."""
    if rep == "A":
        mat = np.column_stack([np.ones(len(xs)), np.asarray(xs, dtype=float)])
    elif rep == "B":
        xa = np.asarray(xs, dtype=float)
        mat = np.column_stack([np.ones(len(xs)), xa * xa])
    else:
        raise ValueError("unknown representation")
    coef, *_ = np.linalg.lstsq(mat, np.asarray(ys, dtype=float), rcond=None)
    a, b = float(coef[0]), float(coef[1])
    preds = [_predict(rep, a, b, x) for x in xs]
    return {
        "representation_id": rep,
        "formula": "a + b*x" if rep == "A" else "a + b*x^2",
        "parameter_count": 2,
        "a": a,
        "b": b,
        "predictions": preds,
        "residuals": [p - y for p, y in zip(preds, ys)],
        "train_rmse": _rmse(preds, ys),
        "fit_backend": "numpy.linalg.lstsq",
    }


def fit_reference(rep: str, xs: list[float], ys: list[float]) -> dict[str, Any]:
    """Independent stdlib normal-equation fit (not NumPy)."""
    # Solve 2x2 normal equations X^T X beta = X^T y with pure Python.
    rows = [_design_A(x) if rep == "A" else _design_B(x) for x in xs]
    xtx = [[0.0, 0.0], [0.0, 0.0]]
    xty = [0.0, 0.0]
    for row, y in zip(rows, ys):
        for i in range(2):
            xty[i] += row[i] * y
            for j in range(2):
                xtx[i][j] += row[i] * row[j]
    det = xtx[0][0] * xtx[1][1] - xtx[0][1] * xtx[1][0]
    if abs(det) < 1e-18:
        raise ArtifactError("singular design matrix in reference fit")
    a = (xty[0] * xtx[1][1] - xty[1] * xtx[0][1]) / det
    b = (xtx[0][0] * xty[1] - xtx[1][0] * xty[0]) / det
    preds = [_predict(rep, a, b, x) for x in xs]
    return {
        "representation_id": rep,
        "a": a,
        "b": b,
        "predictions": preds,
        "train_rmse": _rmse(preds, ys),
        "fit_backend": "stdlib_normal_equations",
    }


def evaluate_held_out(rep: str, a: float, b: float, xs: list[float], ys: list[float]) -> dict[str, Any]:
    preds = [_predict(rep, a, b, x) for x in xs]
    return {
        "predictions": preds,
        "residuals": [p - y for p, y in zip(preds, ys)],
        "held_out_rmse": _rmse(preds, ys),
    }


def verify_record(record: dict[str, Any]) -> dict[str, Any]:
    """Independent recomputation of fits and RMSEs."""
    issues: list[str] = []
    errors: list[float] = []

    def close(u: Any, v: Any) -> bool:
        return isinstance(u, (int, float)) and isinstance(v, (int, float)) and math.isclose(
            float(u), float(v), rel_tol=0.0, abs_tol=TOLERANCE
        )

    if record.get("protocol_id") != PROTOCOL_ID:
        issues.append("protocol mismatch")
    train = record.get("training_observations") or []
    held = record.get("held_out_observations") or []
    train_x = [o["x"] for o in train]
    train_y = [o["y"] for o in train]
    held_x = [o["x"] for o in held]
    held_y = [o["y"] for o in held]
    if train_x != list(TRAIN_X) or held_x != list(HELD_OUT_X):
        issues.append("observation grid mismatch")
    if any(not close(o["y"], truth(o["x"])) for o in train + held):
        issues.append("truth mismatch")

    derived = []
    for fit in record.get("fits") or []:
        rid = fit.get("representation_id")
        if rid not in ("A", "B"):
            issues.append("unknown representation")
            continue
        if fit.get("parameter_count") != 2:
            issues.append(f"{rid}: parameter_count")
        ref = fit_reference(rid, train_x, train_y)
        for key in ("a", "b", "train_rmse"):
            err = abs(float(fit.get(key, math.nan)) - float(ref[key]))
            errors.append(err)
            if err > TOLERANCE:
                issues.append(f"{rid}: inconsistent {key}")
        held_eval = evaluate_held_out(rid, ref["a"], ref["b"], held_x, held_y)
        err = abs(float(fit.get("held_out_rmse", math.nan)) - held_eval["held_out_rmse"])
        errors.append(err)
        if err > TOLERANCE:
            issues.append(f"{rid}: inconsistent held_out_rmse")
        derived.append({"representation_id": rid, **{k: ref[k] for k in ("a", "b", "train_rmse")},
                        "held_out_rmse": held_eval["held_out_rmse"]})

    fits = {f["representation_id"]: f for f in (record.get("fits") or []) if "representation_id" in f}
    if "A" in fits and "B" in fits:
        if not (fits["B"]["train_rmse"] < fits["A"]["train_rmse"] - 1e-12):
            issues.append("structure B did not improve training RMSE vs A")
        if not (fits["B"]["held_out_rmse"] < fits["A"]["held_out_rmse"] - 1e-12):
            issues.append("structure B did not improve held-out RMSE vs A")

    max_err = max(errors) if errors else None
    status = "verified" if not issues and max_err is not None and max_err <= TOLERANCE else "failed"
    return {
        "method": "independent stdlib normal-equation recomputation",
        "tolerance_abs": TOLERANCE,
        "max_abs_error": max_err,
        "issues": issues,
        "derived_fits": derived,
        "status": status,
        "note": (
            "Numerical consistency of the sealed least-squares demonstration. "
            "Not proof of evolutionary discovery or empirical physical validity."
        ),
    }


def run_and_record() -> dict[str, Any]:
    """Execute the fixed protocol and seal an immutable evidence record."""
    t0 = time.perf_counter()
    train = observations(TRAIN_X)
    held = observations(HELD_OUT_X)
    train_x = [o["x"] for o in train]
    train_y = [o["y"] for o in train]
    held_x = [o["x"] for o in held]
    held_y = [o["y"] for o in held]
    fits = []
    for rid in ("A", "B"):
        fit = fit_numpy(rid, train_x, train_y)
        held_eval = evaluate_held_out(rid, fit["a"], fit["b"], held_x, held_y)
        fit["held_out_rmse"] = held_eval["held_out_rmse"]
        fit["held_out_predictions"] = held_eval["predictions"]
        fit["held_out_residuals"] = held_eval["residuals"]
        fits.append(fit)
    experiment_id = "rep-" + uuid.uuid4().hex[:16]
    wall = time.perf_counter() - t0
    record: dict[str, Any] = {
        "experiment_id": experiment_id,
        "protocol_id": PROTOCOL_ID,
        "evidence_schema": EVIDENCE_SCHEMA,
        "kind": "representation_structure_comparison",
        "truth": "y = x^2",
        "training_observations": train,
        "held_out_observations": held,
        "fits": fits,
        "comparison": {
            "matched_parameter_count": 2,
            "train_rmse_A": fits[0]["train_rmse"],
            "train_rmse_B": fits[1]["train_rmse"],
            "held_out_rmse_A": fits[0]["held_out_rmse"],
            "held_out_rmse_B": fits[1]["held_out_rmse"],
            "structure_improves_train": fits[1]["train_rmse"] < fits[0]["train_rmse"],
            "structure_improves_held_out": fits[1]["held_out_rmse"] < fits[0]["held_out_rmse"],
        },
        "claims": {
            "established": (
                "Under matched adjustable-parameter count, different computational "
                "structures can produce different training and held-out errors on this synthetic problem."
            ),
            "not_established": [
                "Autonomous robot learning",
                "OpenEvolve discovered representation B",
                "Generated-code execution",
                "Geographic or instrument control by evolved programs",
            ],
        },
        "wall_time_s": round(wall, 6),
        "provenance": provenance(ROOT),
        "coupled_to_maritime": False,
        "coupled_to_openevolve": False,
        "generated_source_executed": False,
    }
    record["verification"] = verify_record(record)
    if record["verification"]["status"] != "verified":
        raise ArtifactError("representation experiment failed independent verification")
    return atomic_record(ARCHIVE, experiment_id, record)


def list_experiments() -> list[dict[str, Any]]:
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    items = []
    for path in sorted(ARCHIVE.glob("*.json"), reverse=True):
        try:
            data = read_record(ARCHIVE, path.stem, "experiment_id")
            if data is None:
                continue
            items.append({
                "experiment_id": data["experiment_id"],
                "protocol_id": data.get("protocol_id"),
                "train_rmse_A": (data.get("comparison") or {}).get("train_rmse_A"),
                "train_rmse_B": (data.get("comparison") or {}).get("train_rmse_B"),
                "held_out_rmse_A": (data.get("comparison") or {}).get("held_out_rmse_A"),
                "held_out_rmse_B": (data.get("comparison") or {}).get("held_out_rmse_B"),
                "verification_status": (data.get("verification") or {}).get("status"),
            })
        except ArtifactError as exc:
            items.append({"experiment_id": path.stem, "error": str(exc)})
    return items


def load_experiment(experiment_id: str) -> dict[str, Any] | None:
    data = read_record(ARCHIVE, experiment_id, "experiment_id")
    if data is None:
        return None
    if data.get("evidence_schema") != EVIDENCE_SCHEMA:
        raise ArtifactError("unsupported representation evidence schema")
    live = verify_record(data)
    data["load_time_numerical_check"] = {
        "status": live.get("status"),
        "max_abs_error": live.get("max_abs_error"),
        "issues": live.get("issues"),
        "note": "Independent recomputation on load; distinct from content_sha256.",
    }
    if live.get("status") == "failed":
        raise ArtifactError(
            "numerical inconsistency on load despite matching content hash: "
            + str(live.get("issues"))
        )
    return data


def evidence_graph(experiment_id: str) -> dict[str, Any]:
    """Thin read-only evidence graph. Does not refit."""
    data = load_experiment(experiment_id)
    if data is None:
        raise ArtifactError("experiment not found")
    eid = data["experiment_id"]
    nodes = [
        {"id": f"experiment:{eid}", "kind": "experiment", "label": PROTOCOL_ID},
        {"id": f"observations:train:{eid}", "kind": "observation_set", "label": "training"},
        {"id": f"observations:held:{eid}", "kind": "observation_set", "label": "held_out"},
        {"id": f"representation:A:{eid}", "kind": "representation", "label": "A: a+bx"},
        {"id": f"representation:B:{eid}", "kind": "representation", "label": "B: a+b x^2"},
        {"id": f"evaluation:{eid}", "kind": "evaluation", "label": "RMSE train/held-out"},
        {"id": f"verification:{eid}", "kind": "verification",
         "label": (data.get("verification") or {}).get("status", "unknown")},
        {"id": f"artifact:{eid}", "kind": "artifact", "label": data.get("content_sha256", "")[:16]},
    ]
    edges = [
        {"from": f"experiment:{eid}", "to": f"observations:train:{eid}", "rel": "observes"},
        {"from": f"experiment:{eid}", "to": f"observations:held:{eid}", "rel": "observes"},
        {"from": f"representation:A:{eid}", "to": f"observations:train:{eid}", "rel": "fits"},
        {"from": f"representation:B:{eid}", "to": f"observations:train:{eid}", "rel": "fits"},
        {"from": f"evaluation:{eid}", "to": f"representation:A:{eid}", "rel": "evaluates"},
        {"from": f"evaluation:{eid}", "to": f"representation:B:{eid}", "rel": "evaluates"},
        {"from": f"verification:{eid}", "to": f"evaluation:{eid}", "rel": "verifies"},
        {"from": f"artifact:{eid}", "to": f"experiment:{eid}", "rel": "derived_from"},
    ]
    return {
        "experiment_id": eid,
        "protocol_id": PROTOCOL_ID,
        "nodes": nodes,
        "edges": edges,
        "unavailable": [
            {"rel": "evolved_from", "note": "No evolutionary ancestry for this closed-form demonstration."},
            {"rel": "controls_geographic_entity", "note": "No coupling to maritime entities."},
        ],
        "read_only": True,
        "refit_performed": False,
    }


def protocol_manifest() -> dict[str, Any]:
    path = ROOT / "artifacts" / "studio" / "increment_14_protocol.json"
    if path.is_file():
        import json
        return json.loads(path.read_text(encoding="utf-8"))
    return {"protocol_id": PROTOCOL_ID, "evidence_schema": EVIDENCE_SCHEMA}
