"""Studio control surface for the fixed scalar-expression OpenEvolve benchmark.

Launches only experiments/openevolve_scalar_representation with the bounded
non-executing evaluator. Does not reopen general /api/math/discover or untrusted
policy execution (HOLD unchanged for those paths).
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evostrategy.studio.paths import ROOT

BENCH = ROOT / "experiments" / "openevolve_scalar_representation"
INITIAL = BENCH / "initial_program.py"
EVALUATOR = BENCH / "evaluator.py"
CONFIG = BENCH / "config.yaml"
ARTIFACT_ROOT = ROOT / "artifacts" / "studio"
RUN_NAME = re.compile(r"^scalar-oe-[A-Za-z0-9_-]+$")
DEFAULT_MODEL = "qwen2.5-coder:7b"
MAX_ITERATIONS = 10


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


_jobs: dict[str, ScalarOeJob] = {}
_lock = threading.Lock()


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


def _run_dirs() -> list[Path]:
    if not ARTIFACT_ROOT.is_dir():
        return []
    return sorted(
        (p for p in ARTIFACT_ROOT.iterdir() if p.is_dir() and RUN_NAME.match(p.name)),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )


def _read_best(out: Path) -> tuple[dict[str, Any], str | None]:
    info_path = out / "best" / "best_program_info.json"
    src_path = out / "best" / "best_program.py"
    metrics: dict[str, Any] = {}
    if info_path.is_file():
        raw = json.loads(info_path.read_text(encoding="utf-8"))
        metrics = raw.get("metrics") or raw
        metrics = {**metrics, "program_id": raw.get("id"), "iteration": raw.get("iteration")}
    source = src_path.read_text(encoding="utf-8") if src_path.is_file() else None
    return metrics, source


def _independent_review(out: Path) -> dict[str, Any] | None:
    src = out / "best" / "best_program.py"
    if not src.is_file():
        return None
    # Import evaluator as data path — same module Studio tests use.
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "studio_scalar_oe_evaluator", EVALUATOR
    )
    if spec is None or spec.loader is None:
        return {"status": "evaluator_unavailable"}
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    review = mod.review(str(src))
    return {"status": "reviewed", **review}


def summarize_run(path: Path) -> dict[str, Any]:
    metrics, source = _read_best(path)
    on_disk_complete = (path / "best" / "best_program.py").is_file()
    status = "complete" if on_disk_complete else "incomplete"
    with _lock:
        live = _jobs.get(path.name)
    if live is not None:
        # Prefer live status while running, but never hide a finished artifact.
        if live.status in ("running", "queued") and on_disk_complete:
            status = "complete"
        else:
            status = live.status
        metrics = live.metrics or metrics
        source = live.best_source or source
        error = live.error
        independent = live.independent_review
        log_tail = live.log_tail
        iterations = live.iterations
        model = live.model
    else:
        error = None
        independent = None
        log_tail = ""
        log = path / "studio_run.log"
        if log.is_file():
            log_tail = log.read_text(encoding="utf-8")[-4000:]
        iterations = None
        model = DEFAULT_MODEL
        if independent is None and status == "complete":
            try:
                independent = _independent_review(path)
            except Exception as exc:  # noqa: BLE001
                independent = {"status": "review_failed", "error": str(exc)}
    return {
        "run_id": path.name,
        "kind": "scalar_expression_openevolve",
        "status": status,
        "output_dir": str(path),
        "metrics": metrics,
        "best_source": source,
        "independent_review": independent,
        "error": error,
        "log_tail": log_tail[-4000:] if log_tail else "",
        "iterations": iterations,
        "model": model,
        "benchmark": str(BENCH.relative_to(ROOT)),
        "arbitrary_python_execution": False,
        "general_math_discover_hold": True,
        "note": (
            "Bounded arithmetic-expression OpenEvolve only. "
            "Candidate source is never imported or exec'd."
        ),
    }


def inventory() -> dict[str, Any]:
    items = [summarize_run(p) for p in _run_dirs()]
    return {
        "kind": "scalar_expression_openevolve_inventory",
        "items": items,
        "benchmark": str(BENCH.relative_to(ROOT)),
        "cli_available": (ROOT / ".venv" / "bin" / "openevolve-run").is_file()
        or True,
        "general_math_discover": "HOLD",
        "authority": "allowed_bounded_scalar_expression",
    }


def get_run(run_id: str) -> dict[str, Any] | None:
    if not RUN_NAME.match(run_id):
        return None
    path = ARTIFACT_ROOT / run_id
    with _lock:
        live = _jobs.get(run_id)
    if live is not None and (not path.is_dir()):
        return {
            "run_id": live.run_id,
            "kind": live.kind,
            "status": live.status,
            "output_dir": live.output_dir,
            "metrics": live.metrics,
            "best_source": live.best_source,
            "independent_review": live.independent_review,
            "error": live.error,
            "log_tail": live.log_tail[-4000:],
            "iterations": live.iterations,
            "model": live.model,
            "benchmark": str(BENCH.relative_to(ROOT)),
            "arbitrary_python_execution": False,
            "general_math_discover_hold": True,
        }
    if not path.is_dir():
        return None
    return summarize_run(path)


def start_run(*, iterations: int = 5, model: str = DEFAULT_MODEL) -> dict[str, Any]:
    if not isinstance(iterations, int) or not 1 <= iterations <= MAX_ITERATIONS:
        raise ValueError(f"iterations must be 1..{MAX_ITERATIONS}")
    if not INITIAL.is_file() or not EVALUATOR.is_file() or not CONFIG.is_file():
        raise FileNotFoundError("scalar OpenEvolve benchmark files missing")

    ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
    out = Path(
        __import__("tempfile").mkdtemp(prefix="scalar-oe-", dir=str(ARTIFACT_ROOT))
    )
    run_id = out.name
    if not RUN_NAME.match(run_id):
        raise RuntimeError(f"unexpected run directory name: {run_id}")

    job = ScalarOeJob(
        run_id=run_id,
        status="running",
        started_at=datetime.now(timezone.utc).isoformat(),
        output_dir=str(out),
        iterations=iterations,
        model=model or DEFAULT_MODEL,
    )
    with _lock:
        _jobs[run_id] = job

    thread = threading.Thread(
        target=_run_job,
        args=(job, out, iterations, job.model),
        daemon=True,
        name=f"scalar-oe-{run_id}",
    )
    thread.start()
    return get_run(run_id) or summarize_run(out)


def _run_job(job: ScalarOeJob, out: Path, iterations: int, model: str) -> None:
    cmd = _openevolve_cmd() + [
        str(INITIAL),
        str(EVALUATOR),
        "--config",
        str(CONFIG),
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
        metrics, source = _read_best(out)
        job.metrics = metrics
        job.best_source = source
        if proc.returncode != 0:
            job.status = "failed"
            job.error = f"openevolve-run exited {proc.returncode}"
        elif not source:
            job.status = "failed"
            job.error = "no best_program.py recorded"
        else:
            job.status = "complete"
            try:
                job.independent_review = _independent_review(out)
            except Exception as exc:  # noqa: BLE001
                job.independent_review = {
                    "status": "review_failed",
                    "error": str(exc),
                }
    except Exception as exc:  # noqa: BLE001
        job.status = "failed"
        job.error = str(exc)
        try:
            job.log_tail = log_path.read_text(encoding="utf-8")[-8000:]
        except OSError:
            pass
    finally:
        job.finished_at = datetime.now(timezone.utc).isoformat()
