"""Native OpenEvolve adapter — engine-specific worker over shared discovery lifecycle."""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

from evostrategy.studio import discovery_evidence as evidence
from evostrategy.studio import discovery_lifecycle as life
from evostrategy.studio.discovery_contracts import (
    BENCHMARK_COMPOSITION,
    BENCHMARK_COMPRESSION,
    BENCHMARK_SCALAR,
    BENCHMARK_SORTING,
    CONDITION_EVOLUTIONARY,
    PREFIX_COMP_OE,
    PREFIX_CX_OE,
    PREFIX_SCALAR_OE,
    PREFIX_SORT_OE,
)
from evostrategy.studio.paths import ROOT

BENCH = ROOT / "experiments" / "openevolve_scalar_representation"
SORT_BENCH = ROOT / "experiments" / "openevolve_sorting_network"
COMP_BENCH = ROOT / "experiments" / "openevolve_lossless_compression"
CX_BENCH = ROOT / "experiments" / "openevolve_computational_composition"
DEFAULT_MODEL = life.DEFAULT_MODEL
MAX_ITERATIONS = 10
BENCHMARKS = {
    "scalar": (BENCH, PREFIX_SCALAR_OE, MAX_ITERATIONS),
    "sorting": (SORT_BENCH, PREFIX_SORT_OE, 40),
    "compression": (COMP_BENCH, PREFIX_COMP_OE, 20),
    "composition": (CX_BENCH, PREFIX_CX_OE, 20),
}

# Shared lifecycle job table (tests may clear this dict).
_lock = life.jobs_lock()
_jobs = life._jobs


def _sys_executable() -> str:
    return sys.executable


def _openevolve_cmd() -> list[str]:
    venv_bin = ROOT / ".venv" / "bin" / "openevolve-run"
    if venv_bin.is_file():
        return [str(venv_bin)]
    return [_sys_executable(), "-m", "openevolve.cli"]


def _oe_env() -> dict[str, str]:
    env = dict(os.environ)
    env.setdefault("OPENAI_API_KEY", "ollama")
    return env


