"""Independent verification of the bounded, non-operational scalar math benchmark."""
from __future__ import annotations

import math
from itertools import combinations
from statistics import median, pstdev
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


def population_statistics(candidates: list[dict]) -> dict[str, Any]:
    """Independent scalar statistics, using linear empirical quantiles."""
    values = sorted(scalar_objective(c["x"], c["y"]) for c in candidates)
    n = len(values)
    def quantile(q: float) -> float:
        index = q*(n-1)
        i = int(index)
        return values[i] + (index-i)*(values[min(i+1,n-1)]-values[i])
    distances = [math.hypot(a["x"]-b["x"], a["y"]-b["y"]) for a,b in combinations(candidates,2)]
    return {"population_count":n, "best_objective":values[0], "median_objective":median(values),
            "objective_quantiles":{"q25":quantile(.25),"q50":quantile(.5),"q75":quantile(.75)},
            "objective_dispersion":pstdev(values),
            "population_dispersion":math.fsum(distances)/len(distances) if distances else None}


def verify_record(record: dict[str, Any]) -> dict[str, Any]:
    """Verify numerical observations and completeness for the documented default DE protocol.

    This is an internal consistency check, not proof that a historical solver actually ran.
    Missing native metadata is partial evidence, not reconstructed evidence.
    """
    errors: list[float] = []
    issues: list[str] = []
    incomplete: list[str] = []
    derived: list[dict] = []
    invalid = outside = missing = unknown_iterations = unknown_counts = 0
    iteration_ok = count_ok = True
    config = (record.get("solver") or {}).get("config") or {}
    popsize, maxiter, polish = (config.get(k) for k in ("popsize","maxiter","polish"))
    known_config = (type(popsize) is int and popsize >= 1 and type(maxiter) is int and maxiter >= 1 and type(polish) is bool)
    expected = max(5,2*popsize) if known_config else None
    if not known_config:
        incomplete.append("missing solver configuration")
    def close(a: Any,b: Any) -> bool:
        return type(a) in (float,int) and type(b) in (float,int) and math.isclose(a,b,rel_tol=1e-10,abs_tol=TOLERANCE)
    def check(c: Any) -> bool:
        nonlocal invalid,outside
        try:
            vals = [c[k] for k in ("x","y","objective")]
            if any(type(v) not in (int,float) or not math.isfinite(v) for v in vals):
                raise ValueError("invalid candidate")
            x,y,f=vals
            if not (-5-1e-12<=x<=5+1e-12 and -5-1e-12<=y<=5+1e-12):
                outside+=1
            errors.append(abs(scalar_objective(x,y)-f))
            return True
        except (KeyError,TypeError,ValueError,OverflowError):
            invalid+=1
            return False
    def popcheck(pop: Any,nit: Any,label: str) -> dict | None:
        if pop is None or pop == []:
            incomplete.append(label+": missing population")
            return None
        if not isinstance(pop,list):
            issues.append(label+": invalid population")
            return None
        if expected is not None and len(pop)!=expected:
            issues.append(label+": unexpected population size")
        valid=[check(c) for c in pop]
        if not all(valid):
            return None
        ids=[c.get("candidate_id") for c in pop]
        if any(not isinstance(i,str) for i in ids) or len(set(ids))!=len(ids):
            issues.append(label+": duplicate or missing candidate identity")
        if any(c.get("native_iteration")!=nit for c in pop):
            issues.append(label+": candidate iteration mismatch")
        return population_statistics(pop)
    def metrics(stored: dict, calculated: dict,label: str) -> None:
        for key in ("best_objective","median_objective","objective_dispersion","population_dispersion"):
            if not close(stored.get(key),calculated[key]):
                issues.append(label+": inconsistent "+key)
        qs=stored.get("objective_quantiles") or {}
        for key,v in calculated["objective_quantiles"].items():
            if not close(qs.get(key),v):
                issues.append(label+": inconsistent "+key)
    gens=record.get("generation_records") or []
    if not isinstance(gens,list):
        gens=[]
        issues.append("invalid generation records")
    if not gens:
        incomplete.append("no generation records")
    generation_observations=0
    previous_nit=previous_nfev=0
    for seq,g in enumerate(gens,1):
        if not isinstance(g,dict):
            issues.append("invalid generation record")
            continue
        label=f"callback {seq}"
        if g.get("callback_sequence") is None:
            incomplete.append(label+": missing sequence")
        elif g["callback_sequence"]!=seq:
            iteration_ok=False
        nit,count=g.get("native_iteration"),g.get("nfev")
        if nit is None:
            unknown_iterations+=1
        elif type(nit) is not int or nit!=seq or nit<=previous_nit:
            iteration_ok=False
        else:
            previous_nit=nit
        if count is None:
            unknown_counts+=1
        elif type(count) is not int or count<previous_nfev or (expected is not None and nit is not None and count!=(nit+1)*expected):
            count_ok=False
        else:
            previous_nfev=count
        pop=g.get("population")
        if not pop:
            missing+=1
        elif isinstance(pop,list):
            generation_observations+=len(pop)
        stats=popcheck(pop,nit,label)
        if stats:
            metrics(g,stats,label)
            check({"x":g.get("best_x"),"y":g.get("best_y"),"objective":g.get("best_objective")})
            if not any(close(c["x"],g.get("best_x")) and close(c["y"],g.get("best_y")) and close(c["objective"],stats["best_objective"]) for c in pop):
                issues.append(label+": best vector is not a minimum population member")
            derived.append({"iteration":nit,**stats})
    terminal=record.get("terminal_population")
    nit_solver=record.get("nit_solver")
    terminal_stats=popcheck(terminal,nit_solver,"terminal")
    if nit_solver is None:
        incomplete.append("missing terminal iteration")
    elif type(nit_solver) is not int or nit_solver!=len(gens) or (known_config and nit_solver>maxiter):
        iteration_ok=False
    if record.get("generation_count_callback")!=len(gens):
        issues.append("callback count mismatch")
    if record.get("population_snapshot_count")!=len(gens)-missing:
        issues.append("snapshot count mismatch")
    if record.get("candidate_observation_count")!=generation_observations:
        issues.append("candidate observation count mismatch")
    result=record.get("result") or {}
    check({"x":result.get("x"),"y":result.get("y"),"objective":result.get("value")})
    final_count=result.get("nfev")
    count_ok=count_ok and type(final_count) is int and final_count>=previous_nfev
    if expected is not None and type(nit_solver) is int and type(final_count) is int:
        minimum=(nit_solver+1)*expected
        count_ok=count_ok and (final_count>=minimum if polish else final_count==minimum)
    if terminal_stats and not polish:
        if not close(result.get("value"),terminal_stats["best_objective"]):
            issues.append("terminal best objective mismatch")
        if not any(close(c["x"],result.get("x")) and close(c["y"],result.get("y")) and close(c["objective"],result.get("value")) for c in terminal):
            issues.append("terminal best vector mismatch")
        if gens and isinstance(gens[-1],dict) and gens[-1].get("population") and len(gens[-1]["population"])==len(terminal):
            if any(not close(a[k],b[k]) for a,b in zip(gens[-1]["population"],terminal) for k in ("x","y","objective")):
                issues.append("last callback and terminal differ without polishing")
    if terminal_stats:
        char=record.get("characteristics") or {}
        for key in ("median_objective","population_dispersion","objective_dispersion"):
            if not close(char.get(key+"_terminal"),terminal_stats[key]):
                issues.append("terminal characteristic mismatch: "+key)
        qs=char.get("objective_quantiles_terminal") or {}
        if any(not close(qs.get(k),v) for k,v in terminal_stats["objective_quantiles"].items()):
            issues.append("terminal quantile mismatch")
    termination=record.get("termination") or {}
    if termination.get("nit")!=nit_solver or termination.get("nfev")!=final_count or type(termination.get("success")) is not bool:
        issues.append("termination metadata mismatch")
    max_error=max(errors) if errors else None
    objective_ok=record.get("objective_id")==OBJECTIVE_ID
    passed=bool(objective_ok and errors and max_error<=TOLERANCE and not invalid and not outside and iteration_ok and count_ok and not issues)
    complete=bool(gens and not incomplete and not missing and terminal_stats and not unknown_iterations and not unknown_counts)
    return {"method":"independent Python scalar objective and population statistics v2",
            "tolerance_abs":TOLERANCE,"expected_population_size":expected,
            "generation_candidate_observations":generation_observations,
            "terminal_candidate_observations":len(terminal) if isinstance(terminal,list) else 0,
            "recomputed_values_including_final_result":len(errors),
            "max_abs_error":max_error,"mean_abs_error":math.fsum(errors)/len(errors) if errors else None,
            "invalid_candidate_count":invalid,"bounds_violations":outside,
            "missing_generation_population_count":missing,"unknown_native_iterations":unknown_iterations,
            "unknown_evaluation_counts":unknown_counts,"iteration_consistent":iteration_ok,
            "evaluation_count_consistent":count_ok,"objective_identity_matches":objective_ok,
            "issues":issues,"incomplete_reasons":incomplete,"derived_generations":derived,
            "derived_terminal":terminal_stats,
            "status":"verified" if passed and complete else "partial" if passed else "failed",
            "global_optimum_proven":False}
