"""Comparative methodology for sorting_network_compactness_v1.

Reference conditions (seed, known 19-CE) are not evolutionary discoveries.
Runnable conditions (llm_sample, evolutionary) use the shared lifecycle.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evostrategy.studio import discovery_evidence as evidence
from evostrategy.studio import discovery_lifecycle as life
from evostrategy.studio.discovery_contracts import (
    CONDITION_EVOLUTIONARY,
    CONDITION_KNOWN_REFERENCE,
    CONDITION_LLM_SAMPLE,
    CONDITION_SEED_REFERENCE,
    EXPERIMENT_SORTING,
    content_id,
    evaluation_id,
)
from evostrategy.studio.paths import ROOT

SORT_BENCH = ROOT / "experiments" / "openevolve_sorting_network"
REVIEW_ROOT = ROOT / "artifacts" / "review"


def reference_conditions() -> dict[str, Any]:
    seed_source = (SORT_BENCH / "initial_program.py").read_text(encoding="utf-8")
    seed_v = evidence.load_independent_sorting_verify().verify_source(seed_source)
    known = evidence.load_known_reference()
    return {
        CONDITION_SEED_REFERENCE: {
            "condition_id": CONDITION_SEED_REFERENCE,
            "label": "Original seed (28-CE insertion)",
            "evolutionary_search": False,
            "comparators": seed_v.get("comparators"),
            "zero_one_verified": seed_v.get("zero_one_verified"),
            "content_id": content_id(evidence.sha(seed_source)),
            "evaluation_id": evaluation_id(kind="reference", identity="seed"),
            "source_sha256": evidence.sha(seed_source),
            "note": "Fixed launch seed; not an evolutionary discovery.",
        },
        CONDITION_KNOWN_REFERENCE: {
            "condition_id": CONDITION_KNOWN_REFERENCE,
            "label": "Known 19-CE Batcher reference",
            "evolutionary_search": False,
            "comparators": known.get("comparators"),
            "zero_one_verified": (known.get("verification") or {}).get("zero_one_verified"),
            "content_id": content_id(known["source_sha256"]),
            "evaluation_id": evaluation_id(kind="reference", identity=known["reference_id"]),
            "source_sha256": known["source_sha256"],
            "construction": known.get("construction"),
            "note": "Literature construction; not an evolutionary discovery.",
        },
    }


def methodology() -> dict[str, Any]:
    return {
        "experiment_id": EXPERIMENT_SORTING,
        "conditions": [
            CONDITION_SEED_REFERENCE,
            CONDITION_KNOWN_REFERENCE,
            CONDITION_LLM_SAMPLE,
            CONDITION_EVOLUTIONARY,
        ],
        "controls": {
            "budget_comparison": (
                "OpenEvolve iteration count is not equated with independent sample count. "
                "Each condition records its own budget semantics."
            ),
            "evaluator": "experiments/openevolve_sorting_network/evaluator.py",
            "independent_verifier": "experiments/openevolve_sorting_network/independent_verify.py",
            "shared_evidence_rules": "discovery_evidence.publish_terminal_evidence",
        },
        "recorded_fields": [
            "model",
            "model_digest",
            "prompt_sha256",
            "inference_options",
            "budget",
            "model_calls",
            "token_usage_where_available",
            "evaluation_attempts",
            "elapsed_s",
            "dispositions",
        ],
        "non_claims": [
            "A single diagnostic comparison does not establish evolutionary advantage.",
            "Unsuccessful searches remain scientifically acceptable evidence.",
        ],
        "references": reference_conditions(),
    }


def _wait_run(get_fn, run_id: str, timeout_s: float = 600) -> dict[str, Any]:
    deadline = time.time() + timeout_s
    last = None
    while time.time() < deadline:
        last = get_fn(run_id)
        if last and last.get("status") not in ("running", "queued"):
            return last
        time.sleep(2)
    raise TimeoutError("run did not finish: " + run_id)


def run_live_comparison(
    *,
    model: str = "qwen2.5-coder:7b",
    llm_samples: int = 2,
    oe_iterations: int = 1,
) -> dict[str, Any]:
    """Execute a small live comparison; does not claim evolutionary advantage."""
    from evostrategy.studio import comparative_llm_sample as llm
    from evostrategy.studio import scalar_openevolve as oe

    started = datetime.now(timezone.utc).isoformat()
    t0 = time.perf_counter()
    refs = reference_conditions()

    llm_started = llm.start_run(samples=llm_samples, model=model)
    llm_run = _wait_run(llm.get_run, llm_started["run_id"])

    oe_started = oe.start_run(benchmark="sorting", iterations=oe_iterations, model=model)
    oe_run = _wait_run(oe.get_run, oe_started["run_id"])

    def _run_condition_block(condition_id: str, label: str, evolutionary: bool, run: dict[str, Any]) -> dict[str, Any]:
        metrics = run.get("metrics") if isinstance(run.get("metrics"), dict) else {}
        discovery = run.get("discovery") if isinstance(run.get("discovery"), dict) else {}
        dispositions = discovery.get("dispositions") if isinstance(discovery.get("dispositions"), dict) else None
        review = run.get("independent_review") if isinstance(run.get("independent_review"), dict) else {}
        comparators = metrics.get("comparators")
        if comparators is None and isinstance(review.get("comparators"), (int, float)):
            comparators = review.get("comparators")
        model_calls = review.get("model_calls") if isinstance(review.get("model_calls"), list) else None
        extras = run.get("extras") if isinstance(run.get("extras"), dict) else {}
        if model_calls is None and isinstance(extras.get("model_calls"), list):
            model_calls = extras["model_calls"]
        return {
            "condition_id": condition_id,
            "label": label,
            "evolutionary_search": evolutionary,
            "run_id": run.get("run_id"),
            "status": run.get("status"),
            "comparators": comparators,
            "metrics": metrics,
            "dispositions": dispositions,
            "seal_identity": discovery.get("seal_identity"),
            "model_calls": model_calls,
            "error": run.get("error"),
        }

    elapsed = time.perf_counter() - t0
    package = {
        "experiment_id": EXPERIMENT_SORTING,
        "kind": "sorting_comparative_snapshot",
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": elapsed,
        "model": model,
        "model_digest": evidence.probe_model_digest(model),
        "budgets": {
            CONDITION_LLM_SAMPLE: {
                "samples": llm_samples,
                "semantics": "independent_sample_count_not_openevolve_iterations",
            },
            CONDITION_EVOLUTIONARY: {
                "iterations": oe_iterations,
                "semantics": "native_openevolve_iterations",
            },
        },
        "conditions": {
            **refs,
            CONDITION_LLM_SAMPLE: _run_condition_block(
                CONDITION_LLM_SAMPLE, "Independent LLM sampling", False, llm_run
            ),
            CONDITION_EVOLUTIONARY: _run_condition_block(
                CONDITION_EVOLUTIONARY, "Native OpenEvolve", True, oe_run
            ),
        },
        "scientific_assessment": {
            "evolutionary_advantage_claimed": False,
            "note": (
                "Diagnostic comparison only. Acceptance requires sealed improvement "
                "over seed under complete evidence; this package does not assert that."
            ),
        },
        "methodology": methodology(),
    }

    REVIEW_ROOT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = REVIEW_ROOT / f"sorting-comparison-{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "COMPARISON.json").write_text(
        json.dumps(package, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (out / "README.md").write_text(
        f"""# Sorting comparative snapshot

Experiment: `{EXPERIMENT_SORTING}`

| Condition | Result |
|-----------|--------|
| Seed | {refs[CONDITION_SEED_REFERENCE]['comparators']} CE |
| Known reference | {refs[CONDITION_KNOWN_REFERENCE]['comparators']} CE |
| LLM sample run | `{llm_run.get('run_id')}` · {llm_run.get('status')} |
| OpenEvolve run | `{oe_run.get('run_id')}` · {oe_run.get('status')} |

**No evolutionary advantage is claimed from this diagnostic comparison.**
""",
        encoding="utf-8",
    )
    package["export_path"] = str(out.relative_to(ROOT))
    return package


def latest_comparison() -> dict[str, Any] | None:
    if not REVIEW_ROOT.is_dir():
        return None
    dirs = sorted(
        (p for p in REVIEW_ROOT.iterdir() if p.is_dir() and p.name.startswith("sorting-comparison-")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not dirs:
        return None
    path = dirs[0] / "COMPARISON.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
