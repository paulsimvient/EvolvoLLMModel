"""Increment 3 — Evolution inventory (read-only; does not run the solver)."""
from __future__ import annotations

from typing import Any

from evostrategy.studio.evolution_experiments import (
    OBJECTIVE_FORMULA,
    OBJECTIVE_ID,
    list_recorded_experiments,
)


def inventory() -> dict[str, Any]:
    """List recorded numerical evolution experiments without initiating computation."""
    items = list_recorded_experiments()
    return {
        "workspace": "Evolution",
        "coupled_to_maritime": False,
        "coupled_to_entity_control": False,
        "kind": "numerical_solver_population",
        "not_openevolve_program_lineage": True,
        "objective_id": OBJECTIVE_ID,
        "objective": OBJECTIVE_FORMULA,
        "recorded_experiments": items,
        "execution": {
            "inventory_runs_solver": False,
            "explicit_run_endpoint": "POST /api/evolution/run",
            "note": "Reading this inventory does not start a SciPy calculation.",
        },
        "ui_fields": [
            "candidate_population",
            "generation_timeline",
            "objective_distributions",
            "best_and_median_objective",
            "population_diversity",
            "candidate_characteristics",
            "actual_evaluation_counts",
        ],
    }
