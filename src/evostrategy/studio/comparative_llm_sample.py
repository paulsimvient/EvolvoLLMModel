"""Independent LLM sampling baseline for sorting networks.

This is not evolutionary search: each proposal is an independent chat completion
evaluated by the same trusted sorting evaluator. No parent lineage is claimed.
"""
from __future__ import annotations

import json
import re
import shutil
import tempfile
import threading
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evostrategy.studio import discovery_evidence as evidence
from evostrategy.studio.discovery_contracts import (
    BENCHMARK_SORTING,
    CONDITION_LLM_SAMPLE,
    PREFIX_SORT_LLM,
)
from evostrategy.studio.paths import ROOT

SORT_BENCH = ROOT / "experiments" / "openevolve_sorting_network"
ARTIFACT_ROOT = ROOT / "artifacts" / "studio"
RUN_NAME = re.compile(r"^sort-llm-[A-Za-z0-9_-]+$")
DEFAULT_MODEL = "qwen2.5-coder:7b"
MAX_SAMPLES = 8
PROMPT = """Return only one Python function of the form:
def sort_network():
    return [(i, j), ...]
Use integer wire indices 0..7 with i < j. Prefer fewer correct comparators.
No markdown, no explanation.
"""


@dataclass
class LlmSampleJob:
    run_id: str
    status: str = "queued"
    started_at: str | None = None
    finished_at: str | None = None
    samples: int = 3
    model: str = DEFAULT_MODEL
    error: str | None = None
    metrics: dict[str, Any] = field(default_factory=dict)
    best_source: str | None = None
    independent_review: dict[str, Any] | None = None
    proposals: list[dict[str, Any]] = field(default_factory=list)


_jobs: dict[str, LlmSampleJob] = {}
_lock = threading.Lock()
_launch_lock = threading.Lock()


def _ollama_complete(model: str, prompt: str) -> str:
    payload = json.dumps({
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": 0.8},
    }).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as response:
        body = json.loads(response.read().decode("utf-8"))
    text = body.get("response")
    if not isinstance(text, str):
        raise ValueError("ollama response missing text")
    return text


def _extract_function(text: str) -> str:
    fence = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    block = fence.group(1) if fence else text
    match = re.search(r"(def\s+sort_network\s*\(\s*\)\s*:[\s\S]*)", block)
    if not match:
        raise ValueError("no sort_network function in model response")
    return match.group(1).strip() + "\n"


def _append_ledger(path: Path, source: str, metrics: dict, error: str | None) -> None:
    line = json.dumps({
        "source": source,
        "source_sha256": evidence.sha(source),
        "metrics": metrics,
        "error": error,
        "condition": CONDITION_LLM_SAMPLE,
    }, allow_nan=False) + "\n"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()


def start_run(*, samples: int = 3, model: str = DEFAULT_MODEL) -> dict[str, Any]:
    if type(samples) is not int or not 1 <= samples <= MAX_SAMPLES:
        raise ValueError(f"samples must be 1..{MAX_SAMPLES}")
    if not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9._:/-]{1,128}", model):
        raise ValueError("invalid model name")
    with _launch_lock:
        with _lock:
            if any(job.status in ("queued", "running") for job in _jobs.values()):
                raise ValueError("another comparative sampling job is active")
        from evostrategy.studio import scalar_openevolve as oe

        with oe._lock:
            if any(job.status in ("queued", "running") for job in oe._jobs.values()):
                raise ValueError("another native discovery job is active")
        ARTIFACT_ROOT.mkdir(parents=True, exist_ok=True)
        out = Path(tempfile.mkdtemp(prefix=PREFIX_SORT_LLM, dir=str(ARTIFACT_ROOT)))
        run_id = out.name
        inputs = out / "inputs"
        inputs.mkdir()
        for name in ("initial_program.py", "evaluator.py", "config.yaml"):
            shutil.copyfile(SORT_BENCH / name, inputs / name)
        job = LlmSampleJob(
            run_id=run_id,
            status="running",
            started_at=datetime.now(timezone.utc).isoformat(),
            samples=samples,
            model=model,
        )
        evidence.atomic_json(out / "studio_manifest.json", {
            "schema": 1,
            "run_id": run_id,
            "benchmark_id": BENCHMARK_SORTING,
            "condition": CONDITION_LLM_SAMPLE,
            "model": model,
            "samples": samples,
            "status": "running",
            "started_at": job.started_at,
            "initial_sha256": evidence.file_sha(inputs / "initial_program.py"),
            "evaluator_sha256": evidence.file_sha(inputs / "evaluator.py"),
            "config_sha256": evidence.file_sha(inputs / "config.yaml"),
            "evolutionary_search": False,
        })
        with _lock:
            _jobs[run_id] = job
        thread = threading.Thread(
            target=_run_job, args=(job, out), daemon=True, name=f"llm-sample-{run_id}"
        )
        thread.start()
        return summarize(out)


