"""Native OpenEvolve adapter for allowlisted, standalone data transformations.
General discovery and untrusted policy execution remain HOLD.
"""
from __future__ import annotations

import json
import re
import shutil
import tempfile
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evostrategy.studio.paths import ROOT
from evostrategy.studio import discovery_evidence as evidence

BENCH = ROOT / "experiments" / "openevolve_scalar_representation"
INITIAL = BENCH / "initial_program.py"
EVALUATOR = BENCH / "evaluator.py"
CONFIG = BENCH / "config.yaml"
ARTIFACT_ROOT = ROOT / "artifacts" / "studio"
RUN_NAME = re.compile(r"^scalar-oe-[A-Za-z0-9_-]+$")
DEFAULT_MODEL = "qwen2.5-coder:7b"
MAX_ITERATIONS = 10
SORT_BENCH = ROOT / "experiments" / "openevolve_sorting_network"
SORT_RUN_NAME = re.compile(r"^sort-oe-[A-Za-z0-9_-]+$")
BENCHMARKS = {"scalar": (BENCH, "scalar-oe-", MAX_ITERATIONS),
              "sorting": (SORT_BENCH, "sort-oe-", 40)}


def _benchmark_for(name: str) -> str | None:
    if RUN_NAME.fullmatch(name):
        return "scalar"
    if SORT_RUN_NAME.fullmatch(name):
        return "sorting"
    return None


@dataclass
class ScalarOeJob:
    run_id: str
    status: str = "queued"
    started_at: str | None = None
    finished_at: str | None = None
    output_dir: str | None = None
    iterations: int = 5
    model: str = DEFAULT_MODEL
    error: str | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    best_source: str | None = None
    independent_review: dict[str, Any] | None = None
    log_tail: str = ""
    kind: str = "scalar_expression_openevolve"
    benchmark: str = "scalar"


_jobs: dict[str, ScalarOeJob] = {}
_lock = threading.Lock()
_launch_lock = threading.Lock()


def _sys_executable() -> str:
    return sys.executable


def _openevolve_cmd() -> list[str]:
    venv_bin = ROOT / ".venv" / "bin" / "openevolve-run"
    if venv_bin.is_file():
        return [str(venv_bin)]
    return [_sys_executable(), "-m", "openevolve.cli"]


def _oe_env() -> dict[str, str]:
    import os

    env = dict(os.environ)
    env.setdefault("OPENAI_API_KEY", "ollama")
    return env


def _run_dirs(benchmark: str = "scalar") -> list[Path]:
    if not ARTIFACT_ROOT.is_dir():
        return []
    return sorted(
        (p for p in ARTIFACT_ROOT.iterdir() if p.is_dir() and _benchmark_for(p.name) == benchmark),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


def _read_best(out: Path, *, strict: bool = False) -> tuple[dict[str, Any], str | None]:
    """A live native checkpoint may be temporarily incomplete while being written."""
    try:
        info_path = out / "best" / "best_program_info.json"
        src_path = out / "best" / "best_program.py"
        if not info_path.is_file() or not src_path.is_file():
            return {}, None
        raw = evidence.read_json(info_path)
        if not isinstance(raw, dict):
            raise ValueError("invalid best program metadata")
        metrics = evidence.metrics_only(raw.get("metrics") or raw)
        metrics.update(program_id=raw.get("id") if isinstance(raw.get("id"), str) else None,
                       iteration=raw.get("iteration") if type(raw.get("iteration")) is int else None)
        with src_path.open("rb") as f:
            payload = f.read(8193)
        if len(payload) > 8192:
            raise ValueError("best source exceeds byte limit")
        return metrics, payload.decode("utf-8")
    except (OSError, ValueError, TypeError):
        if strict:
            raise
        return {}, None


def _independent_review(out: Path, evaluator: Path = EVALUATOR) -> dict[str, Any] | None:
    src = out / "best" / "best_program.py"
    if not src.is_file():
        return None
    # Import evaluator as data path — same module Studio tests use.
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "studio_scalar_oe_evaluator", evaluator
    )
    if spec is None or spec.loader is None:
        return {"status": "evaluator_unavailable"}
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    review = mod.review(str(src))
    result: dict[str, Any] = {"status": "reviewed", **review}
    # Sorting: add independently implemented verification (separate code path).
    if out.name.startswith("sort-oe-"):
        try:
            indep = evidence.load_independent_sorting_verify().verify_file(src)
            result["independent_implementation"] = indep
            if indep.get("exhaustive_binary_passed") != review.get("exhaustive_binary_passed"):
                result["independent_agreement"] = "mismatch"
            else:
                result["independent_agreement"] = "matched"
        except (OSError, ValueError, TypeError) as exc:
            result["independent_implementation"] = {
                "status": "failed",
                "error": str(exc),
            }
            result["independent_agreement"] = "unavailable"
    return result


