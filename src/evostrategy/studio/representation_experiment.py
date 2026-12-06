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
    if rep not in ("A", "B"):
        raise ArtifactError("unknown reference representation")
    rows = [(1.0, x if rep == "A" else x ** 2) for x in xs]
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
    preds = [a + b * (x if rep == "A" else x ** 2) for x in xs]
    return {
        "representation_id": rep,
        "a": a,
        "b": b,
        "predictions": preds,
        "train_rmse": math.sqrt(math.fsum((p-y)**2 for p,y in zip(preds,ys))/len(ys)),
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
    """Check the full fixed protocol, not just its aggregate metrics."""
    issues: list[str] = []
    errors: list[float] = []
    derived = []

    def check(actual: Any, expected: float, label: str) -> None:
        if type(actual) not in (int, float) or not math.isfinite(actual):
            issues.append(label + ": invalid numerical value")
            return
        err = abs(actual - expected)
        errors.append(err)
        if err > TOLERANCE:
            issues.append(label + ": inconsistent value")

    def vector(actual: Any, expected: list[float], label: str) -> None:
        if not isinstance(actual, list) or len(actual) != len(expected):
            issues.append(label + ": incomplete vector")
            return
        for i, (u, v) in enumerate(zip(actual, expected)):
            check(u, v, f"{label}[{i}]")

    try:
        for key, expected in {
            "protocol_id": PROTOCOL_ID, "evidence_schema": EVIDENCE_SCHEMA,
            "kind": "representation_structure_comparison", "truth": "y = x^2",
        }.items():
            if record.get(key) != expected:
                issues.append(key + ": identity mismatch")
        for key in ("coupled_to_maritime", "coupled_to_openevolve", "generated_source_executed"):
            if record.get(key) is not False:
                issues.append(key + ": invalid scope")
        for name, xs in (("training_observations", TRAIN_X), ("held_out_observations", HELD_OUT_X)):
            obs = record.get(name)
            if not isinstance(obs, list) or len(obs) != len(xs):
                issues.append(name + ": incomplete observation set")
                continue
            for i, (o, x) in enumerate(zip(obs, xs)):
                if not isinstance(o, dict):
                    issues.append(name + ": invalid observation")
                    continue
                # The fixed grid is exact, rather than a fuzzy identity.
                if type(o.get("x")) not in (int, float) or o["x"] != x:
                    issues.append(f"{name}[{i}]: grid mismatch")
                check(o.get("y"), x*x, f"{name}[{i}].y")
        fits = record.get("fits")
        if not isinstance(fits, list) or len(fits) != 2 or any(not isinstance(f, dict) for f in fits):
            issues.append("exactly two representation records required")
        elif {f.get("representation_id") for f in fits} != {"A", "B"}:
            issues.append("exactly one A and one B required")
        else:
            train_x, held_x = list(TRAIN_X), list(HELD_OUT_X)
            train_y, held_y = [x*x for x in train_x], [x*x for x in held_x]
            for fit in fits:
                rid = fit["representation_id"]
                if type(fit.get("parameter_count")) is not int or fit["parameter_count"] != 2:
                    issues.append(rid + ": parameter count")
                if fit.get("formula") != ("a + b*x" if rid == "A" else "a + b*x^2"):
                    issues.append(rid + ": formula mismatch")
                if fit.get("fit_backend") != "numpy.linalg.lstsq":
                    issues.append(rid + ": fit backend mismatch")
                ref = fit_reference(rid, train_x, train_y)
                a, b = ref["a"], ref["b"]
                train_pred = ref["predictions"]
                held_pred = [a+b*(x if rid == "A" else x**2) for x in held_x]
                train_res = [p-y for p,y in zip(train_pred,train_y)]
                held_res = [p-y for p,y in zip(held_pred,held_y)]
                train_rmse = math.sqrt(math.fsum(e*e for e in train_res)/len(train_res))
                held_rmse = math.sqrt(math.fsum(e*e for e in held_res)/len(held_res))
                for key, expected in (("a", a), ("b", b), ("train_rmse", train_rmse), ("held_out_rmse", held_rmse)):
                    check(fit.get(key), expected, f"{rid}.{key}")
                for key, expected in (("predictions",train_pred), ("residuals",train_res),
                                      ("held_out_predictions",held_pred), ("held_out_residuals",held_res)):
                    vector(fit.get(key), expected, f"{rid}.{key}")
                derived.append({"representation_id":rid,"a":a,"b":b,"train_rmse":train_rmse,"held_out_rmse":held_rmse})
            by_id = {f["representation_id"]: f for f in derived}
            summary = record.get("comparison")
            if not isinstance(summary, dict):
                issues.append("comparison missing")
            else:
                if type(summary.get("matched_parameter_count")) is not int or summary["matched_parameter_count"] != 2:
                    issues.append("comparison parameter count")
                for metric in ("train_rmse", "held_out_rmse"):
                    for rid in ("A", "B"):
                        check(summary.get(f"{metric}_{rid}"),by_id[rid][metric],f"comparison.{metric}_{rid}")
                    flag = "structure_improves_train" if metric == "train_rmse" else "structure_improves_held_out"
                    expected = by_id["B"][metric] < by_id["A"][metric]
                    if summary.get(flag) is not expected:
                        issues.append("comparison." + flag)
        timing = record.get("wall_time_s")
        if type(timing) not in (int,float) or not math.isfinite(timing) or timing < 0:
            issues.append("invalid recorded duration")
        claims = record.get("claims")
        if claims != protocol_claims():
            issues.append("claims outside fixed protocol")
    except (TypeError, ValueError, KeyError, IndexError, OverflowError, AttributeError) as exc:
        issues.append("malformed record: " + type(exc).__name__)
    maximum = max(errors) if errors else None
    return {"method":"independent stdlib normal-equation recomputation",
            "tolerance_abs":TOLERANCE,"max_abs_error":maximum,"issues":issues,
            "derived_fits":derived,
            "status":"verified" if not issues and maximum is not None and maximum <= TOLERANCE else "failed",
            "note":"Numerical consistency of the sealed least-squares demonstration. Not proof of evolutionary discovery or empirical physical validity."}


def protocol_claims() -> dict[str, Any]:
    return {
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
        "claims": protocol_claims(),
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
            data = load_experiment(path.stem)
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
    seal = data.get("content_sha256")
    if not isinstance(seal, str) or len(seal) != 64 or any(c not in "0123456789abcdef" for c in seal):
        raise ArtifactError("missing or invalid representation content hash")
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
    recorded = data.get("verification")
    if not isinstance(recorded, dict) or recorded.get("status") != "verified" or recorded.get("issues") != []:
        raise ArtifactError("invalid recorded verification status")
    # Recorded verifier metadata is historical; the separate load-time result is authoritative
    # for the current numerical check. No claim of authenticity is made.
    return data


def graph_from_record(data: dict[str, Any]) -> dict[str, Any]:
    """Build graph from one already validated record; no second filesystem read."""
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
        {"from": f"evaluation:{eid}", "to": f"observations:held:{eid}", "rel": "evaluates_on"},
        {"from": f"evaluation:{eid}", "to": f"observations:train:{eid}", "rel": "evaluates_on"},
        {"from": f"evaluation:{eid}", "to": f"representation:A:{eid}", "rel": "evaluates"},
        {"from": f"evaluation:{eid}", "to": f"representation:B:{eid}", "rel": "evaluates"},
        {"from": f"verification:{eid}", "to": f"evaluation:{eid}", "rel": "verifies"},
        {"from": f"artifact:{eid}", "to": f"experiment:{eid}", "rel": "derived_from"},
    ]
    return {
        "experiment_id": eid,
        "protocol_id": PROTOCOL_ID,
        "content_sha256": data["content_sha256"],
        "nodes": nodes,
        "edges": edges,
        "unavailable": [
            {"rel": "evolved_from", "note": "No evolutionary ancestry for this closed-form demonstration."},
            {"rel": "controls_geographic_entity", "note": "No coupling to maritime entities."},
        ],
        "read_only": True,
        "refit_performed": False,
        "independent_reference_recomputation_on_load": True,
    }


def evidence_graph(experiment_id: str) -> dict[str, Any]:
    data = load_experiment(experiment_id)
    if data is None:
        raise ArtifactError("experiment not found")
    return graph_from_record(data)


def evidence_bundle(experiment_id: str) -> dict[str, Any] | None:
    data = load_experiment(experiment_id)
    if data is None:
        return None
    return {"experiment": data, "graph": graph_from_record(data)}


def protocol_manifest() -> dict[str, Any]:
    path = ROOT / "artifacts" / "studio" / "increment_14_protocol.json"
    if path.is_file():
        import json
        return json.loads(path.read_text(encoding="utf-8"))
    return {"protocol_id": PROTOCOL_ID, "evidence_schema": EVIDENCE_SCHEMA}
