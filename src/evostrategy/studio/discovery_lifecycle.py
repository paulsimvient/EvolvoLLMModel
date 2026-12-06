"""Shared discovery execution lifecycle for OpenEvolve and independent sampling.

One authoritative launch coordinator, job table and terminal publication path.
Adapters supply engine-specific workers only.
"""
from __future__ import annotations

import re
import shutil
import tempfile
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from evostrategy.studio import discovery_evidence as evidence
from evostrategy.studio.discovery_contracts import (
    BENCHMARK_COMPOSITION,
    BENCHMARK_COMPRESSION,
    BENCHMARK_SCALAR,
    BENCHMARK_SORTING,
    CONDITION_EVOLUTIONARY,
    CONDITION_LLM_SAMPLE,
    PREFIX_COMP_LLM,
    PREFIX_COMP_OE,
    PREFIX_CX_LLM,
    PREFIX_CX_OE,
    PREFIX_SCALAR_OE,
    PREFIX_SORT_LLM,
    PREFIX_SORT_OE,
    condition_for_run_id,
    experiment_for_benchmark,
)
from evostrategy.studio.paths import ROOT

ARTIFACT_ROOT = ROOT / "artifacts" / "studio"
SORT_BENCH = ROOT / "experiments" / "openevolve_sorting_network"
SCALAR_BENCH = ROOT / "experiments" / "openevolve_scalar_representation"
COMP_BENCH = ROOT / "experiments" / "openevolve_lossless_compression"
CX_BENCH = ROOT / "experiments" / "openevolve_computational_composition"
DEFAULT_MODEL = "qwen2.5-coder:7b"

_RUN_PATTERNS = {
    PREFIX_SORT_OE: re.compile(r"^sort-oe-[A-Za-z0-9_-]+$"),
    PREFIX_SORT_LLM: re.compile(r"^sort-llm-[A-Za-z0-9_-]+$"),
    PREFIX_SCALAR_OE: re.compile(r"^scalar-oe-[A-Za-z0-9_-]+$"),
    PREFIX_COMP_OE: re.compile(r"^comp-oe-[A-Za-z0-9_-]+$"),
    PREFIX_COMP_LLM: re.compile(r"^comp-llm-[A-Za-z0-9_-]+$"),
    PREFIX_CX_OE: re.compile(r"^cx-oe-[A-Za-z0-9_-]+$"),
    PREFIX_CX_LLM: re.compile(r"^cx-llm-[A-Za-z0-9_-]+$"),
}

_COMPANION_FILES = {
    BENCHMARK_COMPRESSION: (
        "fixtures.py",
        "codec_runtime.py",
        "independent_verify.py",
        "reference_codec.py",
    ),
    BENCHMARK_COMPOSITION: (
        "datasets.py",
        "transform_runtime.py",
        "independent_verify.py",
        "composition_analysis.py",
        "reference_transforms.py",
    ),
}


def bench_dir(benchmark: str) -> Path:
    if benchmark == BENCHMARK_SORTING:
        return SORT_BENCH
    if benchmark == BENCHMARK_SCALAR:
        return SCALAR_BENCH
    if benchmark == BENCHMARK_COMPRESSION:
        return COMP_BENCH
    if benchmark == BENCHMARK_COMPOSITION:
        return CX_BENCH
    raise ValueError("unknown benchmark")

_jobs: dict[str, "DiscoveryJob"] = {}
_lock = threading.Lock()
_launch_lock = threading.Lock()


@dataclass
class DiscoveryJob:
    run_id: str
    condition: str
    benchmark: str
    experiment_id: str
    status: str = "queued"
    started_at: str | None = None
    finished_at: str | None = None
    output_dir: str | None = None
    model: str = DEFAULT_MODEL
    budget: int = 1
    error: str | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    best_source: str | None = None
    independent_review: dict[str, Any] | None = None
    log_tail: str = ""
    kind: str = "discovery_job"
    extras: dict[str, Any] = field(default_factory=dict)


def jobs_lock() -> threading.Lock:
    return _lock


