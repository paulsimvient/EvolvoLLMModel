"""Authoritative discovery domain contracts (backend).

Frontend mirrors these identifiers in ``frontend/src/lab/discoveryContracts.ts``.
No database or application framework is introduced.
"""
from __future__ import annotations

from typing import Any

# --- Experiment definition vs condition vs run ---------------------------------

EXPERIMENT_SORTING = "sorting_network_compactness_v1"
EXPERIMENT_SCALAR = "scalar_expression_control_v1"

CONDITION_SEED_REFERENCE = "seed_reference"
CONDITION_KNOWN_REFERENCE = "known_reference_19"
CONDITION_LLM_SAMPLE = "llm_sample"
CONDITION_EVOLUTIONARY = "evolutionary"

# Runnable launch conditions (references are not launched as jobs).
RUNNABLE_CONDITIONS = frozenset({CONDITION_EVOLUTIONARY, CONDITION_LLM_SAMPLE})
REFERENCE_CONDITIONS = frozenset({CONDITION_SEED_REFERENCE, CONDITION_KNOWN_REFERENCE})
CONDITIONS = RUNNABLE_CONDITIONS | REFERENCE_CONDITIONS

BENCHMARK_SORTING = "sorting"
BENCHMARK_SCALAR = "scalar"
BENCHMARKS = frozenset({BENCHMARK_SORTING, BENCHMARK_SCALAR})

PREFIX_SORT_OE = "sort-oe-"
PREFIX_SORT_LLM = "sort-llm-"
PREFIX_SCALAR_OE = "scalar-oe-"

LINEAGE_EVOLUTIONARY = "evolutionary_ancestry"
LINEAGE_INDEPENDENT = "independent_proposal"
LINEAGE_REFERENCE = "reference_construction"

DISPOSITION_FIELDS = (
    "execution_status",
    "computational_correctness",
    "evidence_completeness",
    "evidence_verification_status",
    "recorded_improvement",
    "scientific_acceptance",
)

SELECTION_KEYS = (
    "experiment_id",
    "benchmark_id",
    "condition",
    "run_id",
    "candidate_id",
    "evaluation_id",
    "observation_index",
    "evidence_seal_id",
)

EXPERIMENT_DEFINITIONS: dict[str, dict[str, Any]] = {
    EXPERIMENT_SORTING: {
        "experiment_id": EXPERIMENT_SORTING,
        "benchmark_id": BENCHMARK_SORTING,
        "title": "Eight-wire sorting-network compactness",
        "objective": (
            "Discover shorter exhaustively correct comparator networks. "
            "Fitness requires 256/256 binary correctness before compactness credit."
        ),
        "conditions": [
            {
                "condition_id": CONDITION_SEED_REFERENCE,
                "label": "Original seed (28-CE insertion)",
                "engine": "fixed_reference",
                "evolutionary_search": False,
                "runnable": False,
            },
            {
                "condition_id": CONDITION_KNOWN_REFERENCE,
                "label": "Known 19-CE Batcher reference",
                "engine": "literature_construction",
                "evolutionary_search": False,
                "runnable": False,
            },
            {
                "condition_id": CONDITION_LLM_SAMPLE,
                "label": "Independent LLM sampling",
                "engine": "ollama_chat_sample",
                "evolutionary_search": False,
                "runnable": True,
            },
            {
                "condition_id": CONDITION_EVOLUTIONARY,
                "label": "Native OpenEvolve",
                "engine": "openevolve",
                "evolutionary_search": True,
                "runnable": True,
            },
        ],
        "note": (
            "OpenEvolve iteration count is not equated with independent sample count. "
            "References are not evolutionary discoveries."
        ),
    },
    EXPERIMENT_SCALAR: {
        "experiment_id": EXPERIMENT_SCALAR,
        "benchmark_id": BENCHMARK_SCALAR,
        "title": "Scalar expression positive control",
        "objective": "Integration control for bounded OpenEvolve wiring.",
        "conditions": [
            {
                "condition_id": CONDITION_EVOLUTIONARY,
                "label": "Native OpenEvolve",
                "engine": "openevolve",
                "evolutionary_search": True,
                "runnable": True,
            },
        ],
        "note": "Not a comparative sorting study.",
    },
}


