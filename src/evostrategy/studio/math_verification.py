"""Independent verification of the bounded, non-operational scalar math benchmark."""
from __future__ import annotations

import math
from typing import Any

OBJECTIVE_ID = "fm_sin_cos_quad_v1"
TOLERANCE = 1e-10


def scalar_objective(x: float, y: float) -> float:
    """Independent stdlib implementation (not the solver's NumPy objective)."""
    return math.sin(x) * math.cos(y) + math.sin(x * y) + (x*x + y*y)/20.0


def reference_grid(n: int = 401) -> dict[str, Any]:
    """Deterministic finite grid; a sampled upper bound, not a global proof."""
    if type(n) is not int or not 3 <= n <= 401:
        raise ValueError("grid resolution outside [3,401]")
    best = (math.inf, 0.0, 0.0)
    for i in range(n):
        x = -5.0 + i * 10.0/(n-1)
        for j in range(n):
            y = -5.0 + j * 10.0/(n-1)
            best = min(best, (scalar_objective(x,y), x,y))
    return {"objective_id": OBJECTIVE_ID, "method": "deterministic rectangular grid",
            "n_per_axis": n, "evaluation_count": n*n, "spacing": 10.0/(n-1),
            "value": best[0], "x": best[1], "y": best[2],
            "global_optimum_proven": False,
            "interpretation": "best sampled feasible value; not a lower bound or global optimum"}


def verify_record(record: dict[str, Any]) -> dict[str, Any]:
    """Check all available candidate observations without rerunning a solver."""
    errors: list[float] = []
    invalid = outside = missing = unknown_iterations = unknown_counts = 0
    iteration_ok = count_ok = True
    last_nit = last_count = 0
    def check(c: Any) -> None:
        nonlocal invalid, outside
        if not isinstance(c, dict):
            invalid += 1
            return
        try:
            vals = [c[k] for k in ("x", "y", "objective")]
            if any(type(v) not in (int,float) or not math.isfinite(v) for v in vals):
                raise ValueError("nonfinite or nonnumeric")
            x,y,f = vals
            if not (-5-1e-12 <= x <= 5+1e-12 and -5-1e-12 <= y <= 5+1e-12):
                outside += 1
            errors.append(abs(scalar_objective(x,y)-f))
        except (KeyError,TypeError,ValueError,OverflowError):
            invalid += 1

    gens = record.get("generation_records") or []
    generation_observations = 0
    for seq,g in enumerate(gens,1):
        if g.get("callback_sequence") not in (None,seq):
            iteration_ok = False
        nit, count = g.get("native_iteration"), g.get("nfev")
        if nit is None:
            unknown_iterations += 1
        elif type(nit) is not int or nit <= last_nit:
            iteration_ok = False
        else:
            last_nit = nit
        if count is None:
            unknown_counts += 1
        elif type(count) is not int or count < last_count:
            count_ok = False
        else:
            last_count = count
        population = g.get("population")
        if not population:
            missing += 1
        else:
            generation_observations += len(population)
            for c in population:
                if c.get("native_iteration") != nit:
                    iteration_ok = False
                check(c)
    terminal = record.get("terminal_population") or []
    for c in terminal:
        check(c)
    result = record.get("result") or {}
    check({"x":result.get("x"),"y":result.get("y"),"objective":result.get("value")})
    final_count = result.get("nfev")
    count_ok = count_ok and type(final_count) is int and final_count >= last_count
    nit_solver = record.get("nit_solver")
    if nit_solver is not None and last_nit and nit_solver != last_nit:
        iteration_ok = False
    max_error = max(errors) if errors else None
    objective_ok = record.get("objective_id") == OBJECTIVE_ID
    passed = bool(objective_ok and errors and max_error <= TOLERANCE and not invalid and not outside
                  and iteration_ok and count_ok)
    complete = bool(gens and not missing and terminal and not unknown_iterations and not unknown_counts)
    return {"method": "independent Python math scalar objective",
            "tolerance_abs": TOLERANCE,
            "generation_candidate_observations": generation_observations,
            "terminal_candidate_observations": len(terminal),
            "recomputed_values_including_final_result": len(errors),
            "max_abs_error": max_error,
            "mean_abs_error": math.fsum(errors)/len(errors) if errors else None,
            "invalid_candidate_count": invalid, "bounds_violations": outside,
            "missing_generation_population_count": missing,
            "unknown_native_iterations": unknown_iterations,
            "unknown_evaluation_counts": unknown_counts,
            "iteration_consistent": iteration_ok,
            "evaluation_count_consistent": count_ok,
            "objective_identity_matches": objective_ok,
            "status": "verified" if passed and complete else "partial" if passed else "failed",
            "global_optimum_proven": False}
