"""Independent scalar checks and provenance for historical mathematics only.

No archived program or evaluator is imported or executed. Recorded provenance
is not proof of which evaluator bytes actually ran.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from pathlib import Path
from typing import Any

from evostrategy.studio.paths import ROOT

MATH_LOGS = {
    "openevolve_diff_run": "openevolve_20261204_133550.log",
    "openevolve_full_rewrite_run": "openevolve_20261204_133715.log",
}
MAX_BYTES = 2_000_000
POINT = re.compile(r"Found solution at x=(-?\d+\.\d{4}), y=(-?\d+\.\d{4}) with value=(-?\d+\.\d{4})\Z")


def bounded_bytes(path: Path, root: Path) -> bytes:
    if not path.resolve().is_relative_to(root.resolve()) or path.is_symlink():
        raise ValueError("archive path escapes permitted root or is a symlink")
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("missing or oversized archive file")
    with path.open("rb") as stream:
        payload = stream.read(MAX_BYTES + 1)
    if len(payload) > MAX_BYTES:
        raise ValueError("archive file exceeds byte limit")
    return payload


def strict_json(payload: bytes | str) -> Any:
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError("duplicate JSON key")
            out[k] = v
        return out
    def reject(value):
        raise ValueError("nonfinite JSON constant: " + value)
    obj = json.loads(payload, object_pairs_hook=pairs, parse_constant=reject)
    # JSON exponent overflow also produces an infinite Python float.
    pending = [obj]
    while pending:
        v = pending.pop()
        if isinstance(v, float) and not math.isfinite(v):
            raise ValueError("nonfinite JSON number")
        if isinstance(v, dict):
            pending.extend(v.values())
        elif isinstance(v, list):
            pending.extend(v)
    return obj


def _recorded_file(relative: str) -> tuple[dict, str]:
    try:
        raw = bounded_bytes(ROOT / relative, ROOT)
        return {"path": relative, "sha256": hashlib.sha256(raw).hexdigest(), "status": "available"}, raw.decode("utf-8")
    except (OSError, ValueError, UnicodeError) as exc:
        return {"path": relative, "status": "unavailable", "reason": str(exc)}, ""


def provenance_inventory(run: str) -> dict:
    if run not in MATH_LOGS:
        return {"status": "outside_standalone_mathematical_scope"}
    log_path = "artifacts/phase0/" + run + "/logs/" + MATH_LOGS[run]
    log_record, log = _recorded_file(log_path)
    vendor_record, vendor = _recorded_file("artifacts/phase0/vendor_shas.txt")
    host_record, host = _recorded_file("artifacts/phase0/execution_log.md")
    freeze_record, _ = _recorded_file("artifacts/phase0/requirements-phase0-freeze.txt")
    def unique(pattern, source):
        values = set(re.findall(pattern, source, re.MULTILINE))
        return next(iter(values)) if len(values) == 1 else None
    return {
        "status": "partial_recorded_provenance",
        "run": run,
        "sources": [log_record, vendor_record, host_record, freeze_record],
        "recorded_evaluator_path": unique(r"Successfully loaded evaluation function from ([^\r\n]+)", log),
        "recorded_openevolve_revision": unique(r"^=== openevolve ===\r?\n([0-9a-f]{40})$", vendor),
        "recorded_model": unique(r"Initialized OpenAI LLM with model: ([^\r\n]+)", log),
        "recorded_seed": unique(r"Set random seed to (\d+) for reproducibility", log),
        "recorded_host": unique(r"^Host: (.+)$", host),
        "recorded_python": unique(r"^Python: (.+)$", host),
        "executed_evaluator_sha256": None,
        "exact_environment_established": False,
        "combined_score_reproduced": False,
        "historical_execution_reproduced": False,
        "note": "Run log, checkout report and partial environment report are historical statements. Exact executed evaluator bytes and full dependency lock are not established.",
    }


def scalar_check(raw: dict, run: str, *, conflicting: bool = False) -> dict:
    base = {"objective_id": "fm_sin_cos_quad_v1", "scope": "fixed documented formula at reported rounded coordinates",
            "source_executed": False, "combined_score_reproduced": False, "historical_execution_reproduced": False}
    if run not in MATH_LOGS:
        return {**base, "status": "outside_standalone_mathematical_scope"}
    if conflicting:
        return {**base, "status": "withheld_conflicting_observations"}
    metrics = raw.get("metrics")
    if not isinstance(metrics, dict) or type(metrics.get("runs_successfully")) not in (int, float) or metrics["runs_successfully"] != 1 or metrics.get("error"):
        return {**base, "status": "unavailable_no_successful_recorded_point"}
    try:
        artifact = raw.get("artifacts_json")
        if not isinstance(artifact, str) or len(artifact) > 100_000:
            raise ValueError("missing or oversized point artifact")
        data = strict_json(artifact)
        if not isinstance(data, dict):
            raise ValueError("point artifact not an object")
        m = POINT.fullmatch(str(data.get("stage1_result", "")))
        if not m:
            raise ValueError("no recognized four-decimal reported point")
        x, y, value = map(float, m.groups())
        if not all(map(math.isfinite, (x, y, value))) or not (-5 <= x <= 5 and -5 <= y <= 5):
            raise ValueError("point outside documented bounds")
    except (ValueError, TypeError, OverflowError, RecursionError) as exc:
        return {**base, "status": "unavailable", "reason": str(exc)}
    computed = math.sin(x)*math.cos(y) + math.sin(x*y) + (x*x+y*y)/20.0
    discrepancy = abs(computed-value)
    # Four-decimal coordinates and value. A conservative local mean-value
    # bound assumes nearest rounding, not exact unrounded evaluator outputs.
    r = 0.00005
    gx = 1 + abs(y)+r + (abs(x)+r)/10
    gy = 1 + abs(x)+r + (abs(y)+r)/10
    limit = r*(1+gx+gy) + 1e-12
    return {**base, "status": "consistent_with_reported_rounding" if discrepancy <= limit else "inconsistent_with_reported_rounding",
            "x": x, "y": y, "recorded_objective": value, "independent_objective": computed,
            "absolute_discrepancy": discrepancy, "rounding_bound": limit,
            "recorded_combined_score": metrics.get("combined_score"),
            "note": "Assumes nearest four-decimal rounding and the documented formula. Consistency of a reported point is not a reproduction of the search, evaluator, combined score or learning."}
