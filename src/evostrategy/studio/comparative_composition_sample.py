"""Independent LLM sampling for typed computational composition (P3)."""
from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from evostrategy.studio import discovery_evidence as evidence
from evostrategy.studio import discovery_lifecycle as life
from evostrategy.studio.discovery_contracts import (
    BENCHMARK_COMPOSITION,
    CONDITION_LLM_SAMPLE,
    PREFIX_CX_LLM,
)

DEFAULT_MODEL = life.DEFAULT_MODEL
MAX_SAMPLES = 8
PROMPT = """Return only one Python function:
def transform():
    return {"version": 2, "composition": [{"transform": "rle", "params": {}}]}
Allowed transforms: identity, delta, rle, nibble_pack, xor_const (mask), frame (tag).
Prefer exact reconstruction then efficiency. No markdown.
"""
INFERENCE_OPTIONS = {"temperature": 0.8}
_lock = life.jobs_lock()
_jobs = life._jobs


def _ollama_complete(model: str, prompt: str) -> tuple[str, dict[str, Any]]:
    payload = json.dumps({
        "model": model, "prompt": prompt, "stream": False, "options": dict(INFERENCE_OPTIONS),
    }).encode()
    req = urllib.request.Request(
        "http://127.0.0.1:11434/api/generate", data=payload,
        headers={"Content-Type": "application/json"}, method="POST",
    )
    started = time.perf_counter()
    with urllib.request.urlopen(req, timeout=120) as response:
        body = json.loads(response.read().decode())
    text = body.get("response")
    if not isinstance(text, str):
        raise ValueError("ollama response missing text")
    return text, {
        "elapsed_s": time.perf_counter() - started,
        "eval_count": body.get("eval_count"),
        "prompt_eval_count": body.get("prompt_eval_count"),
        "model_digest": evidence.probe_model_digest(model),
        "inference_options": dict(INFERENCE_OPTIONS),
        "prompt_sha256": evidence.sha(prompt),
    }


def _extract(text: str) -> str:
    fence = re.search(r"```(?:python)?\s*(.*?)```", text, re.DOTALL | re.IGNORECASE)
    block = fence.group(1) if fence else text
    match = re.search(r"(def\s+transform\s*\(\s*\)\s*:[\s\S]*)", block)
    if not match:
        raise ValueError("no transform function")
    return match.group(1).strip() + "\n"


def _append(path: Path, source: str, metrics: dict, error: str | None, usage: dict | None) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({
            "source": source, "source_sha256": evidence.sha(source),
            "content_id": "content:" + evidence.sha(source), "metrics": metrics,
            "error": error, "condition": CONDITION_LLM_SAMPLE,
            "lineage_kind": "independent_proposal", "parent_id": None, "model_call": usage,
        }, allow_nan=False) + "\n")


def start_run(*, samples: int = 3, model: str = DEFAULT_MODEL) -> dict[str, Any]:
    if type(samples) is not int or not 1 <= samples <= MAX_SAMPLES:
        raise ValueError(f"samples must be 1..{MAX_SAMPLES}")
    out, job = life.prepare_run_directory(
        prefix=PREFIX_CX_LLM, benchmark=BENCHMARK_COMPOSITION, condition=CONDITION_LLM_SAMPLE,
        model=model, budget=samples, budget_key="samples",
        extra_manifest={
            "prompt": PROMPT, "prompt_sha256": evidence.sha(PROMPT),
            "inference_options": dict(INFERENCE_OPTIONS),
            "budget_semantics": "independent_sample_count_not_openevolve_iterations",
            "fitness_partition": "development_only",
        },
    )
    life.start_worker(job, out, _worker)
    return get_run(job.run_id) or life.summarize_path(out)