def _run_job(job: LlmSampleJob, out: Path) -> None:
    terminal = "failed"
    returncode = 1
    ledger = out / "evaluation_attempts.jsonl"
    programs = out / "checkpoints" / "checkpoint_1" / "programs"
    programs.mkdir(parents=True)
    seed = (out / "inputs" / "initial_program.py").read_text(encoding="utf-8")
    mod = evidence.load_trusted_evaluator(out / "inputs" / "evaluator.py")
    best_score = float("-inf")
    best_source = seed
    best_metrics: dict[str, Any] = {}
    best_id = "seed"
    try:
        # Record seed as baseline proposal 0 (not an evolutionary parent).
        seed_metrics = mod.inspect_source(seed)["metrics"]
        _append_ledger(ledger, seed, seed_metrics, None)
        (programs / "seed.json").write_text(json.dumps({
            "id": "seed",
            "code": seed,
            "parent_id": None,
            "iteration_found": 0,
            "metrics": seed_metrics,
            "condition": CONDITION_LLM_SAMPLE,
        }), encoding="utf-8")
        best_score = float(seed_metrics.get("combined_score") or 0)
        best_metrics = dict(seed_metrics)
        best_metrics["program_id"] = "seed"
        job.proposals.append({"id": "seed", "metrics": seed_metrics, "error": None})

        for index in range(1, job.samples + 1):
            pid = f"sample-{index}"
            error = None
            source = ""
            metrics: dict[str, Any] = {"combined_score": 0.0, "valid_network": 0.0}
            try:
                raw = _ollama_complete(job.model, PROMPT)
                source = _extract_function(raw)
                metrics = mod.inspect_source(source)["metrics"]
            except (OSError, ValueError, urllib.error.URLError, TimeoutError) as exc:
                error = str(exc)
                source = source or f"# invalid sample {index}\n"
            _append_ledger(ledger, source, metrics, error)
            (programs / f"{pid}.json").write_text(json.dumps({
                "id": pid,
                "code": source,
                "parent_id": None,
                "iteration_found": index,
                "metrics": metrics,
                "condition": CONDITION_LLM_SAMPLE,
            }), encoding="utf-8")
            job.proposals.append({"id": pid, "metrics": metrics, "error": error})
            score = float(metrics.get("combined_score") or 0)
            if error is None and score > best_score:
                best_score = score
                best_source = source
                best_metrics = dict(metrics)
                best_metrics["program_id"] = pid
                best_id = pid

        (out / "best").mkdir(exist_ok=True)
        (out / "best" / "best_program.py").write_text(best_source, encoding="utf-8")
        evidence.atomic_json(out / "best" / "best_program_info.json", {
            "id": best_id,
            "iteration": best_metrics.get("iteration", 0),
            "metrics": {k: v for k, v in best_metrics.items() if k != "program_id"},
        })
        job.best_source = best_source
        job.metrics = best_metrics
        try:
            job.independent_review = {
                "status": "reviewed",
                **mod.inspect_source(best_source, validation=True)["validation"],
                "independent_implementation": evidence.load_independent_sorting_verify().verify_source(
                    best_source
                ),
            }
            indep = job.independent_review["independent_implementation"]
            job.independent_review["independent_agreement"] = (
                "matched"
                if indep.get("exhaustive_binary_passed")
                == job.independent_review.get("exhaustive_binary_passed")
                else "mismatch"
            )
        except (OSError, ValueError, TypeError) as exc:
            job.independent_review = {"status": "review_failed", "error": str(exc)}
        terminal = "complete"
        returncode = 0
        (out / "studio_run.log").write_text(
            f"comparative llm_sample model={job.model} samples={job.samples}\n",
            encoding="utf-8",
        )
    except Exception as exc:  # noqa: BLE001
        job.error = str(exc)
        terminal = "failed"
    finally:
        job.finished_at = datetime.now(timezone.utc).isoformat()
        try:
            evidence.publish_terminal_evidence(
                out,
                benchmark=BENCHMARK_SORTING,
                terminal=terminal,
                finished_at=job.finished_at,
                error=job.error,
                returncode=returncode,
                post_run_review=job.independent_review,
                best_source=job.best_source,
                metrics=job.metrics,
                model=job.model,
                iterations=job.samples,
                started_at=job.started_at,
                model_digest=evidence.probe_model_digest(job.model),
                evaluator_path=SORT_BENCH / "evaluator.py",
                seed_source=seed,
            )
        except Exception as exc:  # noqa: BLE001
            job.error = (job.error or "") + f"; seal_failed:{exc}"
            if terminal == "complete":
                terminal = "failed"
        job.status = terminal