def active_job_locked() -> DiscoveryJob | None:
    for job in _jobs.values():
        if job.status in ("queued", "running"):
            return job
    return None


def get_live_job(run_id: str) -> DiscoveryJob | None:
    with _lock:
        return _jobs.get(run_id)


def cli_available() -> bool:
    import importlib.util

    return (ROOT / ".venv" / "bin" / "openevolve-run").is_file() or importlib.util.find_spec(
        "openevolve"
    ) is not None


def prepare_run_directory(
    *,
    prefix: str,
    benchmark: str,
    condition: str,
    model: str,
    budget: int,
    budget_key: str,
    extra_manifest: dict[str, Any] | None = None,
) -> tuple[Path, DiscoveryJob]:
    """Create a run directory under exclusive launch coordination."""
    if prefix not in _RUN_PATTERNS:
        raise ValueError("unknown run prefix")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9._:/-]{1,128}", model):
        raise ValueError("invalid model name")
    bench = bench_dir(benchmark)
    if not all((bench / name).is_file() for name in ("initial_program.py", "evaluator.py", "config.yaml")):
        raise FileNotFoundError("OpenEvolve benchmark files missing")
    experiment_id = experiment_for_benchmark(benchmark)
    if experiment_id is None:
        raise ValueError("unknown benchmark")

    with _launch_lock:
        with _lock:
            if active_job_locked() is not None:
                raise ValueError("another discovery job is active")
        ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
        out = Path(tempfile.mkdtemp(prefix=prefix, dir=str(ARTIFACT_ROOT)))
        run_id = out.name
        inputs = out / "inputs"
        inputs.mkdir()
        for name in ("initial_program.py", "evaluator.py", "config.yaml"):
            shutil.copyfile(bench / name, inputs / name)
        for name in _COMPANION_FILES.get(benchmark, ()):
            if (bench / name).is_file():
                shutil.copyfile(bench / name, inputs / name)
        started = datetime.now(timezone.utc).isoformat()
        if condition == CONDITION_LLM_SAMPLE and benchmark == BENCHMARK_SORTING:
            kind = "sorting_network_llm_sample"
        elif condition == CONDITION_LLM_SAMPLE and benchmark == BENCHMARK_COMPRESSION:
            kind = "lossless_compression_llm_sample"
        elif condition == CONDITION_LLM_SAMPLE and benchmark == BENCHMARK_COMPOSITION:
            kind = "computational_composition_llm_sample"
        elif condition == CONDITION_EVOLUTIONARY and benchmark == BENCHMARK_SORTING:
            kind = "sorting_network_openevolve"
        elif condition == CONDITION_EVOLUTIONARY and benchmark == BENCHMARK_COMPRESSION:
            kind = "lossless_compression_openevolve"
        elif condition == CONDITION_EVOLUTIONARY and benchmark == BENCHMARK_COMPOSITION:
            kind = "computational_composition_openevolve"
        else:
            kind = "scalar_expression_openevolve"
        job = DiscoveryJob(
            run_id=run_id,
            condition=condition,
            benchmark=benchmark,
            experiment_id=experiment_id,
            status="running",
            started_at=started,
            output_dir=str(out),
            model=model,
            budget=budget,
            kind=kind,
        )
        manifest = {
            "schema": 1,
            "run_id": run_id,
            "experiment_id": experiment_id,
            "benchmark_id": benchmark,
            "condition": condition,
            "model": model,
            budget_key: budget,
            "status": "running",
            "started_at": started,
            "initial_sha256": evidence.file_sha(inputs / "initial_program.py"),
            "evaluator_sha256": evidence.file_sha(inputs / "evaluator.py"),
            "config_sha256": evidence.file_sha(inputs / "config.yaml"),
            "evolutionary_search": condition == CONDITION_EVOLUTIONARY,
        }
        if extra_manifest:
            manifest.update(extra_manifest)
        evidence.atomic_json(out / "studio_manifest.json", manifest)
        with _lock:
            _jobs[run_id] = job
        return out, job