def _worker(job: life.DiscoveryJob, out: Path) -> None:
    terminal, returncode = "failed", 1
    ledger = out / "evaluation_attempts.jsonl"
    programs = out / "checkpoints" / "checkpoint_1" / "programs"
    programs.mkdir(parents=True)
    seed = (out / "inputs" / "initial_program.py").read_text(encoding="utf-8")
    mod = evidence.load_trusted_evaluator(out / "inputs" / "evaluator.py")
    best_score, best_source, best_metrics, best_id = float("-inf"), seed, {}, "seed"
    model_calls: list[dict[str, Any]] = []
    try:
        seed_metrics = mod.inspect_source(seed)["metrics"]
        _append(ledger, seed, seed_metrics, None, None)
        (programs / "seed.json").write_text(json.dumps({
            "id": "seed", "code": seed, "parent_id": None, "iteration_found": 0,
            "metrics": seed_metrics, "condition": CONDITION_LLM_SAMPLE,
            "lineage_kind": "independent_proposal", "content_id": "content:" + evidence.sha(seed),
        }), encoding="utf-8")
        best_score = float(seed_metrics.get("combined_score") or 0)
        best_metrics = dict(seed_metrics)
        best_metrics["program_id"] = "seed"
        for index in range(1, job.budget + 1):
            pid, error, source, usage = f"sample-{index}", None, "", None
            metrics = {"combined_score": 0.0, "exact_reconstruction": 0.0, "valid_transform": 0.0}
            try:
                raw, usage = _ollama_complete(job.model, PROMPT)
                model_calls.append({"sample": index, **usage})
                source = _extract(raw)
                metrics = mod.inspect_source(source)["metrics"]
            except (OSError, ValueError, urllib.error.URLError, TimeoutError) as exc:
                error = str(exc)
                source = source or f"# invalid sample {index}\n"
                model_calls.append({"sample": index, "error": error, **(usage or {})})
            _append(ledger, source, metrics, error, usage)
            (programs / f"{pid}.json").write_text(json.dumps({
                "id": pid, "code": source, "parent_id": None, "iteration_found": index,
                "metrics": metrics, "condition": CONDITION_LLM_SAMPLE,
                "lineage_kind": "independent_proposal", "content_id": "content:" + evidence.sha(source),
            }), encoding="utf-8")
            score = float(metrics.get("combined_score") or 0)
            if error is None and score > best_score:
                best_score, best_source, best_id = score, source, pid
                best_metrics = dict(metrics)
                best_metrics["program_id"] = pid
        (out / "best").mkdir(exist_ok=True)
        (out / "best" / "best_program.py").write_text(best_source, encoding="utf-8")
        evidence.atomic_json(out / "best" / "best_program_info.json", {
            "id": best_id, "iteration": 0,
            "metrics": {k: v for k, v in best_metrics.items() if k != "program_id"},
        })
        job.best_source, job.metrics = best_source, best_metrics
        job.extras["model_calls"] = model_calls
        try:
            review = mod.inspect_source(best_source, validation=True)
            import importlib.util
            spec = importlib.util.spec_from_file_location("cx_llm_indep", life.CX_BENCH / "independent_verify.py")
            assert spec and spec.loader
            indep_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(indep_mod)
            indep = indep_mod.verify_source(best_source)
            job.independent_review = {
                "status": "reviewed", **(review.get("validation") or {}),
                "independent_implementation": indep, "model_calls": model_calls,
                "exact_reconstruction": review["metrics"].get("exact_reconstruction"),
                "compression_ratio": review["metrics"].get("compression_ratio"),
                "fixtures_passed": review["metrics"].get("fixtures_passed"),
                "fixtures_total": review["metrics"].get("fixtures_total"),
                "structural_fingerprint": review.get("structural_fingerprint"),
                "independent_agreement": (
                    "matched"
                    if bool(review["metrics"].get("exact_reconstruction") == 1.0)
                    == bool(indep.get("exact_reconstruction")) else "mismatch"
                ),
            }
        except (OSError, ValueError, TypeError, AssertionError) as exc:
            job.independent_review = {"status": "review_failed", "error": str(exc), "model_calls": model_calls}
        terminal, returncode = "complete", 0
        (out / "studio_run.log").write_text(json.dumps({
            "condition": CONDITION_LLM_SAMPLE, "benchmark": BENCHMARK_COMPOSITION,
            "model": job.model, "samples": job.budget, "model_calls": model_calls,
            "note": "independent sampling; not evolutionary search",
        }, indent=2) + "\n", encoding="utf-8")
    except Exception as exc:  # noqa: BLE001
        job.error = str(exc)
    finally:
        sealed = life.publish_terminal(job, out, terminal=terminal, returncode=returncode)
        if sealed is None and terminal == "complete":
            terminal = "failed"
            job.error = job.error or "terminal evidence seal failed"
        job.status = terminal


def inventory() -> dict[str, Any]:
    return life.inventory(benchmark=BENCHMARK_COMPOSITION, condition=CONDITION_LLM_SAMPLE)


def get_run(run_id: str) -> dict[str, Any] | None:
    matched = life.match_run(run_id)
    if matched is None or matched != (BENCHMARK_COMPOSITION, CONDITION_LLM_SAMPLE):
        return None
    return life.get_run(run_id)