def content_id(source_sha256: str) -> str:
    """Content-addressed computational source identity."""
    return "content:" + source_sha256


def evaluation_id(*, kind: str, identity: str) -> str:
    """Per-invocation evaluation identity (distinct from content and native IDs)."""
    if kind == "attempt":
        return "evaluation:attempt:" + identity
    if kind == "native":
        return "evaluation:native:" + identity
    if kind == "reference":
        return "evaluation:reference:" + identity
    raise ValueError("unknown evaluation kind")


def native_program_id(native_id: str | None) -> str | None:
    if not isinstance(native_id, str) or not native_id:
        return None
    return "native:" + native_id


def condition_for_run_id(run_id: str) -> str | None:
    if run_id.startswith(PREFIX_SORT_LLM):
        return CONDITION_LLM_SAMPLE
    if run_id.startswith(PREFIX_SORT_OE) or run_id.startswith(PREFIX_SCALAR_OE):
        return CONDITION_EVOLUTIONARY
    return None


def benchmark_for_run_id(run_id: str) -> str | None:
    if run_id.startswith(PREFIX_SORT_OE) or run_id.startswith(PREFIX_SORT_LLM):
        return BENCHMARK_SORTING
    if run_id.startswith(PREFIX_SCALAR_OE):
        return BENCHMARK_SCALAR
    return None


def experiment_for_benchmark(benchmark_id: str) -> str | None:
    if benchmark_id == BENCHMARK_SORTING:
        return EXPERIMENT_SORTING
    if benchmark_id == BENCHMARK_SCALAR:
        return EXPERIMENT_SCALAR
    return None


def lineage_kind_for_condition(condition: str | None) -> str:
    if condition == CONDITION_EVOLUTIONARY:
        return LINEAGE_EVOLUTIONARY
    if condition in REFERENCE_CONDITIONS:
        return LINEAGE_REFERENCE
    return LINEAGE_INDEPENDENT


def validate_selection(selection: dict[str, Any]) -> dict[str, Any]:
    """Validate and normalize a workspace selection payload."""
    if not isinstance(selection, dict):
        raise ValueError("selection must be an object")
    out: dict[str, Any] = {}
    for key in SELECTION_KEYS:
        value = selection.get(key)
        if value is None or value == "":
            out[key] = None
            continue
        if not isinstance(value, (str, int)):
            raise ValueError("invalid selection field: " + key)
        if key == "observation_index":
            if type(value) is not int or value < 0:
                raise ValueError("observation_index must be a non-negative int")
            out[key] = value
        else:
            text = str(value)
            if len(text) > 256:
                raise ValueError("selection field too long: " + key)
            out[key] = text
    if out.get("benchmark_id") and out["benchmark_id"] not in BENCHMARKS:
        raise ValueError("unknown benchmark_id")
    if out.get("condition") and out["condition"] not in CONDITIONS:
        raise ValueError("unknown condition")
    if out.get("experiment_id") and out["experiment_id"] not in EXPERIMENT_DEFINITIONS:
        raise ValueError("unknown experiment_id")
    return out


def catalog() -> dict[str, Any]:
    return {
        "experiments": list(EXPERIMENT_DEFINITIONS.values()),
        "runnable_conditions": sorted(RUNNABLE_CONDITIONS),
        "reference_conditions": sorted(REFERENCE_CONDITIONS),
        "identity_kinds": {
            "content_id": "content:<source_sha256>",
            "native_program_id": "native:<native_id>",
            "evaluation_id": "evaluation:(attempt|native|reference):<id>",
        },
        "disposition_fields": list(DISPOSITION_FIELDS),
        "selection_keys": list(SELECTION_KEYS),
    }