def _seal_completed_run(job: ScalarOeJob, out: Path, terminal: str) -> dict[str, Any] | None:
    """Seal dispositions + retained attempt evidence after terminal execution."""
    attempt_count = 0
    ledger = out / "evaluation_attempts.jsonl"
    if ledger.is_file():
        attempt_count = sum(1 for _ in ledger.open(encoding="utf-8") if _.strip())
    seed_path = out / "inputs" / "initial_program.py"
    seed_source = seed_path.read_text(encoding="utf-8") if seed_path.is_file() else None
    review = job.independent_review if isinstance(job.independent_review, dict) else None
    manifest = None
    manifest_path = out / "studio_manifest.json"
    try:
        if manifest_path.is_file():
            manifest = evidence.read_json(manifest_path)
    except (OSError, ValueError, TypeError):
        manifest = None
    trusted = BENCHMARKS[job.benchmark][0] / "evaluator.py"
    evaluator_matched = bool(
        isinstance(manifest, dict)
        and manifest.get("run_id") == out.name
        and manifest.get("benchmark_id") == job.benchmark
        and manifest.get("evaluator_sha256") == evidence.file_sha(trusted)
    )
    model_digest = evidence.probe_model_digest(job.model)
    # Seal is published atomically with this record; inventory is embedded now.
    dispositions = evidence.assess_dispositions(
        benchmark=job.benchmark,
        execution_status=terminal,
        best_source=job.best_source,
        recorded_metrics=job.metrics or {},
        evaluator_review=review,
        attempt_count=attempt_count,
        seed_source=seed_source,
        attempt_ledger_present=ledger.is_file(),
        evaluator_matches_manifest=evaluator_matched,
        candidate_identity_conflict=False,
        seal_valid=True,
        inventory_ok=True,
    )
    record = evidence.build_seal_record(
        out,
        run_id=job.run_id,
        benchmark=job.benchmark,
        dispositions=dispositions,
        metrics=job.metrics,
        best_source=job.best_source,
        post_run_review=job.independent_review,
        attempt_count=attempt_count,
        model=job.model,
        iterations=job.iterations,
        error=job.error,
        started_at=job.started_at,
        finished_at=job.finished_at,
        model_digest=model_digest,
    )
    try:
        sealed = evidence.seal_experiment_record(out, record)
        return sealed
    except FileExistsError:
        # Terminal seal is immutable; retain a separate assessment instead.
        try:
            evidence.store_assessment(
                out,
                {
                    "dispositions": dispositions,
                    "metrics": job.metrics,
                    "post_run_verification": job.independent_review,
                    "attempt_count": attempt_count,
                    "note": "terminal_seal_already_present",
                },
            )
        except Exception as assess_exc:  # noqa: BLE001
            job.error = (job.error or "") + f"; assessment_failed:{assess_exc}"
        return evidence.load_sealed_record(out)
    except Exception as exc:  # noqa: BLE001
        job.error = (job.error or "") + f"; seal_failed:{exc}"
        return None


