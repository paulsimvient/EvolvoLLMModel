"""Increment 3 — recorded SciPy evolution experiment tests."""
from __future__ import annotations

import unittest

from evostrategy.studio.evolution_experiments import (
    OBJECTIVE_FORMULA,
    list_recorded_experiments,
    load_experiment,
    objective_fn,
    objective_grid,
    run_and_record_scipy_evolution,
)
from evostrategy.studio.evolution_inventory import inventory
import numpy as np


class EvolutionExperimentTests(unittest.TestCase):
    def test_inventory_does_not_run_solver(self) -> None:
        before = {i["experiment_id"] for i in list_recorded_experiments() if "experiment_id" in i}
        inv = inventory()
        self.assertFalse(inv["execution"]["inventory_runs_solver"])
        after = {i["experiment_id"] for i in list_recorded_experiments() if "experiment_id" in i}
        self.assertEqual(before, after)

    def test_run_records_actual_generations_and_terminal_population(self) -> None:
        rec = run_and_record_scipy_evolution(seed=7, maxiter=8, popsize=10)
        self.assertEqual(rec["kind"], "numerical_solver_population")
        self.assertTrue(rec["not_openevolve_program_lineage"])
        self.assertEqual(rec["objective_formula"], OBJECTIVE_FORMULA)
        self.assertGreater(len(rec["generation_records"]), 0)
        for g in rec["generation_records"]:
            self.assertIsNone(g["population"])
            self.assertIn("not_provided_by_scipy_callback", g["population_availability"])
        self.assertIsNotNone(rec["terminal_population"])
        self.assertGreater(len(rec["terminal_population"]), 0)
        self.assertLess(rec["result"]["value_recompute_abs_err"], 1e-12)
        loaded = load_experiment(rec["experiment_id"])
        assert loaded is not None
        self.assertEqual(loaded["experiment_id"], rec["experiment_id"])
        self.assertEqual(
            loaded["generation_count_callback"], len(loaded["generation_records"])
        )

    def test_objective_independently_recomputable(self) -> None:
        rec = run_and_record_scipy_evolution(seed=3, maxiter=5, popsize=8)
        for c in rec["terminal_population"] or []:
            v = float(objective_fn(np.array([c["x"], c["y"]], dtype=float)))
            self.assertAlmostEqual(v, c["objective"], places=10)

    def test_replay_load_does_not_change_record(self) -> None:
        rec = run_and_record_scipy_evolution(seed=11, maxiter=4, popsize=8)
        a = load_experiment(rec["experiment_id"])
        b = load_experiment(rec["experiment_id"])
        assert a is not None and b is not None
        self.assertEqual(a["result"], b["result"])
        self.assertEqual(a["generation_records"], b["generation_records"])

    def test_objective_grid_is_deterministic(self) -> None:
        g = objective_grid(21)
        self.assertEqual(len(g["x"]), 21)
        self.assertEqual(len(g["z"]), 21)
        self.assertEqual(g["z"][10][10], float(objective_fn(np.array([0.0, 0.0]))))


if __name__ == "__main__":
    unittest.main()
