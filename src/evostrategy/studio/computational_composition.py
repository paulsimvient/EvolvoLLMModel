"""P3 methodology: composition, novelty, generalization and comparative evidence."""
from __future__ import annotations

import importlib.util
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evostrategy.studio import computational_knowledge as knowledge
from evostrategy.studio import discovery_evidence as evidence
from evostrategy.studio.discovery_contracts import (
    CONDITION_EVOLUTIONARY,
    CONDITION_KNOWN_RLE_REFERENCE,
    CONDITION_LLM_SAMPLE,
    CONDITION_SEED_REFERENCE,
    EXPERIMENT_COMPOSITION,
)
from evostrategy.studio.paths import ROOT

CX_BENCH = ROOT / "experiments" / "openevolve_computational_composition"
REVIEW_ROOT = ROOT / "artifacts" / "review"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def methodology() -> dict[str, Any]:
    runtime = _load("cx_rt_method", CX_BENCH / "transform_runtime.py")
    refs = _load("cx_refs_method", CX_BENCH / "reference_transforms.py").reference_bundle()
    return {
        "experiment_id": EXPERIMENT_COMPOSITION,
        "computational_contracts": runtime.TRANSFORM_CONTRACTS,
        "novelty_kinds": [
            "syntactic_novelty",
            "structural_novelty",
            "behavioral_difference",
        ],
        "partitions": {
            "development": "fitness / search only",
            "assessment": "post-run generalization only; never fitness",
        },
        "overhead_accounting": [
            "frame_header_3",
            "nibble_length_prefix_2",
            "encoded_bytes includes all headers",
        ],
        "conditions": [
            CONDITION_SEED_REFERENCE,
            CONDITION_KNOWN_RLE_REFERENCE,
            CONDITION_LLM_SAMPLE,
            CONDITION_EVOLUTIONARY,
        ],
        "reference_analyses": refs.get("analyses"),
        "non_claims": [
            "Syntactic novelty or identity-padded rearrangement is not computational benefit.",
            "A single diagnostic comparison does not establish evolutionary advantage.",
            "Assessment generalization is synthetic-fixture evidence only.",
        ],
        "knowledge_reuse": (
            "Validated typed composition references are persisted in the P2 knowledge "
            "catalog and may be selected as comparison baselines in subsequent research."
        ),
    }


