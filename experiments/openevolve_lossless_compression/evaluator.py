"""OpenEvolve evaluator for bounded lossless reconstruction efficiency.

Candidate text is data: never import, compile for execution, eval or exec it.
Exact reconstruction is required before any representation-efficiency credit.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from codec_runtime import parse_codec_source, roundtrip  # noqa: E402
from fixtures import all_fixtures  # noqa: E402

MAX_BYTES = 2048


def _metrics_for_spec(spec: dict[str, Any]) -> dict[str, float]:
    original = 0
    encoded_total = 0
    passed = 0
    cases = 0
    for _name, data in all_fixtures():
        cases += 1
        original += len(data)
        try:
            encoded, _decoded, ok = roundtrip(spec, data)
        except (ValueError, TypeError, OverflowError):
            encoded = data
            ok = False
        encoded_total += len(encoded)
        if ok:
            passed += 1
    exact = 1.0 if passed == cases and cases > 0 else 0.0
    ratio = (original / encoded_total) if encoded_total > 0 else 0.0
    # Efficiency credit only after exact reconstruction on every fixture.
    efficiency = min(ratio, 4.0) / 4.0 if exact == 1.0 else 0.0
    combined = exact * (0.5 + 0.5 * efficiency)
    return {
        "combined_score": float(combined),
        "exact_reconstruction": float(exact),
        "fixtures_passed": float(passed),
        "fixtures_total": float(cases),
        "original_bytes": float(original),
        "encoded_bytes": float(encoded_total),
        "compression_ratio": float(ratio if exact == 1.0 else 0.0),
        "valid_codec": 1.0,
    }


def inspect_source(source: str, validation: bool = False) -> dict[str, Any]:
    try:
        spec = parse_codec_source(source)
        metrics = _metrics_for_spec(spec)
        observations = []
        for name, data in all_fixtures():
            encoded, decoded, ok = roundtrip(spec, data)
            observations.append({
                "fixture": name,
                "input_bytes": len(data),
                "encoded_bytes": len(encoded),
                "exact": ok,
                "input_preview": list(data[:16]),
                "decoded_preview": list(decoded[:16]),
            })
        result: dict[str, Any] = {
            "metrics": metrics,
            "spec": spec,
            "observations": observations,
        }
        if validation:
            result["validation"] = {
                "exact_reconstruction": metrics["exact_reconstruction"],
                "compression_ratio": metrics["compression_ratio"],
                "fixtures_passed": metrics["fixtures_passed"],
                "fixtures_total": metrics["fixtures_total"],
            }
        return result
    except (ValueError, TypeError, SyntaxError) as exc:
        return {
            "metrics": {
                "combined_score": 0.0,
                "exact_reconstruction": 0.0,
                "fixtures_passed": 0.0,
                "fixtures_total": float(len(all_fixtures())),
                "original_bytes": 0.0,
                "encoded_bytes": 0.0,
                "compression_ratio": 0.0,
                "valid_codec": 0.0,
            },
            "error": str(exc),
            "observations": [],
        }


def evaluate(program_path: str) -> dict[str, float]:
    path = Path(program_path)
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        metrics = inspect_source("# too large")["metrics"]
    else:
        metrics = inspect_source(raw.decode("utf-8"))["metrics"]
    ledger = os.environ.get("EVOSTRATEGY_EVAL_LEDGER")
    if ledger:
        try:
            source = raw.decode("utf-8") if len(raw) <= MAX_BYTES else ""
            with open(ledger, "a", encoding="utf-8") as handle:
                handle.write(json.dumps({
                    "source": source,
                    "metrics": metrics,
                    "error": None if metrics.get("valid_codec") else "invalid_codec",
                }, allow_nan=False) + "\n")
        except OSError:
            pass
    return {k: float(v) for k, v in metrics.items()}


def review(program_path: str) -> dict[str, Any]:
    source = Path(program_path).read_text(encoding="utf-8")
    inspected = inspect_source(source, validation=True)
    return {
        "exact_reconstruction": inspected["metrics"]["exact_reconstruction"] == 1.0,
        "compression_ratio": inspected["metrics"]["compression_ratio"],
        "fixtures_passed": inspected["metrics"]["fixtures_passed"],
        "fixtures_total": inspected["metrics"]["fixtures_total"],
        "spec": inspected.get("spec"),
        "validation": inspected.get("validation"),
    }
