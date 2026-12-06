"""Run-scoped native OpenEvolve evidence. No candidate source execution."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evostrategy.studio.evidence_integrity import (
    EVIDENCE_SCHEMA,
    ArtifactError,
    atomic_record,
    provenance,
    read_record,
)
from evostrategy.studio.paths import ROOT

INDEPENDENT_VERIFY = ROOT / "experiments" / "openevolve_sorting_network" / "independent_verify.py"
REFERENCE_NETWORK = ROOT / "experiments" / "openevolve_sorting_network" / "reference_network.py"
VERIFIER_VERSION = "independent_verify_v1"
REQUIRED_SORTING_METRICS = (
    "exhaustive_binary_passed",
    "exhaustive_binary_cases",
    "comparators",
)
INVENTORY_REQUIRED = (
    "inputs/initial_program.py",
    "inputs/evaluator.py",
    "inputs/config.yaml",
    "best/best_program.py",
    "best/best_program_info.json",
    "evaluation_attempts.jsonl",
    "studio_manifest.json",
)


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


def load_independent_sorting_verify():
    path = INDEPENDENT_VERIFY
    spec = importlib.util.spec_from_file_location("evostrategy_sorting_independent_verify", path)
    if spec is None or spec.loader is None:
        raise ValueError("independent verifier unavailable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_known_reference() -> dict:
    spec = importlib.util.spec_from_file_location("evostrategy_sorting_reference", REFERENCE_NETWORK)
    if spec is None or spec.loader is None:
        raise ValueError("known reference unavailable")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    meta = mod.reference_metadata()
    verified = mod.verify_reference()
    return {
        **meta,
        "source_sha256": sha(meta["source"]),
        "verification": {
            "zero_one_verified": verified.get("zero_one_verified"),
            "exhaustive_binary_passed": verified.get("exhaustive_binary_passed"),
            "exhaustive_binary_cases": verified.get("exhaustive_binary_cases"),
            "comparators": verified.get("comparators"),
            "status": verified.get("status"),
            "implementation": verified.get("implementation"),
        },
    }


def probe_model_digest(model: str | None) -> str | None:
    """Best-effort Ollama model digest; None when unavailable."""
    if not isinstance(model, str) or not model:
        return None
    try:
        import urllib.request

        with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=2) as response:
            payload = json.loads(response.read().decode("utf-8"))
        for entry in payload.get("models") or []:
            name = entry.get("name") or entry.get("model")
            if name == model:
                digest = entry.get("digest")
                return digest if isinstance(digest, str) else None
    except (OSError, ValueError, TypeError, TimeoutError):
        return None
    return None


def _rel(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def collect_evidence_inventory(out: Path) -> list[dict[str, Any]]:
    """Relative paths, sizes and SHA-256 for terminal experiment artifacts."""
    entries: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(path: Path) -> None:
        if not path.is_file() or path.is_symlink():
            return
        rel = _rel(path, out)
        if rel in seen or rel.startswith("sealed/"):
            return
        seen.add(rel)
        entries.append({"path": rel, "size": path.stat().st_size, "sha256": file_sha(path)})

    for rel in INVENTORY_REQUIRED:
        add(out / rel)
    checkpoints = out / "checkpoints"
    if checkpoints.is_dir():
        for path in sorted(checkpoints.rglob("*.json")):
            add(path)
    log = out / "studio_run.log"
    if log.is_file():
        add(log)
    return sorted(entries, key=lambda item: item["path"])


def verify_evidence_inventory(out: Path, inventory: list | None) -> dict[str, Any]:
    """Compare sealed inventory against on-disk artifacts."""
    missing: list[str] = []
    modified: list[str] = []
    inconsistent: list[str] = []
    if not isinstance(inventory, list) or not inventory:
        return {
            "status": "missing_inventory",
            "missing": list(INVENTORY_REQUIRED),
            "modified": [],
            "inconsistent": ["sealed inventory absent or empty"],
            "ok": False,
        }
    by_path = {}
    for item in inventory:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str):
            inconsistent.append("malformed inventory entry")
            continue
        path = item["path"]
        if path in by_path:
            inconsistent.append("duplicate inventory path: " + path)
        by_path[path] = item
    for rel in INVENTORY_REQUIRED:
        item = by_path.get(rel)
        disk = out / rel
        if item is None:
            missing.append(rel)
            continue
        if not disk.is_file():
            missing.append(rel)
            continue
        size = disk.stat().st_size
        digest = file_sha(disk)
        if item.get("sha256") != digest or item.get("size") != size:
            modified.append(rel)
    for rel, item in by_path.items():
        if rel in INVENTORY_REQUIRED:
            continue
        disk = out / rel
        if not disk.is_file():
            missing.append(rel)
            continue
        if item.get("sha256") != file_sha(disk) or item.get("size") != disk.stat().st_size:
            modified.append(rel)
    # Checkpoint presence: sealed inventory may list programs; absence is missing.
    checkpoint_entries = [p for p in by_path if p.startswith("checkpoints/")]
    if not checkpoint_entries and (out / "checkpoints").is_dir():
        inconsistent.append("checkpoints directory present but no checkpoint entries sealed")
    status = "intact"
    if missing or modified or inconsistent:
        status = "inconsistent" if (modified or inconsistent) else "incomplete"
    return {
        "status": status,
        "missing": sorted(set(missing)),
        "modified": sorted(set(modified)),
        "inconsistent": inconsistent,
        "ok": status == "intact",
        "sealed_entry_count": len(by_path),
    }


def _metric_agreement(recorded: dict, independent: dict) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    for key in REQUIRED_SORTING_METRICS:
        if key not in recorded:
            reasons.append("missing_recorded_metric:" + key)
            continue
        if key not in independent:
            reasons.append("missing_independent_metric:" + key)
            continue
        try:
            if int(recorded[key]) != int(independent[key]):
                reasons.append("metric_mismatch:" + key)
        except (TypeError, ValueError):
            reasons.append("metric_uncomparable:" + key)
    return (not reasons), reasons


def assess_dispositions(
    *,
    benchmark: str,
    execution_status: str,
    best_source: str | None,
    recorded_metrics: dict,
    evaluator_review: dict | None,
    attempt_count: int,
    seed_source: str | None,
    attempt_ledger_present: bool | None = None,
    evaluator_matches_manifest: bool | None = None,
    candidate_identity_conflict: bool = False,
    seal_valid: bool | None = None,
    inventory_ok: bool | None = None,
) -> dict:
    """Separate execution, correctness, evidence, improvement and acceptance."""
    execution = (
        execution_status
        if execution_status in ("complete", "failed", "running", "queued", "interrupted")
        else "unknown"
    )
    computational_correctness = "unknown"
    evidence_completeness = "incomplete"
    evidence_status = "unavailable"
    scientific = "not_accepted"
    reasons: list[str] = []
    independent = None
    reference = None
    recorded_improvement = {
        "vs_seed": False,
        "vs_known_reference": False,
        "seed_comparators": None,
        "known_reference_comparators": None,
        "best_comparators": None,
    }

    if execution != "complete":
        reasons.append("execution_incomplete")
        return {
            "execution_status": execution,
            "computational_correctness": computational_correctness,
            "evidence_completeness": evidence_completeness,
            "evidence_verification_status": evidence_status,
            "recorded_improvement": recorded_improvement,
            "scientific_acceptance": scientific,
            "reasons": reasons,
            "independent_verification": independent,
            "reference_comparison": reference,
            "note": (
                "Execution completion, computational correctness, evidence completeness, "
                "recorded improvement and scientific acceptance are independent dispositions."
            ),
        }

    # Explicit False fails; None means the caller did not assert that gate.
    gates_failed = False
    if attempt_ledger_present is False or attempt_count <= 0:
        reasons.append("attempt_ledger_missing_or_empty")
        gates_failed = True
    if evaluator_matches_manifest is False:
        reasons.append("evaluator_manifest_mismatch")
        gates_failed = True
    if candidate_identity_conflict:
        reasons.append("candidate_identity_conflict")
        gates_failed = True
    if seal_valid is False:
        reasons.append("invalid_or_missing_seal")
        gates_failed = True
    if inventory_ok is False:
        reasons.append("evidence_inventory_incomplete_or_modified")
        gates_failed = True

    if not best_source:
        reasons.append("missing_best_source")
        evidence_completeness = "incomplete"
        evidence_status = "incomplete"
    elif benchmark == "sorting":
        try:
            known = load_known_reference()
            independent = load_independent_sorting_verify().verify_source(best_source)
            if independent.get("status") == "invalid":
                computational_correctness = "invalid"
                evidence_completeness = "incomplete"
                evidence_status = "failed"
                reasons.append("independent_parse_failed")
            else:
                recorded = dict(recorded_metrics)
                if isinstance(evaluator_review, dict):
                    for key in REQUIRED_SORTING_METRICS:
                        if key not in recorded and key in evaluator_review:
                            recorded[key] = evaluator_review[key]
                if independent.get("exhaustive_binary_cases") is not None:
                    recorded.setdefault(
                        "exhaustive_binary_cases", independent["exhaustive_binary_cases"]
                    )
                agreed, metric_reasons = _metric_agreement(
                    recorded,
                    {
                        "exhaustive_binary_passed": independent.get("exhaustive_binary_passed"),
                        "exhaustive_binary_cases": independent.get("exhaustive_binary_cases"),
                        "comparators": independent.get("comparators"),
                    },
                )
                reasons.extend(metric_reasons)
                if independent.get("zero_one_verified"):
                    computational_correctness = "correct"
                else:
                    computational_correctness = "incorrect"
                    reasons.append("network_not_exhaustively_correct")
                if gates_failed or metric_reasons or not agreed:
                    evidence_completeness = "inconsistent" if metric_reasons or gates_failed else "incomplete"
                    # Never classify incomplete/inconsistent evidence as verified.
                    evidence_status = "inconsistent" if metric_reasons or gates_failed else "incomplete"
                else:
                    evidence_completeness = "complete"
                    evidence_status = "verified"
                    if computational_correctness == "incorrect":
                        evidence_status = "verified_incorrect"

            seed_v = None
            if seed_source:
                seed_v = load_independent_sorting_verify().verify_source(seed_source)
            best_v = independent or {}
            known_comps = known.get("comparators")
            recorded_improvement = {
                "vs_seed": bool(
                    seed_v
                    and seed_v.get("zero_one_verified")
                    and best_v.get("zero_one_verified")
                    and isinstance(seed_v.get("comparators"), int)
                    and isinstance(best_v.get("comparators"), int)
                    and best_v["comparators"] < seed_v["comparators"]
                ),
                "vs_known_reference": bool(
                    best_v.get("zero_one_verified")
                    and isinstance(best_v.get("comparators"), int)
                    and isinstance(known_comps, int)
                    and best_v["comparators"] < known_comps
                ),
                "seed_comparators": seed_v.get("comparators") if seed_v else None,
                "known_reference_comparators": known_comps,
                "best_comparators": best_v.get("comparators"),
            }
            reference = {
                "seed_comparators": recorded_improvement["seed_comparators"],
                "seed_zero_one_verified": seed_v.get("zero_one_verified") if seed_v else None,
                "known_reference_id": known.get("reference_id"),
                "known_reference_comparators": known_comps,
                "known_reference_zero_one_verified": (known.get("verification") or {}).get(
                    "zero_one_verified"
                ),
                "known_reference_construction": known.get("construction"),
                "known_reference_evolutionary_discovery": False,
                "best_comparators": recorded_improvement["best_comparators"],
                "best_zero_one_verified": best_v.get("zero_one_verified"),
                "improved_vs_seed": recorded_improvement["vs_seed"],
                "improved_vs_known_reference": recorded_improvement["vs_known_reference"],
                # Back-compat alias: seed-only compactness improvement.
                "improved_compactness": recorded_improvement["vs_seed"],
            }
        except (OSError, ValueError, TypeError) as exc:
            evidence_completeness = "incomplete"
            evidence_status = "failed"
            reasons.append("independent_verify_error:" + str(exc))
    else:
        if isinstance(evaluator_review, dict) and evaluator_review.get("status") in (
            "reviewed",
            None,
        ):
            if gates_failed:
                evidence_completeness = "incomplete"
                evidence_status = "incomplete"
            else:
                evidence_completeness = "complete"
                evidence_status = "reviewed_same_evaluator"
                computational_correctness = "reviewed"
            reasons.append("scalar_uses_trusted_evaluator_replay_not_independent_impl")
        else:
            evidence_completeness = "incomplete"
            evidence_status = "incomplete"
            reasons.append("scalar_review_unavailable")

    if (
        evidence_status == "verified"
        and evidence_completeness == "complete"
        and computational_correctness == "correct"
        and recorded_improvement.get("vs_seed")
        and not gates_failed
    ):
        scientific = "candidate_improvement_recorded"
        reasons.append("shorter_correct_network_vs_seed")
    else:
        scientific = "not_accepted"
        if not recorded_improvement.get("vs_seed"):
            reasons.append("no_verified_improvement_over_seed")
        # Native best pointer never grants acceptance by itself.
        reasons.append("acceptance_not_inferred_from_native_best_pointer")

    # Deduplicate while preserving order.
    deduped: list[str] = []
    for reason in reasons:
        if reason not in deduped:
            deduped.append(reason)

    return {
        "execution_status": execution,
        "computational_correctness": computational_correctness,
        "evidence_completeness": evidence_completeness,
        "evidence_verification_status": evidence_status,
        "recorded_improvement": recorded_improvement,
        "scientific_acceptance": scientific,
        "reasons": deduped,
        "independent_verification": independent,
        "reference_comparison": reference,
        "attempt_records_retained": attempt_count,
        "note": (
            "Execution completion, computational correctness, evidence completeness, "
            "recorded improvement and scientific acceptance are independent dispositions. "
            "Green software status is not acceptance."
        ),
    }


def build_terminal_bindings(
    out: Path,
    *,
    model: str | None,
    iterations: int | None,
    model_digest: str | None = None,
) -> dict[str, Any]:
    inputs = out / "inputs"
    verifier_sha = file_sha(INDEPENDENT_VERIFY) if INDEPENDENT_VERIFY.is_file() else None
    known = None
    try:
        known = load_known_reference()
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        known = {"error": str(exc)}
    digest = model_digest if model_digest is not None else probe_model_digest(model)
    return {
        "initial_program": {
            "path": "inputs/initial_program.py",
            "sha256": file_sha(inputs / "initial_program.py")
            if (inputs / "initial_program.py").is_file()
            else None,
        },
        "evaluator": {
            "path": "inputs/evaluator.py",
            "sha256": file_sha(inputs / "evaluator.py")
            if (inputs / "evaluator.py").is_file()
            else None,
        },
        "configuration": {
            "path": "inputs/config.yaml",
            "sha256": file_sha(inputs / "config.yaml")
            if (inputs / "config.yaml").is_file()
            else None,
        },
        "independent_verifier": {
            "path": "experiments/openevolve_sorting_network/independent_verify.py",
            "sha256": verifier_sha,
            "version": VERIFIER_VERSION,
        },
        "known_reference": {
            "reference_id": (known or {}).get("reference_id"),
            "comparators": (known or {}).get("comparators"),
            "source_sha256": (known or {}).get("source_sha256"),
            "construction": (known or {}).get("construction"),
            "evolutionary_discovery": False,
            "verification": (known or {}).get("verification"),
        },
        "effective_execution": {
            "iterations": iterations,
            "model": model,
            "model_digest": digest,
            "api_base": "http://127.0.0.1:11434/v1",
        },
        "runtime_provenance": provenance(ROOT),
        "model_provenance": {"name": model, "digest": digest},
    }


def build_seal_record(
    out: Path,
    *,
    run_id: str,
    benchmark: str,
    dispositions: dict,
    metrics: dict | None,
    best_source: str | None,
    post_run_review: dict | None,
    attempt_count: int,
    model: str | None,
    iterations: int | None,
    error: str | None,
    started_at: str | None,
    finished_at: str | None,
    model_digest: str | None = None,
) -> dict[str, Any]:
    inventory = collect_evidence_inventory(out)
    ledger = out / "evaluation_attempts.jsonl"
    best_info = None
    info_path = out / "best" / "best_program_info.json"
    if info_path.is_file():
        try:
            best_info = read_json(info_path)
        except (OSError, ValueError, TypeError):
            best_info = None
    checkpoint_files = [
        item["path"] for item in inventory if item["path"].startswith("checkpoints/")
    ]
    return {
        "run_id": run_id,
        "benchmark_id": benchmark,
        "model": model,
        "iterations": iterations,
        "execution_status": dispositions.get("execution_status"),
        "computational_correctness": dispositions.get("computational_correctness"),
        "evidence_completeness": dispositions.get("evidence_completeness"),
        "evidence_verification_status": dispositions.get("evidence_verification_status"),
        "scientific_acceptance": dispositions.get("scientific_acceptance"),
        "dispositions": dispositions,
        "metrics": metrics,
        "best_source": best_source,
        "best_source_sha256": sha(best_source) if best_source else None,
        "native_best_metadata": best_info,
        "checkpoint_artifacts": checkpoint_files,
        "checkpoint_artifact_count": len(checkpoint_files),
        "post_run_verification": post_run_review,
        "attempt_ledger_path": "evaluation_attempts.jsonl" if ledger.is_file() else None,
        "attempt_ledger_sha256": file_sha(ledger) if ledger.is_file() else None,
        "attempt_count": attempt_count,
        "bindings": build_terminal_bindings(
            out, model=model, iterations=iterations, model_digest=model_digest
        ),
        "evidence_inventory": inventory,
        "error": error,
        "started_at": started_at,
        "finished_at": finished_at,
    }


def seal_experiment_record(out: Path, record: dict) -> dict:
    """Publish an immutable terminal sealed record. Never overwrites."""
    sealed_root = out / "sealed"
    identity = out.name
    payload = {
        "evidence_schema": EVIDENCE_SCHEMA,
        "experiment_id": identity,
        "kind": "native_openevolve_discovery_record",
        "provenance": provenance(ROOT),
        **record,
    }
    return atomic_record(sealed_root, identity, payload, replace=False)


def store_assessment(out: Path, assessment: dict) -> dict:
    """Store a subsequent assessment without touching the terminal seal."""
    root = out / "sealed" / "assessments"
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    identity = "assess-" + stamp
    payload = {
        "evidence_schema": EVIDENCE_SCHEMA,
        "assessment_id": identity,
        "parent_run_id": out.name,
        "kind": "native_openevolve_assessment",
        "provenance": provenance(ROOT),
        **assessment,
    }
    return atomic_record(root, identity, payload, replace=False)


def load_sealed_record(out: Path) -> dict | None:
    sealed_root = out / "sealed"
    try:
        return read_record(sealed_root, out.name, "experiment_id")
    except ArtifactError:
        return None


def reload_sealed_evidence(out: Path) -> dict[str, Any]:
    """Load terminal seal and verify its inventory after process restart."""
    sealed_path = out / "sealed" / (out.name + ".json")
    result: dict[str, Any] = {
        "seal_present": sealed_path.is_file(),
        "seal_valid": False,
        "sealed_record": None,
        "inventory_verification": None,
        "seal_identity": None,
        "errors": [],
    }
    if not sealed_path.is_file():
        result["errors"].append("terminal seal missing")
        result["inventory_verification"] = verify_evidence_inventory(out, None)
        return result
    try:
        sealed = read_record(out / "sealed", out.name, "experiment_id")
    except ArtifactError as exc:
        result["errors"].append("seal_invalid:" + str(exc))
        result["inventory_verification"] = verify_evidence_inventory(out, None)
        return result
    result["sealed_record"] = sealed
    result["seal_valid"] = True
    result["seal_identity"] = sealed.get("content_sha256") if sealed else None
    inventory = (sealed or {}).get("evidence_inventory")
    verification = verify_evidence_inventory(out, inventory)
    result["inventory_verification"] = verification
    if not verification.get("ok"):
        result["errors"].append("inventory_" + verification.get("status", "failed"))
    return result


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
                conflicts.add(best_id)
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
    seed_source = None
    if isinstance(baseline, dict):
        seed_source = baseline.get("source")

    reload = reload_sealed_evidence(out)
    sealed = reload.get("sealed_record")
    inventory_verification = reload.get("inventory_verification")
    seal_valid = bool(reload.get("seal_valid")) and not reload.get("errors")
    if inventory_verification and not inventory_verification.get("ok"):
        seal_valid = False
        for kind in ("missing", "modified"):
            for path in inventory_verification.get(kind) or []:
                warnings.append("Evidence inventory " + kind + ": " + path)
        for note in inventory_verification.get("inconsistent") or []:
            warnings.append("Evidence inventory inconsistent: " + note)
    for err in reload.get("errors") or []:
        warnings.append("Seal reload: " + err)

    known_reference = None
    try:
        known_reference = load_known_reference()
    except (OSError, ValueError, TypeError, RuntimeError) as exc:
        warnings.append("Known reference unavailable: " + str(exc))

    disposition_kwargs = dict(
        benchmark=benchmark,
        execution_status=status,
        best_source=best_source,
        recorded_metrics=metrics_only(best_metrics),
        evaluator_review=None,
        attempt_count=len(attempts),
        seed_source=seed_source,
        attempt_ledger_present=ledger.is_file(),
        evaluator_matches_manifest=pinned,
        candidate_identity_conflict=bool(conflicts),
        seal_valid=seal_valid if sealed is not None or reload.get("seal_present") else False,
        inventory_ok=(inventory_verification or {}).get("ok") if sealed is not None else False,
    )
    dispositions = assess_dispositions(**disposition_kwargs)
    if best_candidate_id:
        for rec in candidates.values():
            if rec.get("candidate_id") == best_candidate_id:
                validation = (rec.get("inspection") or {}).get("validation")
                if isinstance(validation, dict):
                    disposition_kwargs["evaluator_review"] = validation
                    disposition_kwargs["recorded_metrics"] = metrics_only(
                        rec.get("metrics") or best_metrics
                    )
                    dispositions = assess_dispositions(**disposition_kwargs)
                break

    return {
        "benchmark_id": benchmark,
        "manifest": manifest,
        "evaluator_matches_manifest": pinned,
        "candidates": list(candidates.values()),
        "attempts": attempts,
        "best_candidate_id": best_candidate_id,
        "warnings": warnings,
        "baseline": baseline,
        "attempt_ledger_present": ledger.is_file(),
        "lineage_coverage": "native checkpoint records only; missing parents are not inferred",
        "validation_available": pinned and status == "complete",
        "dispositions": dispositions,
        "sealed_record": sealed,
        "seal_identity": reload.get("seal_identity"),
        "evidence_inventory_verification": inventory_verification,
        "known_reference": {
            "reference_id": (known_reference or {}).get("reference_id"),
            "comparators": (known_reference or {}).get("comparators"),
            "construction": (known_reference or {}).get("construction"),
            "evolutionary_discovery": False,
            "verification": (known_reference or {}).get("verification"),
            "source_sha256": (known_reference or {}).get("source_sha256"),
        }
        if known_reference
        else None,
    }