def summarize_run(path: Path) -> dict[str, Any]:
    benchmark = _benchmark_for(path.name) or "scalar"
    bench = BENCHMARKS[benchmark][0]
    evaluator = bench / "evaluator.py"
    manifest_path = path / "studio_manifest.json"
    manifest = None
    if manifest_path.is_file():
        try:
            manifest = evidence.read_json(manifest_path)
        except (OSError, ValueError):
            manifest = None
    metrics, source = _read_best(path)
    on_disk_complete = (path / "best" / "best_program.py").is_file()
    status = ("complete" if on_disk_complete else "incomplete") if benchmark == "scalar" else "incomplete"
    if isinstance(manifest, dict):
        status = manifest.get("status", "incomplete")
        if status in ("running", "queued"):
            status = "interrupted"
    with _lock:
        live = _jobs.get(path.name)
    if live is not None:
        status = live.status
        metrics = live.metrics or metrics
        source = live.best_source or source
        error = live.error
        independent = live.independent_review
        log_tail = live.log_tail
        iterations = live.iterations
        model = live.model
    else:
        error = manifest.get("error") if isinstance(manifest, dict) else None
        independent = manifest.get("post_run_review") if isinstance(manifest, dict) else None
        log_tail = ""
        log = path / "studio_run.log"
        if log.is_file():
            log_tail = log.read_text(encoding="utf-8")[-4000:]
        iterations = manifest.get("iterations") if isinstance(manifest, dict) else None
        model = manifest.get("model") if isinstance(manifest, dict) else None
        if independent is None and status == "complete" and not manifest:
            try:
                independent = _independent_review(path, evaluator)
            except Exception as exc:  # noqa: BLE001
                independent = {"status": "review_failed", "error": str(exc)}
    return {
        "run_id": path.name,
        "kind": "scalar_expression_openevolve" if benchmark == "scalar" else "sorting_network_openevolve",
        "benchmark_id": benchmark,
        "status": status,
        "completion_basis": "terminal_manifest_or_live_job" if isinstance(manifest, dict) or live else "legacy_best_pointer_unverified",
        "output_dir": str(path),
        "metrics": metrics,
        "best_source": source,
        "independent_review": independent,
        "error": error,
        "log_tail": log_tail[-4000:] if log_tail else "",
        "iterations": iterations,
        "model": model,
        "benchmark": str(bench.relative_to(ROOT)),
        "arbitrary_python_execution": False,
        "general_math_discover_hold": True,
        "note": (
            "Standalone bounded computational discovery. Candidate source is interpreted as data."
        ),
    }


def inventory(benchmark: str = "scalar") -> dict[str, Any]:
    if benchmark not in BENCHMARKS:
        raise ValueError("unsupported benchmark")
    items = [summarize_run(p) for p in _run_dirs(benchmark)]
    with _lock:
        active = any(job.status in ("queued", "running") for job in _jobs.values())
    bench = BENCHMARKS[benchmark][0]
    import importlib.util
    return {
        "kind": "scalar_expression_openevolve_inventory" if benchmark == "scalar" else "sorting_network_openevolve_inventory",
        "items": items,
        "active_job": active,
        "benchmark": str(bench.relative_to(ROOT)),
        "cli_available": (ROOT / ".venv" / "bin" / "openevolve-run").is_file()
        or importlib.util.find_spec("openevolve") is not None,
        "general_math_discover": "HOLD",
        "authority": "allowed_bounded_scalar_expression" if benchmark == "scalar" else "allowed_bounded_sorting_network",
    }


