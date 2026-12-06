"""Run-scoped native OpenEvolve evidence. No candidate source execution."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from pathlib import Path


def read_json(path: Path):
    with path.open("rb") as f:
        data = f.read(128_001)
    if len(data) > 128_000:
        raise ValueError("artifact too large")
    return json.loads(data)


def sha(source: str) -> str:
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def atomic_json(path: Path, data: dict):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, sort_keys=True, allow_nan=False), encoding="utf-8")
    tmp.replace(path)


def metrics_only(value):
    if not isinstance(value, dict):
        return {}
    result = {}
    for k, v in value.items():
        if not isinstance(k, str) or type(v) not in (int, float):
            continue
        try:
            if math.isfinite(v):
                result[k] = v
        except OverflowError:
            continue
    return result


def load_trusted_evaluator(path: Path):
    spec = importlib.util.spec_from_file_location("evostrategy_trusted_benchmark", path)
    if spec is None or spec.loader is None:
        raise ValueError("trusted evaluator unavailable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def detail(out: Path, benchmark: str, evaluator: Path, status: str, best_metrics: dict,
           best_source: str | None):
    warnings = []
    manifest_path = out / "studio_manifest.json"
    manifest = None
    try:
        if manifest_path.is_file():
            manifest = read_json(manifest_path)
    except (OSError, ValueError, TypeError) as exc:
        warnings.append("Manifest unreadable: " + str(exc))
    pinned = (isinstance(manifest, dict) and manifest.get("run_id") == out.name
              and manifest.get("benchmark_id") == benchmark
              and manifest.get("evaluator_sha256") == file_sha(evaluator))
    candidates = {}
    conflicts = set()
    for path in sorted(out.glob("checkpoints/checkpoint_*/programs/*.json")):
        try:
            raw = read_json(path)
            pid, source = raw.get("id"), raw.get("code")
            if not isinstance(pid, str) or pid != path.stem or not isinstance(source, str):
                raise ValueError("invalid native identity or source")
            if len(source.encode("utf-8")) > 8192:
                raise ValueError("source too large")
            parent = raw.get("parent_id")
            if parent is not None and not isinstance(parent, str):
                raise ValueError("invalid parent identity")
            rec = {"candidate_id": "native:" + pid, "native_id": pid, "source": source,
                   "source_sha256": sha(source), "parent_id": parent,
                   "iteration": raw.get("iteration_found"), "generation": raw.get("generation"),
                   "metrics": metrics_only(raw.get("metrics")), "checkpoints": [path.parent.parent.name]}
            old = candidates.get(pid)
            if old:
                if any(old[k] != rec[k] for k in ("source_sha256", "parent_id", "metrics", "iteration")):
                    conflicts.add(pid)
                else:
                    old["checkpoints"].extend(rec["checkpoints"])
            else:
                candidates[pid] = rec
        except (OSError, ValueError, TypeError, AttributeError) as exc:
            warnings.append(path.name + ": " + str(exc))
    for pid in conflicts:
        candidates.pop(pid, None)
        warnings.append("Conflicting checkpoint records for " + pid)
    best_id = best_metrics.get("program_id")
    best_candidate_id = None
    if isinstance(best_source, str) and best_source:
        if isinstance(best_id, str) and best_id not in conflicts:
            old = candidates.get(best_id)
            if old and old["source_sha256"] != sha(best_source):
                warnings.append("Best pointer conflicts with native checkpoint source")
            else:
                if not old:
                    candidates[best_id] = {"candidate_id": "native:" + best_id,
                        "native_id": best_id, "source": best_source, "source_sha256": sha(best_source),
                        "parent_id": None, "iteration": best_metrics.get("iteration"),
                        "metrics": metrics_only(best_metrics), "checkpoints": [],
                        "parent_unavailable": True}
                best_candidate_id = "native:" + best_id
        elif best_id is None:
            warnings.append("Best source has no recorded native identity")
    attempts = []
    ledger = out / "evaluation_attempts.jsonl"
    if ledger.is_file():
        try:
            with ledger.open(encoding="utf-8") as f:
                for idx, line in enumerate(f, 1):
                    try:
                        if len(line) > 128_000:
                            raise ValueError("oversized evaluator record")
                        raw = json.loads(line)
                        source = raw.get("source")
                        if not isinstance(source, str) or sha(source) != raw.get("source_sha256"):
                            raise ValueError("attempt source identity mismatch")
                        linked = [c["native_id"] for c in candidates.values()
                                  if c["source_sha256"] == raw["source_sha256"]]
                        attempts.append({"candidate_id": "attempt:" + str(idx), "attempt": idx,
                                         "source": source, "source_sha256": raw["source_sha256"],
                                         "metrics": metrics_only(raw.get("metrics")), "error": raw.get("error"),
                                         "matching_native_ids": linked, "parent_id": None})
                    except (ValueError, TypeError, AttributeError) as exc:
                        warnings.append("Unreadable attempt " + str(idx) + ": " + str(exc))
        except (OSError, UnicodeError) as exc:
            warnings.append("Evaluator ledger unavailable: " + str(exc))
    else:
        warnings.append("No evaluator attempt ledger; checkpoints may omit rejected candidates.")
    if not pinned:
        warnings.append("Evaluator hash not pinned or does not match current trusted evaluator; replay withheld.")
    baseline = None
    if pinned:
        mod = load_trusted_evaluator(evaluator)
        seed = out / "inputs" / "initial_program.py"
        if seed.is_file() and file_sha(seed) == manifest.get("initial_sha256"):
            try:
                seed_source = seed.read_text(encoding="utf-8")
                baseline = {"source_sha256": sha(seed_source), "source": seed_source,
                            "inspection": mod.inspect_source(seed_source, validation=status == "complete")}
            except (OSError, ValueError, SyntaxError) as exc:
                warnings.append("Seed inspection failed: " + str(exc))
        else:
            warnings.append("Launch seed unavailable or hash mismatch; seed comparison withheld.")
        for rec in list(candidates.values()) + attempts:
            try:
                rec["inspection"] = mod.inspect_source(rec["source"], validation=status == "complete")
                actual = rec["inspection"]["metrics"]
                common = set(rec["metrics"]) & set(actual)
                rec["metric_check"] = ("matched" if all(math.isclose(rec["metrics"][k], actual[k], rel_tol=1e-9, abs_tol=1e-12) for k in common) else "mismatch") if common else "unavailable"
            except (ValueError, SyntaxError, RecursionError, OverflowError) as exc:
                rec["inspection_error"] = str(exc)
    for rec in candidates.values():
        parent = rec.get("parent_id")
        if parent and parent not in candidates:
            rec["parent_unavailable"] = True
    return {"benchmark_id": benchmark, "manifest": manifest, "evaluator_matches_manifest": pinned,
            "candidates": list(candidates.values()), "attempts": attempts,
            "best_candidate_id": best_candidate_id, "warnings": warnings, "baseline": baseline,
            "attempt_ledger_present": ledger.is_file(),
            "lineage_coverage": "native checkpoint records only; missing parents are not inferred",
            "validation_available": pinned and status == "complete"}
