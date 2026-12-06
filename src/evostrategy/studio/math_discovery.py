"""Independent OpenEvolve mathematical program-discovery (not sim control).

Runs the upstream function_minimization example against local Ollama.
Does not execute MPE2 policies and does not lift the generated-code HOLD.
"""
from __future__ import annotations

import json
import subprocess
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evostrategy.studio.paths import (
    HISTORICAL_MATH,
    MATH_ARTIFACTS,
    MATH_CONFIG,
    MATH_EXAMPLE,
    ROOT,
)


@dataclass
class MathJob:
    job_id: str
    status: str = "queued"
    started_at: str | None = None
    finished_at: str | None = None
    output_dir: str | None = None
    iterations: int = 2
    model: str = "qwen2.5-coder:7b"
    error: str | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    log_tail: str = ""


_jobs: dict[str, MathJob] = {}
_lock = threading.Lock()


def list_historical() -> list[dict[str, Any]]:
    """Read-only index of preserved Phase 0 OpenEvolve math artifacts."""
    items: list[dict[str, Any]] = []
    for name in (
        "openevolve_full_rewrite_run",
        "openevolve_diff_run",
    ):
        p = ROOT / "artifacts" / "phase0" / name
        if not p.is_dir():
            continue
        meta = p / "best" / "best_program_info.json"
        metrics = json.loads(meta.read_text(encoding="utf-8")) if meta.is_file() else {}
        items.append(
            {
                "id": f"phase0_{name}",
                "path": str(p),
                "metrics": metrics.get("metrics") or metrics,
                "best_program": str(p / "best" / "best_program.py"),
            }
        )
    if HISTORICAL_MATH.is_dir() and not any(
        i["path"] == str(HISTORICAL_MATH) for i in items
    ):
        meta = HISTORICAL_MATH / "best" / "best_program_info.json"
        metrics = json.loads(meta.read_text(encoding="utf-8")) if meta.is_file() else {}
        items.insert(
            0,
            {
                "id": "phase0_openevolve_full_rewrite",
                "path": str(HISTORICAL_MATH),
                "metrics": metrics.get("metrics") or metrics,
                "best_program": str(HISTORICAL_MATH / "best" / "best_program.py"),
            },
        )
    return items


def get_job(job_id: str) -> MathJob | None:
    with _lock:
        return _jobs.get(job_id)


def list_jobs() -> list[dict[str, Any]]:
    with _lock:
        return [_job_public(j) for j in _jobs.values()]


def _job_public(j: MathJob) -> dict[str, Any]:
    return {
        "job_id": j.job_id,
        "status": j.status,
        "started_at": j.started_at,
        "finished_at": j.finished_at,
        "output_dir": j.output_dir,
        "iterations": j.iterations,
        "model": j.model,
        "error": j.error,
        "metrics": j.metrics,
        "log_tail": j.log_tail[-4000:],
        "track": "mathematical_program_discovery",
        "coupled_to_simulation": False,
    }


MATH_EXECUTION_HOLD = (
    "HOLD: unreviewed OpenEvolve mathematical execution entry point is disabled. "
    "Read-only archive inspection remains available via /api/math/historical and "
    "/api/math/lineage-inventory. Generated-code execution remains closed."
)


class MathExecutionHoldError(RuntimeError):
    """Raised when an unreviewed OpenEvolve launch is attempted."""


def start_job(
    iterations: int = 2,
    model: str = "qwen2.5-coder:7b",
) -> MathJob:
    """Disabled pending independent review of execution restrictions (R15)."""
    raise MathExecutionHoldError(MATH_EXECUTION_HOLD)


def _start_job_unreviewed(
    iterations: int = 2,
    model: str = "qwen2.5-coder:7b",
) -> MathJob:
    """Internal retained implementation — not exposed by Studio API."""
    if not MATH_EXAMPLE.is_dir():
        raise FileNotFoundError(f"OpenEvolve example missing: {MATH_EXAMPLE}")
    if not MATH_CONFIG.is_file():
        raise FileNotFoundError(f"Studio math config missing: {MATH_CONFIG}")

    job_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    out = MATH_ARTIFACTS / job_id
    out.mkdir(parents=True, exist_ok=True)
    job = MathJob(
        job_id=job_id,
        status="running",
        started_at=datetime.now(timezone.utc).isoformat(),
        output_dir=str(out),
        iterations=iterations,
        model=model,
    )
    with _lock:
        _jobs[job_id] = job

    thread = threading.Thread(
        target=_run_openevolve,
        args=(job, out, iterations, model),
        daemon=True,
        name=f"studio-math-{job_id}",
    )
    thread.start()
    return job