def get_run(run_id: str) -> dict[str, Any] | None:
    benchmark = _benchmark_for(run_id)
    if benchmark is None:
        return None
    path = ARTIFACT_ROOT / run_id
    if not path.is_dir() or path.is_symlink():
        return None
    summary = summarize_run(path)
    try:
        summary["discovery"] = evidence.detail(path, benchmark, BENCHMARKS[benchmark][0] / "evaluator.py",
                                                summary["status"], summary["metrics"], summary["best_source"])
    except (OSError, ValueError, TypeError) as exc:
        summary["discovery_error"] = str(exc)
    return summary

def start_run(*, iterations: int = 5, model: str = DEFAULT_MODEL, benchmark: str = "scalar") -> dict[str, Any]:
    if benchmark not in BENCHMARKS:
        raise ValueError("unsupported benchmark")
    bench, prefix, limit = BENCHMARKS[benchmark]
    if type(iterations) is not int or not 1 <= iterations <= limit:
        raise ValueError(f"iterations must be 1..{limit}")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9._:/-]{1,128}", model):
        raise ValueError("invalid model name")
    if not all((bench / name).is_file() for name in ("initial_program.py", "evaluator.py", "config.yaml")):
        raise FileNotFoundError("OpenEvolve benchmark files missing")

    with _launch_lock:
        with _lock:
            if any(job.status in ("queued", "running") for job in _jobs.values()):
                raise ValueError("another native discovery job is active")
        ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
        out = Path(tempfile.mkdtemp(prefix=prefix, dir=str(ARTIFACT_ROOT)))
        run_id = out.name
        inputs = out / "inputs"
        inputs.mkdir()
        for name in ("initial_program.py", "evaluator.py", "config.yaml"):
            shutil.copyfile(bench / name, inputs / name)
        job = ScalarOeJob(
            run_id=run_id, status="running",
            started_at=datetime.now(timezone.utc).isoformat(),
            output_dir=str(out), iterations=iterations, model=model,
            benchmark=benchmark,
            kind="scalar_expression_openevolve" if benchmark == "scalar" else "sorting_network_openevolve",
        )
        manifest = {"schema": 1, "run_id": run_id, "benchmark_id": benchmark,
                    "model": model, "iterations": iterations, "status": "running",
                    "started_at": job.started_at,
                    "initial_sha256": evidence.file_sha(inputs / "initial_program.py"),
                    "evaluator_sha256": evidence.file_sha(inputs / "evaluator.py"),
                    "config_sha256": evidence.file_sha(inputs / "config.yaml")}
        evidence.atomic_json(out / "studio_manifest.json", manifest)
        with _lock:
            _jobs[run_id] = job
        thread = threading.Thread(target=_run_job, args=(job, out, iterations, job.model),
                                  daemon=True, name=f"native-oe-{run_id}")
        try:
            thread.start()
        except RuntimeError as exc:
            job.error = str(exc)
            manifest.update(status="failed", error=job.error)
            evidence.atomic_json(out / "studio_manifest.json", manifest)
            job.status = "failed"
            raise
    return get_run(run_id) or summarize_run(out)


