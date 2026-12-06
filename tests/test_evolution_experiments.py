"""Increments 3–5 — recorded SciPy evolution experiment tests."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

from evostrategy.studio.evolution_experiments import (
    OBJECTIVE_FORMULA,
    RECORD_SCHEMA_VERSION,
    compare_experiments,
    list_recorded_experiments,
    load_experiment,
    objective_fn,
    objective_grid,
    run_and_record_scipy_evolution,
)
from evostrategy.studio.evolution_inventory import inventory


class EvolutionExperimentTests(unittest.TestCase):
    def test_inventory_does_not_run_solver(self) -> None:
        before = {i["experiment_id"] for i in list_recorded_experiments() if "experiment_id" in i}
        inv = inventory()
        self.assertFalse(inv["execution"]["inventory_runs_solver"])
        after = {i["experiment_id"] for i in list_recorded_experiments() if "experiment_id" in i}
        self.assertEqual(before, after)

    def test_intermediate_result_records_full_populations(self) -> None:
        rec = run_and_record_scipy_evolution(seed=42, maxiter=10, popsize=12, polish=False)
        self.assertEqual(rec["schema_version"], RECORD_SCHEMA_VERSION)
        self.assertEqual(rec["solver"]["callback_mode"], "intermediate_result")
        self.assertEqual(rec["result"]["value"], -1.5172613749182375)
        self.assertEqual(rec["result"]["nfev"], 264)
        self.assertEqual(rec["generation_count_callback"], 10)
        self.assertEqual(rec["population_snapshot_count"], 10)
        self.assertEqual(rec["candidate_observation_count"], 240)
        self.assertEqual(len(rec["terminal_population"] or []), 24)

        native = [g["native_iteration"] for g in rec["generation_records"]]
        self.assertEqual(native, list(range(1, 11)))
        self.assertGreaterEqual(native[0], 1)  # not unevaluated initial population

        for g in rec["generation_records"]:
            self.assertIsNotNone(g["population"])
            self.assertEqual(len(g["population"]), 24)
            self.assertEqual(g["population_availability"], "copied_from_intermediate_result")
            self.assertIn("intermediate_result", g["observation_provenance"])

        self.assertTrue(rec["array_copy_integrity"]["copies_do_not_share_memory_with_solver"])
        self.assertTrue(
            rec["array_copy_integrity"]["prior_records_unchanged_after_later_iterations"]
        )
        self.assertIsNotNone(rec["terminal_vs_last_callback"])
        self.assertEqual(rec["terminal_vs_last_callback"]["max_abs_coord_diff"], 0.0)

    def test_candidate_objectives_recomputable(self) -> None:
        rec = run_and_record_scipy_evolution(seed=3, maxiter=5, popsize=8, polish=False)
        for g in rec["generation_records"]:
            for c in g["population"] or []:
                v = float(objective_fn(np.array([c["x"], c["y"]], dtype=float)))
                self.assertAlmostEqual(v, c["objective"], places=10)

    def test_recorded_arrays_stable_across_generations(self) -> None:
        rec = run_and_record_scipy_evolution(seed=7, maxiter=6, popsize=8, polish=False)
        first = rec["generation_records"][0]["population"]
        assert first is not None
        first_coords = [(c["x"], c["y"], c["objective"]) for c in first]
        # Reload from disk after additional unrelated run — prior artifact unchanged.
        loaded = load_experiment(rec["experiment_id"])
        assert loaded is not None
        again = [(c["x"], c["y"], c["objective"]) for c in loaded["generation_records"][0]["population"]]
        self.assertEqual(first_coords, again)
        self.assertTrue(
            rec["array_copy_integrity"]["prior_records_unchanged_after_later_iterations"]
        )

    def test_replay_load_does_not_change_record_or_launch(self) -> None:
        rec = run_and_record_scipy_evolution(seed=11, maxiter=4, popsize=8, polish=False)
        before = list_recorded_experiments()
        a = load_experiment(rec["experiment_id"])
        b = load_experiment(rec["experiment_id"])
        assert a is not None and b is not None
        self.assertEqual(a["result"], b["result"])
        self.assertEqual(a["generation_records"], b["generation_records"])
        after = list_recorded_experiments()
        self.assertEqual(
            {i["experiment_id"] for i in before},
            {i["experiment_id"] for i in after},
        )

    def test_historical_best_only_records_remain_readable(self) -> None:
        legacy = {
            "experiment_id": "legacy-best-only-fixture",
            "objective_id": "fm_sin_cos_quad_v1",
            "objective_formula": OBJECTIVE_FORMULA,
            "seed": 1,
            "generation_records": [
                {
                    "generation": 0,
                    "best_x": 0.0,
                    "best_y": 0.0,
                    "best_objective": 0.0,
                    "convergence": 0.1,
                    "population": None,
                    "population_availability": (
                        "not_provided_by_scipy_callback — only best vector is exposed per generation"
                    ),
                }
            ],
            "generation_count_callback": 1,
            "result": {"value": 0.0, "nfev": 10},
            "termination": {"success": False, "reason": "legacy fixture", "nfev": 10, "nit": 1},
            "characteristics": {},
        }
        with mock.patch(
            "evostrategy.studio.evolution_experiments.EVOLUTION_ARTIFACTS",
            Path(tempfile.mkdtemp()),
        ) as tmp:
            path = Path(tmp) / "legacy-best-only-fixture.json"
            path.write_text(json.dumps(legacy), encoding="utf-8")
            loaded = load_experiment("legacy-best-only-fixture")
        assert loaded is not None
        self.assertTrue(loaded.get("legacy_record"))
        self.assertIsNone(loaded["generation_records"][0]["population"])
        self.assertIn(
            "only best vector",
            loaded["generation_records"][0]["population_availability"],
        )
        self.assertIn("best-only", loaded.get("legacy_records_note", "").lower())

    def test_compare_keeps_dimensions_separate(self) -> None:
        a = run_and_record_scipy_evolution(seed=42, maxiter=4, popsize=8, polish=False)
        b = run_and_record_scipy_evolution(seed=99, maxiter=4, popsize=8, polish=False)
        cmp = compare_experiments([a["experiment_id"], b["experiment_id"]])
        self.assertIsNone(cmp["composite_score"])
        self.assertEqual(len(cmp["experiments"]), 2)
        for row in cmp["experiments"]:
            self.assertIn("solution_quality", row["dimensions"])
            self.assertIn("computational_cost_nfev", row["dimensions"])
            self.assertIn("convergence_success", row["dimensions"])

    def test_objective_grid_is_deterministic(self) -> None:
        g = objective_grid(21)
        self.assertEqual(len(g["x"]), 21)
        self.assertEqual(g["z"][10][10], float(objective_fn(np.array([0.0, 0.0]))))


if __name__ == "__main__":
    unittest.main()