def _run_openevolve(job: MathJob, out: Path, iterations: int, model: str) -> None:
    initial = MATH_EXAMPLE / "initial_program.py"
    evaluator = MATH_EXAMPLE / "evaluator.py"
    # Prefer project venv openevolve-run; fall back to module invocation.
    venv_bin = ROOT / ".venv" / "bin" / "openevolve-run"
    cmd: list[str]
    if venv_bin.is_file():
        cmd = [str(venv_bin)]
    else:
        cmd = [sys_executable(), "-m", "openevolve.cli"]

    cmd += [
        str(initial),
        str(evaluator),
        "--config",
        str(MATH_CONFIG),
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
    try:
        with log_path.open("w", encoding="utf-8") as logf:
            logf.write(" ".join(cmd) + "\n")
            logf.flush()
            proc = subprocess.run(
                cmd,
                cwd=str(ROOT),
                stdout=logf,
                stderr=subprocess.STDOUT,
                text=True,
                env=_oe_env(),
                check=False,
            )
        job.log_tail = log_path.read_text(encoding="utf-8")[-8000:]
        info = out / "best" / "best_program_info.json"
        if not info.is_file():
            # OpenEvolve may only write under checkpoints when evolution aborts early.
            checkpoints = sorted((out / "checkpoints").glob("checkpoint_*/best_program_info.json"))
            if checkpoints:
                info = checkpoints[-1]
                # Mirror into best/ for a stable Studio artifact path.
                best_dir = out / "best"
                best_dir.mkdir(parents=True, exist_ok=True)
                for name in ("best_program_info.json", "best_program.py"):
                    src = info.parent / name
                    if src.is_file():
                        (best_dir / name).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
                info = best_dir / "best_program_info.json"
        if info.is_file():
            payload = json.loads(info.read_text(encoding="utf-8"))
            job.metrics = payload.get("metrics") or payload
        if proc.returncode != 0 and not job.metrics:
            job.status = "failed"
            job.error = f"openevolve exit {proc.returncode}"
        elif proc.returncode != 0 and job.metrics:
            # Real evaluation metrics exist (initial and/or evolved); record OE warning.
            job.status = "completed"
            job.error = (
                f"openevolve exit {proc.returncode} "
                "(metrics retained from evaluated programs)"
            )
        else:
            job.status = "completed"
    except Exception as e:  # noqa: BLE001
        job.status = "failed"
        job.error = str(e)
        job.log_tail = (log_path.read_text(encoding="utf-8") if log_path.is_file() else "")[-8000:]
    finally:
        job.finished_at = datetime.now(timezone.utc).isoformat()
        summary = _job_public(job)
        (out / "studio_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


def sys_executable() -> str:
    import sys

    return sys.executable


def _oe_env() -> dict[str, str]:
    import os

    env = os.environ.copy()
    env.setdefault("OPENAI_API_KEY", "ollama")
    env.setdefault("OPENAI_BASE_URL", "http://127.0.0.1:11434/v1")
    return env


def scipy_numpy_baseline(
    *,
    seed: int = 42,
    maxiter: int = 40,
    popsize: int = 15,
) -> dict[str, Any]:
    """Explicit SciPy reference run — persists a recorded Evolution experiment."""
    from evostrategy.studio.evolution_experiments import run_and_record_scipy_evolution

    record = run_and_record_scipy_evolution(seed=seed, maxiter=maxiter, popsize=popsize)
    # Compact response for legacy callers + full record reference.
    return {
        "engine": record["engine"],
        "objective": record["objective_formula"],
        "experiment_id": record["experiment_id"],
        "artifact_path": record.get("artifact_path"),
        "x": record["result"]["x"],
        "y": record["result"]["y"],
        "value": record["result"]["value"],
        "success": record["termination"]["success"],
        "nfev": record["result"]["nfev"],
        "nit": record["nit_solver"],
        "wall_time_s": record["wall_time_s"],
        "generation_history": [
            {
                "generation": g["generation"],
                "best_x": g["best_x"],
                "best_y": g["best_y"],
                "best_objective": g["best_objective"],
                "convergence": g["convergence"],
            }
            for g in record["generation_records"]
        ],
        "best_objective": record["characteristics"]["best_objective_final"],
        "median_objective": record["characteristics"]["median_objective_terminal"],
        "population_diversity": record["characteristics"]["population_dispersion_terminal"],
        "candidate_population": record["terminal_population"],
        "evaluation_count": record["result"]["nfev"],
        "termination": record["termination"],
        "track": "mathematical_reference",
        "kind": "numerical_solver_population",
        "coupled_to_simulation": False,
        "coupled_to_maritime": False,
        "record": record,
    }