def _run_job(job: ScalarOeJob, out: Path, iterations: int, model: str) -> None:
    inputs = out / "inputs"
    trusted_evaluator = BENCHMARKS[job.benchmark][0] / "evaluator.py"
    cmd = _openevolve_cmd() + [
        str(inputs / "initial_program.py"),
        str(inputs / "evaluator.py"),
        "--config",
        str(inputs / "config.yaml"),
        "--output",
        str(out),
        "--iterations",
        str(iterations),
        "--primary-model",
        model,
        "--api-base",
        "http://127.0.0.1:11434/v1",
        "--log-level",
        "INFO",
    ]
    log_path = out / "studio_run.log"
    terminal = "failed"
    returncode = None
    manifest_path = out / "studio_manifest.json"
    try:
        manifest = evidence.read_json(manifest_path)
        for name, key in (("initial_program.py", "initial_sha256"), ("evaluator.py", "evaluator_sha256"), ("config.yaml", "config_sha256")):
            if evidence.file_sha(inputs / name) != manifest[key]:
                raise ValueError("launch input hash mismatch: " + name)
        env = _oe_env()
        if job.benchmark == "sorting":
            env["EVOSTRATEGY_EVAL_LEDGER"] = str(out / "evaluation_attempts.jsonl")
        else:
            env.pop("EVOSTRATEGY_EVAL_LEDGER", None)
        with log_path.open("w", encoding="utf-8") as logf:
            logf.write(" ".join(cmd) + "\n")
            logf.flush()
            proc = subprocess.run(
                cmd,
                cwd=str(ROOT),
                stdout=logf,
                stderr=subprocess.STDOUT,
                text=True,
                env=env,
                check=False,
                timeout=iterations * 180 + 180,
            )
        job.log_tail = log_path.read_text(encoding="utf-8")[-8000:]
        returncode = proc.returncode
        metrics, source = _read_best(out, strict=proc.returncode == 0)
        job.metrics = metrics
        job.best_source = source
        if proc.returncode != 0:
            job.error = f"openevolve-run exited {proc.returncode}"
        elif not source or not metrics.get("program_id"):
            job.error = "no identified native best program recorded"
        else:
            terminal = "complete"
            try:
                if evidence.file_sha(trusted_evaluator) != manifest["evaluator_sha256"]:
                    raise ValueError("current trusted evaluator differs from launch input")
                job.independent_review = _independent_review(out, trusted_evaluator)
            except Exception as exc:  # noqa: BLE001
                job.independent_review = {
                    "status": "review_failed",
                    "error": str(exc),
                }
    except Exception as exc:  # noqa: BLE001
        terminal = "failed"
        job.error = str(exc)
        try:
            job.log_tail = log_path.read_text(encoding="utf-8")[-8000:]
        except OSError:
            pass
    finally:
        job.finished_at = datetime.now(timezone.utc).isoformat()
        sealed = None
        try:
            sealed = _seal_completed_run(job, out, terminal)
            manifest = evidence.read_json(manifest_path)
            dispositions = (sealed or {}).get("dispositions") if sealed else None
            if dispositions is None:
                dispositions = evidence.assess_dispositions(
                    benchmark=job.benchmark,
                    execution_status=terminal,
                    best_source=job.best_source,
                    recorded_metrics=job.metrics or {},
                    evaluator_review=job.independent_review if isinstance(job.independent_review, dict) else None,
                    attempt_count=sum(1 for _ in (out / "evaluation_attempts.jsonl").open(encoding="utf-8") if _.strip())
                    if (out / "evaluation_attempts.jsonl").is_file() else 0,
                    seed_source=(out / "inputs" / "initial_program.py").read_text(encoding="utf-8")
                    if (out / "inputs" / "initial_program.py").is_file() else None,
                    attempt_ledger_present=(out / "evaluation_attempts.jsonl").is_file(),
                    evaluator_matches_manifest=True,
                    seal_valid=bool(sealed),
                    inventory_ok=bool(sealed and sealed.get("evidence_inventory")),
                )
            manifest.update(
                status=terminal,
                finished_at=job.finished_at,
                error=job.error,
                returncode=returncode,
                post_run_review=job.independent_review,
                best_source_sha256=evidence.sha(job.best_source) if job.best_source else None,
                execution_status=dispositions.get("execution_status"),
                computational_correctness=dispositions.get("computational_correctness"),
                evidence_completeness=dispositions.get("evidence_completeness"),
                evidence_verification_status=dispositions.get("evidence_verification_status"),
                scientific_acceptance=dispositions.get("scientific_acceptance"),
                sealed_content_sha256=(sealed or {}).get("content_sha256"),
            )
            evidence.atomic_json(manifest_path, manifest)
        except (OSError, ValueError, TypeError) as exc:
            terminal = "failed"
            job.error = "terminal manifest could not be recorded: " + str(exc)
        finally:
            job.status = terminal