def _wait(get_fn, run_id: str, timeout_s: float = 600) -> dict[str, Any]:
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
    from evostrategy.studio import comparative_composition_sample as llm
    from evostrategy.studio import scalar_openevolve as oe

    started = datetime.now(timezone.utc).isoformat()
    t0 = time.perf_counter()
    refs = _load("cx_refs_live", CX_BENCH / "reference_transforms.py")
    analysis = _load("cx_analysis_live", CX_BENCH / "composition_analysis.py")
    evaluator = _load("cx_eval_live", CX_BENCH / "evaluator.py")
    knowledge.seed_reference_knowledge()

    llm_started = llm.start_run(samples=llm_samples, model=model)
    llm_run = _wait(llm.get_run, llm_started["run_id"])
    oe_started = oe.start_run(benchmark="composition", iterations=oe_iterations, model=model)
    oe_run = _wait(oe.get_run, oe_started["run_id"])

    identity = refs.IDENTITY_SOURCE
    rle = refs.RLE_SOURCE
    padded = refs.RLE_PADDED_SOURCE
    delta_rle = refs.DELTA_RLE_SOURCE

    def _block(label: str, source: str, *, evolutionary: bool, run: dict | None = None) -> dict[str, Any]:
        inspected = evaluator.inspect_source(source, validation=True)
        vs_rle = analysis.analyze_pair(source, rle)
        vs_identity = analysis.analyze_pair(source, identity)
        return {
            "label": label,
            "evolutionary_search": evolutionary,
            "run_id": (run or {}).get("run_id"),
            "status": (run or {}).get("status"),
            "metrics_development": inspected.get("metrics"),
            "validation": inspected.get("validation"),
            "structural_fingerprint": inspected.get("structural_fingerprint"),
            "simplified_fingerprint": inspected.get("simplified_fingerprint"),
            "vs_rle": vs_rle,
            "vs_identity": vs_identity,
            "meaningful_vs_rle": bool(vs_rle.get("meaningful_computational_benefit_candidate")),
            "redundant_vs_rle": bool(vs_rle.get("redundant_rearrangement")),
            "knowledge_artifact_id": ((run or {}).get("discovery") or {}).get("knowledge_artifact_id"),
            "dispositions": ((run or {}).get("discovery") or {}).get("dispositions"),
            "error": (run or {}).get("error"),
        }

    package = {
        "experiment_id": EXPERIMENT_COMPOSITION,
        "kind": "composition_generalization_snapshot",
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "elapsed_s": time.perf_counter() - t0,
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
            CONDITION_SEED_REFERENCE: _block("Identity seed", identity, evolutionary=False),
            "known_rle": _block("Known RLE", rle, evolutionary=False),
            "known_rle_padded": _block(
                "RLE with identity padding (redundant rearrangement)", padded, evolutionary=False
            ),
            "known_delta_rle": _block("Delta then RLE composition", delta_rle, evolutionary=False),
            CONDITION_LLM_SAMPLE: _block(
                "Independent LLM sampling",
                llm_run.get("best_source") or identity,
                evolutionary=False,
                run=llm_run,
            ),
            CONDITION_EVOLUTIONARY: _block(
                "Native OpenEvolve",
                oe_run.get("best_source") or identity,
                evolutionary=True,
                run=oe_run,
            ),
        },
        "reference_contrast": {
            "padded_vs_rle": analysis.analyze_pair(padded, rle),
            "delta_rle_vs_rle": analysis.analyze_pair(delta_rle, rle),
            "interpretation": (
                "Identity-padded RLE is experimentally equivalent to RLE (redundant rearrangement). "
                "Delta∘RLE is structurally distinct; any efficiency claim requires exact reconstruction "
                "and measured ratios on development and assessment partitions."
            ),
        },
        "knowledge_catalog": knowledge.catalog(),
        "scientific_assessment": {
            "evolutionary_advantage_claimed": False,
            "note": (
                "Diagnostic comparison only. Meaningful compositional benefit is distinguished from "
                "redundant rearrangement. No scientific acceptance is inferred from persistence alone."
            ),
        },
        "methodology": methodology(),
    }

    REVIEW_ROOT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = REVIEW_ROOT / f"composition-comparison-{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    (out / "COMPARISON.json").write_text(
        json.dumps(package, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    padded_analysis = package["reference_contrast"]["padded_vs_rle"]
    delta_analysis = package["reference_contrast"]["delta_rle_vs_rle"]
    (out / "README.md").write_text(
        f"""# Composition / generalization snapshot

Experiment: `{EXPERIMENT_COMPOSITION}`

| Condition | Notes |
|-----------|-------|
| Identity seed | Baseline |
| Known RLE | Reference transform |
| RLE + identity padding | Redundant rearrangement: `{padded_analysis.get('redundant_rearrangement')}` |
| Delta∘RLE | Structural novelty vs RLE: `{delta_analysis.get('simplified_structural_novelty')}` |
| LLM sample | `{llm_run.get('run_id')}` · {llm_run.get('status')} |
| OpenEvolve | `{oe_run.get('run_id')}` · {oe_run.get('status')} |

**No evolutionary advantage claimed. Syntactic novelty ≠ computational benefit.**
""",
        encoding="utf-8",
    )
    package["export_path"] = str(out.relative_to(ROOT))
    return package


def latest_comparison() -> dict[str, Any] | None:
    if not REVIEW_ROOT.is_dir():
        return None
    dirs = sorted(
        (p for p in REVIEW_ROOT.iterdir() if p.is_dir() and p.name.startswith("composition-comparison-")),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if not dirs:
        return None
    path = dirs[0] / "COMPARISON.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