def summarize(path: Path) -> dict[str, Any]:
    manifest = None
    try:
        if (path / "studio_manifest.json").is_file():
            manifest = evidence.read_json(path / "studio_manifest.json")
    except (OSError, ValueError, TypeError):
        manifest = None
    metrics, source = {}, None
    try:
        info = path / "best" / "best_program_info.json"
        src = path / "best" / "best_program.py"
        if info.is_file() and src.is_file():
            raw = evidence.read_json(info)
            metrics = evidence.metrics_only(raw.get("metrics") or {})
            if isinstance(raw.get("id"), str):
                metrics["program_id"] = raw["id"]
            source = src.read_text(encoding="utf-8")
    except (OSError, ValueError, TypeError):
        pass
    with _lock:
        live = _jobs.get(path.name)
    if live is not None:
        status, error, independent, samples, model = (
            live.status, live.error, live.independent_review, live.samples, live.model
        )
        metrics = live.metrics or metrics
        source = live.best_source or source
    else:
        status = (manifest or {}).get("status", "incomplete")
        if status in ("running", "queued"):
            status = "interrupted"
        error = (manifest or {}).get("error")
        independent = (manifest or {}).get("post_run_review")
        samples = (manifest or {}).get("samples")
        model = (manifest or {}).get("model")
    return {
        "run_id": path.name,
        "kind": "sorting_network_llm_sample",
        "benchmark_id": BENCHMARK_SORTING,
        "condition": CONDITION_LLM_SAMPLE,
        "evolutionary_search": False,
        "status": status,
        "output_dir": str(path),
        "metrics": metrics,
        "best_source": source,
        "independent_review": independent,
        "error": error,
        "samples": samples,
        "model": model,
        "note": "Independent LLM sampling baseline; not evolutionary search.",
    }


def inventory() -> dict[str, Any]:
    items = []
    if ARTIFACT_ROOT.is_dir():
        for path in sorted(ARTIFACT_ROOT.iterdir(), key=lambda p: p.stat().st_mtime, reverse=True):
            if path.is_dir() and RUN_NAME.fullmatch(path.name):
                items.append(summarize(path))
    with _lock:
        active = any(job.status in ("queued", "running") for job in _jobs.values())
    return {
        "kind": "sorting_network_llm_sample_inventory",
        "items": items,
        "active_job": active,
        "condition": CONDITION_LLM_SAMPLE,
        "evolutionary_search": False,
        "cli_available": True,
    }


def get_run(run_id: str) -> dict[str, Any] | None:
    if not RUN_NAME.fullmatch(run_id):
        return None
    path = ARTIFACT_ROOT / run_id
    if not path.is_dir() or path.is_symlink():
        return None
    summary = summarize(path)
    try:
        summary["discovery"] = evidence.detail(
            path,
            BENCHMARK_SORTING,
            SORT_BENCH / "evaluator.py",
            summary["status"],
            summary["metrics"],
            summary["best_source"],
        )
        if isinstance(summary["discovery"], dict):
            summary["discovery"]["condition"] = CONDITION_LLM_SAMPLE
            summary["discovery"]["evolutionary_search"] = False
    except (OSError, ValueError, TypeError) as exc:
        summary["discovery_error"] = str(exc)
    return summary
