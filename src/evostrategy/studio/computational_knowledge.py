"""Persistent computational knowledge catalog.

Stores content-addressed computational artifacts independently of discovery runs,
reusing ``evidence_integrity`` exclusive publication. No database is introduced.
"""
from __future__ import annotations

import importlib.util
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from evostrategy.studio import evidence_integrity as integrity
from evostrategy.studio.discovery_contracts import (
    ARTIFACT_KIND_LOSSLESS_CODEC,
    ARTIFACT_KIND_SCALAR_EXPRESSION,
    ARTIFACT_KIND_SORTING_NETWORK,
    ARTIFACT_KIND_TYPED_COMPOSITION,
    BENCHMARK_COMPOSITION,
    BENCHMARK_COMPRESSION,
    BENCHMARK_SCALAR,
    BENCHMARK_SORTING,
    EXPERIMENT_COMPOSITION,
    EXPERIMENT_COMPRESSION,
    KNOWLEDGE_SCHEMA,
    KNOWLEDGE_STATUS_ACCEPTED,
    KNOWLEDGE_STATUS_EVOLUTIONARY,
    KNOWLEDGE_STATUS_PROPOSED,
    KNOWLEDGE_STATUS_REFERENCE,
    KNOWLEDGE_STATUS_VERIFIED,
    KNOWLEDGE_STATUSES,
    content_id,
    evaluation_id,
    knowledge_artifact_identity,
)
from evostrategy.studio.paths import ROOT

KNOWLEDGE_ROOT = ROOT / "artifacts" / "studio" / "computational-knowledge"
COMP_BENCH = ROOT / "experiments" / "openevolve_lossless_compression"
CX_BENCH = ROOT / "experiments" / "openevolve_computational_composition"


