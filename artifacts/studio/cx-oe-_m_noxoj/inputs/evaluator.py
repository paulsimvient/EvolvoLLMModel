"""OpenEvolve evaluator for typed computational composition.

Fitness uses development fixtures only. Assessment fixtures are never used for
combined_score. Exact reconstruction is required before efficiency credit.
All representation overhead is recorded.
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

from datasets import assessment_fixtures, development_fixtures  # noqa: E402
from transform_runtime import (  # noqa: E402
    parse_transform_source,
    roundtrip,
    simplify_redundant,
    structural_fingerprint,
)

MAX_BYTES = 3072


def _partition_metrics(spec: dict[str, Any], fixtures: list[tuple[str, bytes]]) -> dict[str, Any]:
    original = 0
    encoded_total = 0
    header_total = 0
    passed = 0
    cases = 0
    observations = []
    for name, data in fixtures:
        cases += 1
        original += len(data)
        try:
            encoded, decoded, ok, overhead = roundtrip(spec, data)
        except (ValueError, TypeError, OverflowError) as exc:
            encoded = data
            decoded = b""
            ok = False
            overhead = {"header_bytes": 0, "total_encoded": len(data), "original_bytes": len(data)}
            err = str(exc)
        else:
            err = None
        encoded_total += len(encoded)
        header_total += int(overhead.get("header_bytes") or 0)
        passed += int(ok)
        observations.append({
            "fixture": name,
            "input_bytes": len(data),
            "encoded_bytes": len(encoded),
            "header_bytes": overhead.get("header_bytes"),
            "exact": ok,
            "error": err,
            "input_preview": list(data[:12]),
            "decoded_preview": list(decoded[:12]),
        })
    exact = 1.0 if passed == cases and cases > 0 else 0.0
    ratio = (original / encoded_total) if encoded_total > 0 and exact == 1.0 else 0.0
    efficiency = min(ratio, 4.0) / 4.0 if exact == 1.0 else 0.0
    combined = exact * (0.5 + 0.5 * efficiency)
    return {
        "metrics": {
            "combined_score": float(combined),
            "exact_reconstruction": float(exact),
            "fixtures_passed": float(passed),
            "fixtures_total": float(cases),
            "original_bytes": float(original),
            "encoded_bytes": float(encoded_total),
            "header_overhead_bytes": float(header_total),
            "compression_ratio": float(ratio),
            "valid_transform": 1.0,
        },
        "observations": observations,
    }


def inspect_source(source: str, validation: bool = False) -> dict[str, Any]:
    try:
        spec = parse_transform_source(source)
        simplified = simplify_redundant(spec)
        dev = _partition_metrics(spec, development_fixtures())
        metrics = dict(dev["metrics"])
        metrics["structural_fingerprint"] = 0.0  # placeholder numeric slot unused
        result: dict[str, Any] = {
            "metrics": metrics,
            "spec": spec,
            "simplified_spec": simplified,
            "structural_fingerprint": structural_fingerprint(spec),
            "simplified_fingerprint": structural_fingerprint(simplified),
            "redundant_identity_only": structural_fingerprint(spec) != structural_fingerprint(simplified)
            and len(simplified["composition"]) < len(spec["composition"]),
            "observations": dev["observations"],
            "partition": "development",
        }
        if validation:
            assess = _partition_metrics(spec, assessment_fixtures())
            result["assessment"] = {
                "metrics": assess["metrics"],
                "observations": assess["observations"],
                "partition": "assessment",
            }
            result["validation"] = {
                "dev_exact_reconstruction": metrics["exact_reconstruction"],
                "dev_compression_ratio": metrics["compression_ratio"],
                "dev_header_overhead_bytes": metrics["header_overhead_bytes"],
                "assess_exact_reconstruction": assess["metrics"]["exact_reconstruction"],
                "assess_compression_ratio": assess["metrics"]["compression_ratio"],
                "assess_header_overhead_bytes": assess["metrics"]["header_overhead_bytes"],
                "generalizes_exact": assess["metrics"]["exact_reconstruction"] == 1.0,
            }
            # Fitness must not include assessment scores.
            assert "assess" not in str(metrics.get("combined_score"))
        return result
    except (ValueError, TypeError, SyntaxError) as exc:
        return {
            "metrics": {
                "combined_score": 0.0,
                "exact_reconstruction": 0.0,
                "fixtures_passed": 0.0,
                "fixtures_total": float(len(development_fixtures())),
                "original_bytes": 0.0,
                "encoded_bytes": 0.0,
                "header_overhead_bytes": 0.0,
                "compression_ratio": 0.0,
                "valid_transform": 0.0,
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
        # Development-only metrics for search.
        metrics = inspect_source(raw.decode("utf-8"), validation=False)["metrics"]
    ledger = os.environ.get("EVOSTRATEGY_EVAL_LEDGER")
    if ledger:
        try:
            source = raw.decode("utf-8") if len(raw) <= MAX_BYTES else ""
            with open(ledger, "a", encoding="utf-8") as handle:
                handle.write(json.dumps({
                    "source": source,
                    "metrics": metrics,
                    "error": None if metrics.get("valid_transform") else "invalid_transform",
                    "partition": "development",
                }, allow_nan=False) + "\n")
        except OSError:
            pass
    return {k: float(v) for k, v in metrics.items() if isinstance(v, (int, float))}


def review(program_path: str) -> dict[str, Any]:
    source = Path(program_path).read_text(encoding="utf-8")
    inspected = inspect_source(source, validation=True)
    return {
        "exact_reconstruction": inspected["metrics"]["exact_reconstruction"] == 1.0,
        "compression_ratio": inspected["metrics"]["compression_ratio"],
        "header_overhead_bytes": inspected["metrics"]["header_overhead_bytes"],
        "fixtures_passed": inspected["metrics"]["fixtures_passed"],
        "fixtures_total": inspected["metrics"]["fixtures_total"],
        "structural_fingerprint": inspected.get("structural_fingerprint"),
        "simplified_fingerprint": inspected.get("simplified_fingerprint"),
        "spec": inspected.get("spec"),
        "validation": inspected.get("validation"),
        "assessment": inspected.get("assessment"),
    }