def _independent_review(out: Path, evaluator: Path) -> dict[str, Any] | None:
    src = out / "best" / "best_program.py"
    if not src.is_file():
        return None
    spec = importlib.util.spec_from_file_location("studio_scalar_oe_evaluator", evaluator)
    if spec is None or spec.loader is None:
        return {"status": "evaluator_unavailable"}
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    review = mod.review(str(src))
    result: dict[str, Any] = {"status": "reviewed", **review}
    if out.name.startswith("sort-oe-"):
        try:
            indep = evidence.load_independent_sorting_verify().verify_file(src)
            result["independent_implementation"] = indep
            result["independent_agreement"] = (
                "matched"
                if indep.get("exhaustive_binary_passed") == review.get("exhaustive_binary_passed")
                else "mismatch"
            )
        except (OSError, ValueError, TypeError) as exc:
            result["independent_implementation"] = {"status": "failed", "error": str(exc)}
            result["independent_agreement"] = "unavailable"
    elif out.name.startswith("comp-oe-") or out.name.startswith("cx-oe-"):
        try:
            import importlib.util

            verify_path = (
                CX_BENCH / "independent_verify.py"
                if out.name.startswith("cx-oe-")
                else COMP_BENCH / "independent_verify.py"
            )
            spec = importlib.util.spec_from_file_location("studio_comp_independent", verify_path)
            if spec is None or spec.loader is None:
                raise FileNotFoundError(verify_path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            indep = mod.verify_file(src)
            result["independent_implementation"] = indep
            result["independent_agreement"] = (
                "matched"
                if bool(indep.get("exact_reconstruction")) == bool(review.get("exact_reconstruction"))
                else "mismatch"
            )
            for key in (
                "compression_ratio",
                "encoded_bytes",
                "original_bytes",
                "fixtures_passed",
                "fixtures_total",
                "generalizes_exact",
            ):
                if key in indep:
                    result[key] = indep[key]
            result["exact_reconstruction"] = 1.0 if indep.get("exact_reconstruction") else 0.0
            if isinstance(review.get("validation"), dict):
                result.update({k: review["validation"][k] for k in review["validation"]})
            if isinstance(review.get("structural_fingerprint"), str):
                result["structural_fingerprint"] = review["structural_fingerprint"]
        except (OSError, ValueError, TypeError) as exc:
            result["independent_implementation"] = {"status": "failed", "error": str(exc)}
            result["independent_agreement"] = "unavailable"
    return result


def summarize_run(path: Path) -> dict[str, Any]:
    return life.summarize_path(path)


def inventory(benchmark: str = "scalar") -> dict[str, Any]:
    if benchmark not in BENCHMARKS:
        raise ValueError("unsupported benchmark")
    return life.inventory(benchmark=benchmark, condition=CONDITION_EVOLUTIONARY)


def get_run(run_id: str) -> dict[str, Any] | None:
    matched = life.match_run(run_id)
    if matched is None or matched[1] != CONDITION_EVOLUTIONARY:
        return None
    return life.get_run(run_id)


def start_run(*, iterations: int = 5, model: str = DEFAULT_MODEL, benchmark: str = "scalar") -> dict[str, Any]:
    if benchmark not in BENCHMARKS:
        raise ValueError("unsupported benchmark")
    _bench, prefix, limit = BENCHMARKS[benchmark]
    if type(iterations) is not int or not 1 <= iterations <= limit:
        raise ValueError(f"iterations must be 1..{limit}")
    out, job = life.prepare_run_directory(
        prefix=prefix,
        benchmark=benchmark,
        condition=CONDITION_EVOLUTIONARY,
        model=model,
        budget=iterations,
        budget_key="iterations",
    )
    life.start_worker(job, out, _oe_worker)
    return get_run(job.run_id) or life.summarize_path(out)


def _oe_worker(job: life.DiscoveryJob, out: Path) -> None:
    inputs = out / "inputs"
    trusted_evaluator = BENCHMARKS[job.benchmark][0] / "evaluator.py"
    iterations = job.budget
    model = job.model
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
        for name, key in (
            ("initial_program.py", "initial_sha256"),
            ("evaluator.py", "evaluator_sha256"),
            ("config.yaml", "config_sha256"),
        ):
            if evidence.file_sha(inputs / name) != manifest[key]:
                raise ValueError("launch input hash mismatch: " + name)
        env = _oe_env()
        if job.benchmark in (BENCHMARK_SORTING, BENCHMARK_COMPRESSION, BENCHMARK_COMPOSITION):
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
        metrics, source = life.read_best(out, strict=proc.returncode == 0)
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
                job.independent_review = {"status": "review_failed", "error": str(exc)}
    except Exception as exc:  # noqa: BLE001
        terminal = "failed"
        job.error = str(exc)
        try:
            job.log_tail = log_path.read_text(encoding="utf-8")[-8000:]
        except OSError:
            pass
    finally:
        sealed = life.publish_terminal(job, out, terminal=terminal, returncode=returncode)
        if sealed is None and terminal == "complete":
            terminal = "failed"
            if not job.error:
                job.error = "terminal evidence seal failed"
        elif sealed is None:
            try:
                evidence.finalize_terminal_manifest(
                    out,
                    terminal=terminal,
                    finished_at=job.finished_at,
                    error=job.error,
                    returncode=returncode,
                    post_run_review=job.independent_review,
                    best_source_sha256=evidence.sha(job.best_source) if job.best_source else None,
                    dispositions=evidence.assess_dispositions(
                        benchmark=job.benchmark,
                        execution_status=terminal,
                        best_source=job.best_source,
                        recorded_metrics=job.metrics or {},
                        evaluator_review=job.independent_review
                        if isinstance(job.independent_review, dict)
                        else None,
                        attempt_count=sum(
                            1
                            for _ in (out / "evaluation_attempts.jsonl").open(encoding="utf-8")
                            if _.strip()
                        )
                        if (out / "evaluation_attempts.jsonl").is_file()
                        else 0,
                        seed_source=(out / "inputs" / "initial_program.py").read_text(encoding="utf-8")
                        if (out / "inputs" / "initial_program.py").is_file()
                        else None,
                        seal_valid=False,
                        inventory_ok=False,
                    ),
                )
            except (OSError, ValueError, TypeError):
                pass
        job.status = terminal