def _load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise FileNotFoundError(path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ensure_root() -> Path:
    KNOWLEDGE_ROOT.mkdir(parents=True, exist_ok=True)
    return KNOWLEDGE_ROOT


def _sha(source: str) -> str:
    import hashlib

    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def _structural_characteristics(source: str, artifact_kind: str) -> dict[str, Any]:
    chars: dict[str, Any] = {
        "source_bytes": len(source.encode("utf-8")),
        "line_count": source.count("\n") + (0 if source.endswith("\n") or not source else 1),
        "artifact_kind": artifact_kind,
    }
    if artifact_kind == ARTIFACT_KIND_LOSSLESS_CODEC:
        try:
            runtime = _load_module(COMP_BENCH / "codec_runtime.py", "ck_codec_runtime")
            spec = runtime.parse_codec_source(source)
            chars["codec_pipeline"] = spec.get("pipeline")
            chars["codec_ops"] = [step.get("op") for step in spec.get("pipeline") or []]
        except (OSError, ValueError, TypeError, SyntaxError) as exc:
            chars["parse_error"] = str(exc)
    if artifact_kind == ARTIFACT_KIND_TYPED_COMPOSITION:
        try:
            runtime = _load_module(CX_BENCH / "transform_runtime.py", "ck_transform_runtime")
            spec = runtime.parse_transform_source(source)
            chars["composition"] = [
                {"transform": s.get("transform"), "params": s.get("params")}
                for s in spec.get("composition") or []
            ]
            chars["structural_fingerprint"] = runtime.structural_fingerprint(spec)
            chars["simplified_fingerprint"] = runtime.structural_fingerprint(
                runtime.simplify_redundant(spec)
            )
        except (OSError, ValueError, TypeError, SyntaxError) as exc:
            chars["parse_error"] = str(exc)
    return chars


def classify_status(
    *,
    evolutionary_search: bool,
    independent_verified: bool,
    scientifically_accepted: bool,
    is_reference: bool,
) -> str:
    if scientifically_accepted:
        return KNOWLEDGE_STATUS_ACCEPTED
    if is_reference:
        return KNOWLEDGE_STATUS_REFERENCE
    if independent_verified:
        return KNOWLEDGE_STATUS_VERIFIED
    if evolutionary_search:
        return KNOWLEDGE_STATUS_EVOLUTIONARY
    return KNOWLEDGE_STATUS_PROPOSED


def build_record(
    *,
    source: str,
    artifact_kind: str,
    experiment_id: str,
    benchmark_id: str,
    scientific_status: str,
    computational_contract: dict[str, Any],
    validation_evidence: dict[str, Any] | None = None,
    provenance: dict[str, Any] | None = None,
    scientific_limitations: list[str] | None = None,
    evaluation_ref: str | None = None,
    run_id: str | None = None,
    evolutionary_search: bool = False,
) -> dict[str, Any]:
    if scientific_status not in KNOWLEDGE_STATUSES:
        raise ValueError("unknown scientific status")
    digest = _sha(source)
    identity = knowledge_artifact_identity(digest)
    now = datetime.now(timezone.utc).isoformat()
    return {
        "evidence_schema": KNOWLEDGE_SCHEMA,
        "knowledge_artifact_id": identity,
        "content_id": content_id(digest),
        "source_sha256": digest,
        "source": source,
        "artifact_kind": artifact_kind,
        "experiment_id": experiment_id,
        "benchmark_id": benchmark_id,
        "scientific_status": scientific_status,
        "evolutionary_search": evolutionary_search,
        "computational_contract": computational_contract,
        "structural_characteristics": _structural_characteristics(source, artifact_kind),
        "validation_evidence": validation_evidence or {},
        "provenance": {
            **(provenance or {}),
            "recorded_at": now,
            "run_id": run_id,
            "evaluation_id": evaluation_ref,
        },
        "scientific_limitations": scientific_limitations
        or [
            "Persistence establishes integrity of recorded bytes, not authenticity of discovery trajectory.",
            "Scientific acceptance is never inferred from storage alone.",
        ],
    }


def persist(record: dict[str, Any], *, replace: bool = False) -> dict[str, Any]:
    """Exclusive content-addressed publication via evidence_integrity."""
    ensure_root()
    identity = record["knowledge_artifact_id"]
    existing = integrity.read_record(KNOWLEDGE_ROOT, identity, "knowledge_artifact_id")
    if existing is not None and not replace:
        return existing
    sealed = integrity.atomic_record(KNOWLEDGE_ROOT, identity, record, replace=replace)
    return sealed


def get_artifact(knowledge_artifact_id: str) -> dict[str, Any] | None:
    ensure_root()
    try:
        return integrity.read_record(KNOWLEDGE_ROOT, knowledge_artifact_id, "knowledge_artifact_id")
    except integrity.ArtifactError:
        return None


def list_artifacts(*, experiment_id: str | None = None, status: str | None = None) -> list[dict[str, Any]]:
    ensure_root()
    items = []
    for path in sorted(KNOWLEDGE_ROOT.glob("ck-*.json")):
        identity = path.stem
        try:
            record = integrity.read_record(KNOWLEDGE_ROOT, identity, "knowledge_artifact_id")
        except integrity.ArtifactError:
            continue
        if record is None:
            continue
        if experiment_id and record.get("experiment_id") != experiment_id:
            continue
        if status and record.get("scientific_status") != status:
            continue
        items.append({
            "knowledge_artifact_id": record["knowledge_artifact_id"],
            "content_id": record.get("content_id"),
            "artifact_kind": record.get("artifact_kind"),
            "experiment_id": record.get("experiment_id"),
            "benchmark_id": record.get("benchmark_id"),
            "scientific_status": record.get("scientific_status"),
            "evolutionary_search": record.get("evolutionary_search"),
            "source_sha256": record.get("source_sha256"),
            "validation_evidence": record.get("validation_evidence"),
            "structural_characteristics": record.get("structural_characteristics"),
            "scientific_limitations": record.get("scientific_limitations"),
            "content_sha256": record.get("content_sha256"),
        })
    return items


def catalog() -> dict[str, Any]:
    items = list_artifacts()
    by_status: dict[str, int] = {s: 0 for s in sorted(KNOWLEDGE_STATUSES)}
    for item in items:
        status = item.get("scientific_status")
        if status in by_status:
            by_status[status] += 1
    try:
        root_display = str(KNOWLEDGE_ROOT.relative_to(ROOT))
    except ValueError:
        root_display = str(KNOWLEDGE_ROOT)
    return {
        "kind": "computational_knowledge_catalog",
        "root": root_display,
        "schema": KNOWLEDGE_SCHEMA,
        "counts_by_status": by_status,
        "items": items,
        "authority": "evidence_integrity_content_addressed",
        "note": "Artifacts persist independently of discovery runs; acceptance is disposition-gated.",
    }


def seed_reference_knowledge() -> list[dict[str, Any]]:
    """Register fixed reference artifacts for compression and composition experiments."""
    published = []

    initial = (COMP_BENCH / "initial_program.py").read_text(encoding="utf-8")
    ref_mod = _load_module(COMP_BENCH / "reference_codec.py", "ck_reference_codec")
    indep = _load_module(COMP_BENCH / "independent_verify.py", "ck_independent_verify")
    evaluator = _load_module(COMP_BENCH / "evaluator.py", "ck_evaluator")

    seed_inspect = evaluator.inspect_source(initial, validation=True)
    seed_indep = indep.verify_source(initial)
    seed = build_record(
        source=initial,
        artifact_kind=ARTIFACT_KIND_LOSSLESS_CODEC,
        experiment_id=EXPERIMENT_COMPRESSION,
        benchmark_id=BENCHMARK_COMPRESSION,
        scientific_status=KNOWLEDGE_STATUS_REFERENCE,
        computational_contract={
            "interface": "def codec(): return {version, pipeline}",
            "allowed_ops": ["identity", "rle", "nibble_pack"],
            "exact_reconstruction_required": True,
        },
        validation_evidence={
            "evaluator": seed_inspect.get("validation"),
            "independent_verification": seed_indep,
            "agreement": (
                "matched"
                if bool(seed_inspect["metrics"].get("exact_reconstruction"))
                == bool(seed_indep.get("exact_reconstruction"))
                else "mismatch"
            ),
        },
        provenance={"origin": "experiment_seed", "label": "identity_seed_codec"},
        scientific_limitations=[
            "Identity codec is a baseline, not an efficiency claim.",
            "Synthetic fixtures only.",
        ],
        evaluation_ref=evaluation_id(kind="reference", identity="compression_seed"),
        evolutionary_search=False,
    )
    published.append(persist(seed))

    ref = ref_mod.reference_record()
    ref_inspect = evaluator.inspect_source(ref["source"], validation=True)
    rle = build_record(
        source=ref["source"],
        artifact_kind=ARTIFACT_KIND_LOSSLESS_CODEC,
        experiment_id=EXPERIMENT_COMPRESSION,
        benchmark_id=BENCHMARK_COMPRESSION,
        scientific_status=KNOWLEDGE_STATUS_REFERENCE,
        computational_contract={
            "interface": "def codec(): return {version, pipeline}",
            "allowed_ops": ["identity", "rle", "nibble_pack"],
            "exact_reconstruction_required": True,
            "construction": ref.get("construction"),
        },
        validation_evidence={
            "evaluator": ref_inspect.get("validation"),
            "independent_verification": ref.get("verification"),
            "agreement": (
                "matched"
                if bool(ref_inspect["metrics"].get("exact_reconstruction"))
                == bool((ref.get("verification") or {}).get("exact_reconstruction"))
                else "mismatch"
            ),
        },
        provenance={
            "origin": "hand_authored_reference",
            "reference_id": ref.get("reference_id"),
            "evolutionary_discovery": False,
        },
        scientific_limitations=[
            "Hand-authored RLE reference is not an evolutionary discovery.",
            "Efficiency is fixture-specific; not a universal compressor claim.",
        ],
        evaluation_ref=evaluation_id(kind="reference", identity=ref["reference_id"]),
        evolutionary_search=False,
    )
    published.append(persist(rle))

    # P3 typed composition references (reusable validated artifacts).
    cx_refs = _load_module(CX_BENCH / "reference_transforms.py", "ck_cx_refs")
    cx_eval = _load_module(CX_BENCH / "evaluator.py", "ck_cx_eval")
    cx_indep = _load_module(CX_BENCH / "independent_verify.py", "ck_cx_indep")
    for name, source in cx_refs.REFERENCES.items():
        inspected = cx_eval.inspect_source(source, validation=True)
        verified = cx_indep.verify_source(source)
        published.append(persist(build_record(
            source=source,
            artifact_kind=ARTIFACT_KIND_TYPED_COMPOSITION,
            experiment_id=EXPERIMENT_COMPOSITION,
            benchmark_id=BENCHMARK_COMPOSITION,
            scientific_status=KNOWLEDGE_STATUS_REFERENCE,
            computational_contract={
                "interface": "def transform(): return {version:2, composition:[...]}",
                "allowed_transforms": list(
                    _load_module(CX_BENCH / "transform_runtime.py", "ck_cx_rt").TRANSFORM_CONTRACTS
                ),
                "exact_reconstruction_required": True,
                "typed_composition": True,
            },
            validation_evidence={
                "evaluator": inspected.get("validation"),
                "independent_verification": verified,
                "structural_fingerprint": inspected.get("structural_fingerprint"),
                "agreement": (
                    "matched"
                    if bool(inspected["metrics"].get("exact_reconstruction"))
                    == bool(verified.get("exact_reconstruction"))
                    else "mismatch"
                ),
            },
            provenance={
                "origin": "hand_authored_reference",
                "reference_id": "composition_" + name + "_v1",
                "evolutionary_discovery": False,
                "reusable_in_subsequent_research": True,
            },
            scientific_limitations=[
                "Hand-authored composition reference is not an evolutionary discovery.",
                "Development/assessment partitions are synthetic; not a universal claim.",
                "Syntactic rearrangement without behavioral change is not computational benefit.",
            ],
            evaluation_ref=evaluation_id(kind="reference", identity="composition_" + name),
            evolutionary_search=False,
        )))
    return published


def ingest_from_run(
    *,
    source: str,
    benchmark_id: str,
    experiment_id: str,
    run_id: str | None,
    evolutionary_search: bool,
    evaluation_ref: str | None,
    metrics: dict[str, Any] | None,
    independent_review: dict[str, Any] | None,
    dispositions: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Persist a proposed/evolved/verified artifact from a discovery evaluation."""
    if benchmark_id == BENCHMARK_COMPRESSION:
        kind = ARTIFACT_KIND_LOSSLESS_CODEC
        contract = {
            "interface": "def codec(): return {version, pipeline}",
            "allowed_ops": ["identity", "rle", "nibble_pack"],
            "exact_reconstruction_required": True,
        }
        indep = _load_module(COMP_BENCH / "independent_verify.py", "ck_independent_verify_ingest")
        independent = indep.verify_source(source)
        evaluator = _load_module(COMP_BENCH / "evaluator.py", "ck_evaluator_ingest")
        inspected = evaluator.inspect_source(source, validation=True)
        exact = bool(inspected["metrics"].get("exact_reconstruction") == 1.0)
        indep_ok = bool(independent.get("exact_reconstruction"))
        accepted = (dispositions or {}).get("scientific_acceptance") == "accepted"
        status = classify_status(
            evolutionary_search=evolutionary_search,
            independent_verified=exact and indep_ok,
            scientifically_accepted=bool(accepted and exact and indep_ok),
            is_reference=False,
        )
        validation = {
            "evaluator_metrics": metrics or inspected.get("metrics"),
            "evaluator_validation": inspected.get("validation"),
            "independent_verification": independent,
            "dispositions": dispositions,
            "agreement": "matched" if exact == indep_ok else "mismatch",
        }
    elif benchmark_id == BENCHMARK_COMPOSITION:
        kind = ARTIFACT_KIND_TYPED_COMPOSITION
        contract = {
            "interface": "def transform(): return {version:2, composition:[...]}",
            "allowed_transforms": ["identity", "delta", "rle", "nibble_pack", "xor_const", "frame"],
            "exact_reconstruction_required": True,
            "typed_composition": True,
            "assessment_partition_excluded_from_fitness": True,
        }
        indep = _load_module(CX_BENCH / "independent_verify.py", "ck_cx_indep_ingest")
        independent = indep.verify_source(source)
        evaluator = _load_module(CX_BENCH / "evaluator.py", "ck_cx_eval_ingest")
        inspected = evaluator.inspect_source(source, validation=True)
        exact = bool(inspected["metrics"].get("exact_reconstruction") == 1.0)
        indep_ok = bool(independent.get("exact_reconstruction"))
        accepted = (dispositions or {}).get("scientific_acceptance") == "accepted"
        status = classify_status(
            evolutionary_search=evolutionary_search,
            independent_verified=exact and indep_ok,
            scientifically_accepted=bool(accepted and exact and indep_ok),
            is_reference=False,
        )
        validation = {
            "evaluator_metrics": metrics or inspected.get("metrics"),
            "evaluator_validation": inspected.get("validation"),
            "assessment": inspected.get("assessment"),
            "independent_verification": independent,
            "structural_fingerprint": inspected.get("structural_fingerprint"),
            "simplified_fingerprint": inspected.get("simplified_fingerprint"),
            "dispositions": dispositions,
            "agreement": "matched" if exact == indep_ok else "mismatch",
            "generalizes_exact": bool(independent.get("generalizes_exact")),
        }
    elif benchmark_id == BENCHMARK_SORTING:
        kind = ARTIFACT_KIND_SORTING_NETWORK
        contract = {"interface": "def sort_network(): return comparators", "exact_sort_required": True}
        status = classify_status(
            evolutionary_search=evolutionary_search,
            independent_verified=False,
            scientifically_accepted=(dispositions or {}).get("scientific_acceptance") == "accepted",
            is_reference=False,
        )
        validation = {"evaluator_metrics": metrics, "independent_review": independent_review, "dispositions": dispositions}
    elif benchmark_id == BENCHMARK_SCALAR:
        kind = ARTIFACT_KIND_SCALAR_EXPRESSION
        contract = {"interface": "def predict(x): return expression", "bounded_arithmetic": True}
        status = classify_status(
            evolutionary_search=evolutionary_search,
            independent_verified=False,
            scientifically_accepted=False,
            is_reference=False,
        )
        validation = {"evaluator_metrics": metrics, "independent_review": independent_review}
    else:
        raise ValueError("unsupported benchmark for knowledge ingest")

    record = build_record(
        source=source,
        artifact_kind=kind,
        experiment_id=experiment_id,
        benchmark_id=benchmark_id,
        scientific_status=status,
        computational_contract=contract,
        validation_evidence=validation,
        provenance={"origin": "discovery_run", "run_id": run_id},
        evaluation_ref=evaluation_ref,
        run_id=run_id,
        evolutionary_search=evolutionary_search,
    )
    return persist(record)