def start_worker(job: DiscoveryJob, out: Path, worker: Callable[[DiscoveryJob, Path], None]) -> None:
    thread = threading.Thread(
        target=_guarded_worker,
        args=(job, out, worker),
        daemon=True,
        name=f"discovery-{job.condition}-{job.run_id}",
    )
    try:
        thread.start()
    except RuntimeError as exc:
        job.error = str(exc)
        job.status = "failed"
        try:
            evidence.finalize_terminal_manifest(
                out,
                terminal="failed",
                finished_at=datetime.now(timezone.utc).isoformat(),
                error=job.error,
                returncode=None,
                post_run_review=None,
                best_source_sha256=None,
                dispositions=evidence.assess_dispositions(
                    benchmark=job.benchmark,
                    execution_status="failed",
                    best_source=None,
                    recorded_metrics={},
                    evaluator_review=None,
                    attempt_count=0,
                    seed_source=None,
                    seal_valid=False,
                    inventory_ok=False,
                ),
            )
        except (OSError, ValueError, TypeError):
            pass
        raise


def _guarded_worker(job: DiscoveryJob, out: Path, worker: Callable[[DiscoveryJob, Path], None]) -> None:
    try:
        worker(job, out)
    finally:
        with _lock:
            # Keep terminal job visible for summarize; do not delete.
            pass


def publish_terminal(
    job: DiscoveryJob,
    out: Path,
    *,
    terminal: str,
    returncode: int | None,
    budget_as_iterations: bool = True,
) -> dict[str, Any] | None:
    """Shared terminal publication; never rewrites inventored manifest after seal."""
    job.finished_at = datetime.now(timezone.utc).isoformat()
    try:
        sealed = evidence.publish_terminal_evidence(
            out,
            benchmark=job.benchmark,
            terminal=terminal,
            finished_at=job.finished_at,
            error=job.error,
            returncode=returncode,
            post_run_review=job.independent_review,
            best_source=job.best_source,
            metrics=job.metrics,
            model=job.model,
            iterations=job.budget if budget_as_iterations else job.budget,
            started_at=job.started_at,
            model_digest=evidence.probe_model_digest(job.model),
            evaluator_path=bench_dir(job.benchmark) / "evaluator.py",
        )
        return sealed
    except FileExistsError:
        return evidence.load_sealed_record(out)
    except Exception as exc:  # noqa: BLE001
        job.error = (job.error or "") + f"; seal_failed:{exc}"
        return None


def read_best(out: Path, *, strict: bool = False) -> tuple[dict[str, Any], str | None]:
    try:
        info_path = out / "best" / "best_program_info.json"
        src_path = out / "best" / "best_program.py"
        if not info_path.is_file() or not src_path.is_file():
            return {}, None
        raw = evidence.read_json(info_path)
        if not isinstance(raw, dict):
            raise ValueError("invalid best program metadata")
        metrics = evidence.metrics_only(raw.get("metrics") or raw)
        metrics.update(
            program_id=raw.get("id") if isinstance(raw.get("id"), str) else None,
            iteration=raw.get("iteration") if type(raw.get("iteration")) is int else None,
        )
        with src_path.open("rb") as handle:
            payload = handle.read(8193)
        if len(payload) > 8192:
            raise ValueError("best source exceeds byte limit")
        return metrics, payload.decode("utf-8")
    except (OSError, ValueError, TypeError):
        if strict:
            raise
        return {}, None


def match_run(run_id: str) -> tuple[str, str] | None:
    """Return (benchmark, condition) for a run identity."""
    from evostrategy.studio.discovery_contracts import benchmark_for_run_id

    for _prefix, pattern in _RUN_PATTERNS.items():
        if pattern.fullmatch(run_id):
            cond = condition_for_run_id(run_id)
            bench = benchmark_for_run_id(run_id)
            if cond and bench:
                return bench, cond
    return None


