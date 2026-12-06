"""Authoritative discovery contracts for the unified OpenEvolve research slice."""
from __future__ import annotations

# Experiment conditions. Evolutionary ≠ independent LLM sampling.
CONDITION_EVOLUTIONARY = "evolutionary"
CONDITION_LLM_SAMPLE = "llm_sample"
CONDITIONS = frozenset({CONDITION_EVOLUTIONARY, CONDITION_LLM_SAMPLE})

BENCHMARK_SORTING = "sorting"
BENCHMARK_SCALAR = "scalar"
BENCHMARKS = frozenset({BENCHMARK_SORTING, BENCHMARK_SCALAR})

# Run identity prefixes (authoritative experiment IDs).
PREFIX_SORT_OE = "sort-oe-"
PREFIX_SORT_LLM = "sort-llm-"
PREFIX_SCALAR_OE = "scalar-oe-"

# Perspective-shared selection keys (frontend + API).
SELECTION_KEYS = (
    "protocol",
    "benchmark_id",
    "condition",
    "run_id",
    "candidate_id",
    "observation_index",
)

# Evidence dispositions that must remain distinct.
DISPOSITION_FIELDS = (
    "execution_status",
    "computational_correctness",
    "evidence_completeness",
    "evidence_verification_status",
    "recorded_improvement",
    "scientific_acceptance",
)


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