def summarize_path(path: Path) -> dict[str, Any]:
    matched = match_run(path.name)
    if matched is None:
        raise ValueError("unknown run identity")
    benchmark, condition = matched
    manifest = None
    try:
        if (path / "studio_manifest.json").is_file():
            manifest = evidence.read_json(path / "studio_manifest.json")
    except (OSError, ValueError, TypeError):
        manifest = None
    metrics, source = read_best(path)
    with _lock:
        live = _jobs.get(path.name)
    if live is not None:
        status = live.status
        metrics = live.metrics or metrics
        source = live.best_source or source
        error = live.error
        independent = live.independent_review
        log_tail = live.log_tail
        budget = live.budget
        model = live.model
        experiment_id = live.experiment_id
    else:
        if isinstance(manifest, dict) and "status" in manifest:
            status = manifest.get("status") or "incomplete"
            if status in ("running", "queued"):
                status = "interrupted"
        else:
            # Legacy layouts without a terminal manifest: presence of best evidence is complete.
            status = "complete" if source and metrics else "incomplete"
        error = (manifest or {}).get("error") if isinstance(manifest, dict) else None
        independent = (manifest or {}).get("post_run_review") if isinstance(manifest, dict) else None
        log_tail = ""
        log = path / "studio_run.log"
        if log.is_file():
            try:
                log_tail = log.read_text(encoding="utf-8")[-4000:]
            except OSError:
                log_tail = ""
        budget = None
        model = None
        experiment_id = experiment_for_benchmark(benchmark)
        if isinstance(manifest, dict):
            budget = manifest.get("iterations") or manifest.get("samples")
            model = manifest.get("model")
            experiment_id = manifest.get("experiment_id") or experiment_id
    return {
        "run_id": path.name,
        "experiment_id": experiment_id,
        "benchmark_id": benchmark,
        "condition": condition,
        "evolutionary_search": condition == CONDITION_EVOLUTIONARY,
        "status": status,
        "completion_basis": "terminal_manifest_or_live_job" if isinstance(manifest, dict) or live else "legacy_best_pointer_unverified",
        "output_dir": str(path),
        "metrics": metrics,
        "best_source": source,
        "independent_review": independent,
        "error": error,
        "log_tail": log_tail[-4000:] if log_tail else "",
        "iterations": budget if condition == CONDITION_EVOLUTIONARY else None,
        "samples": budget if condition == CONDITION_LLM_SAMPLE else None,
        "model": model,
        "kind": (
            "sorting_network_llm_sample"
            if condition == CONDITION_LLM_SAMPLE and benchmark == BENCHMARK_SORTING
            else "lossless_compression_llm_sample"
            if condition == CONDITION_LLM_SAMPLE and benchmark == BENCHMARK_COMPRESSION
            else "computational_composition_llm_sample"
            if condition == CONDITION_LLM_SAMPLE and benchmark == BENCHMARK_COMPOSITION
            else "sorting_network_openevolve"
            if condition == CONDITION_EVOLUTIONARY and benchmark == BENCHMARK_SORTING
            else "lossless_compression_openevolve"
            if condition == CONDITION_EVOLUTIONARY and benchmark == BENCHMARK_COMPRESSION
            else "computational_composition_openevolve"
            if condition == CONDITION_EVOLUTIONARY and benchmark == BENCHMARK_COMPOSITION
            else "scalar_expression_openevolve"
        ),
        "arbitrary_python_execution": False,
        "general_math_discover_hold": True,
    }


def list_runs(*, benchmark: str | None = None, condition: str | None = None) -> list[Path]:
    if not ARTIFACT_ROOT.is_dir():
        return []
    paths = []
    for path in ARTIFACT_ROOT.iterdir():
        if not path.is_dir() or path.is_symlink():
            continue
        matched = match_run(path.name)
        if matched is None:
            continue
        bench, cond = matched
        if benchmark and bench != benchmark:
            continue
        if condition and cond != condition:
            continue
        paths.append(path)
    return sorted(paths, key=lambda p: p.stat().st_mtime, reverse=True)


def inventory(*, benchmark: str, condition: str) -> dict[str, Any]:
    items = [summarize_path(p) for p in list_runs(benchmark=benchmark, condition=condition)]
    with _lock:
        active = active_job_locked() is not None
    if benchmark == BENCHMARK_SCALAR and condition == CONDITION_EVOLUTIONARY:
        kind = "scalar_expression_openevolve_inventory"
        authority = "allowed_bounded_scalar_expression"
    elif condition == CONDITION_LLM_SAMPLE and benchmark == BENCHMARK_SORTING:
        kind = "sorting_network_llm_sample_inventory"
        authority = "allowed_bounded_discovery"
    elif condition == CONDITION_LLM_SAMPLE and benchmark == BENCHMARK_COMPRESSION:
        kind = "lossless_compression_llm_sample_inventory"
        authority = "allowed_bounded_discovery"
    elif condition == CONDITION_LLM_SAMPLE and benchmark == BENCHMARK_COMPOSITION:
        kind = "computational_composition_llm_sample_inventory"
        authority = "allowed_bounded_discovery"
    elif benchmark == BENCHMARK_COMPRESSION:
        kind = "lossless_compression_openevolve_inventory"
        authority = "allowed_bounded_discovery"
    elif benchmark == BENCHMARK_COMPOSITION:
        kind = "computational_composition_openevolve_inventory"
        authority = "allowed_bounded_discovery"
    else:
        kind = "discovery_inventory"
        authority = "allowed_bounded_discovery"
    return {
        "kind": kind,
        "experiment_id": experiment_for_benchmark(benchmark),
        "benchmark": str(bench_dir(benchmark).relative_to(ROOT)),
        "condition": condition,
        "items": items,
        "active_job": active,
        "cli_available": cli_available() if condition == CONDITION_EVOLUTIONARY else True,
        "general_math_discover": "HOLD",
        "authority": authority,
    }


def attach_discovery(summary: dict[str, Any], path: Path) -> dict[str, Any]:
    bench = summary["benchmark_id"]
    evaluator = bench_dir(bench) / "evaluator.py"
    try:
        summary["discovery"] = evidence.detail(
            path,
            bench,
            evaluator,
            summary["status"],
            summary["metrics"],
            summary["best_source"],
        )
        if isinstance(summary["discovery"], dict):
            summary["discovery"]["condition"] = summary.get("condition")
            summary["discovery"]["experiment_id"] = summary.get("experiment_id")
            summary["discovery"]["evolutionary_search"] = summary.get("evolutionary_search")
            summary["discovery"]["lineage_kind"] = (
                "evolutionary_ancestry"
                if summary.get("evolutionary_search")
                else "independent_proposal"
            )
            # Persist computational knowledge independently of the run directory.
            source = summary.get("best_source")
            if isinstance(source, str) and source and summary.get("status") == "complete":
                try:
                    from evostrategy.studio import computational_knowledge as knowledge

                    ingested = knowledge.ingest_from_run(
                        source=source,
                        benchmark_id=bench,
                        experiment_id=summary.get("experiment_id") or "",
                        run_id=summary.get("run_id"),
                        evolutionary_search=bool(summary.get("evolutionary_search")),
                        evaluation_ref=(summary["discovery"].get("best_candidate_id")),
                        metrics=summary.get("metrics") if isinstance(summary.get("metrics"), dict) else None,
                        independent_review=summary.get("independent_review")
                        if isinstance(summary.get("independent_review"), dict)
                        else None,
                        dispositions=summary["discovery"].get("dispositions")
                        if isinstance(summary["discovery"].get("dispositions"), dict)
                        else None,
                    )
                    summary["discovery"]["knowledge_artifact_id"] = ingested.get("knowledge_artifact_id")
                    summary["discovery"]["knowledge_status"] = ingested.get("scientific_status")
                except (OSError, ValueError, TypeError):
                    pass
    except (OSError, ValueError, TypeError) as exc:
        summary["discovery_error"] = str(exc)
    return summary


def get_run(run_id: str) -> dict[str, Any] | None:
    matched = match_run(run_id)
    if matched is None:
        return None
    path = ARTIFACT_ROOT / run_id
    if not path.is_dir() or path.is_symlink():
        return None
    return attach_discovery(summarize_path(path), path)
