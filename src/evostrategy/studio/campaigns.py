"""Predeclared campaigns on the standalone scalar mathematical benchmark only."""
from __future__ import annotations
import uuid
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from typing import Any

import numpy as np

from evostrategy.studio import evolution_experiments as evo
from evostrategy.studio.evidence_integrity import ArtifactError, atomic_record, read_record, artifact_path, provenance
from evostrategy.studio.math_verification import reference_grid, verify_record
from evostrategy.studio.paths import ROOT

CAMPAIGNS = ROOT / "artifacts" / "studio" / "campaigns"
SCHEMA = "scalar_campaign_v1"
MAX_TRIALS = 20
MAX_EVALUATIONS = 24000
REFERENCE_ID = "fm_sin_cos_quad_v1-grid401-scalar-v1"
REFERENCE_N = 401


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _protocol_budget(question, hypothesis, seeds, maxiter, popsize) -> int:
    if not isinstance(question,str) or not isinstance(hypothesis,str) or not question.strip() or not hypothesis.strip() or max(len(question), len(hypothesis)) > 1000:
        raise ArtifactError("question and hypothesis must contain 1–1000 characters")
    if not isinstance(seeds,list) or not 1 <= len(seeds) <= MAX_TRIALS or any(type(s) is not int or not 0 <= s <= 2**32-1 for s in seeds) or len(set(seeds)) != len(seeds):
        raise ArtifactError("supply 1–20 distinct uint32 seeds")
    if type(maxiter) is not int or not 1 <= maxiter <= 40 or type(popsize) is not int or not 5 <= popsize <= 15:
        raise ArtifactError("configuration outside campaign bounds")
    budget = (maxiter+1)*2*popsize*len(seeds)
    if budget > MAX_EVALUATIONS:
        raise ArtifactError("campaign exceeds declared evaluation budget")
    return budget


def create(*, question: str, hypothesis: str, seeds: list[int], maxiter: int, popsize: int) -> dict:
    budget = _protocol_budget(question,hypothesis,seeds,maxiter,popsize)
    cid = uuid.uuid4().hex
    manifest = {"campaign_id": cid, "schema_version": SCHEMA, "question": question.strip(),
                "hypothesis": hypothesis.strip(), "created_at": now(), "seeds": list(seeds),
                "objective_id": evo.OBJECTIVE_ID, "objective_formula": evo.OBJECTIVE_FORMULA,
                "bounds": evo.BOUNDS, "solver": "scipy.optimize.differential_evolution",
                "config": {"maxiter": maxiter, "popsize": popsize, "polish": False},
                "evaluation_budget_upper_bound": budget, "reference_protocol": REFERENCE_ID,
                "reference_evaluation_count_if_not_cached": REFERENCE_N**2, "provenance": provenance(ROOT),
                "outcomes": ["final_objective", "nfev", "termination_success", "population_dispersion", "scalar_verification"],
                "interpretation": "Descriptive fixed-budget seeded trials on a single mathematical objective; no global-optimality or generalization claim.",
                "coupled_to_maritime": False, "coupled_to_entity_control": False}
    return atomic_record(CAMPAIGNS, cid, manifest)


def _manifest(cid: str) -> dict:
    m = read_record(CAMPAIGNS, cid, "campaign_id")
    if m is None:
        raise KeyError(cid)
    if m.get("schema_version") != SCHEMA or not m.get("content_sha256"):
        raise ArtifactError("invalid campaign manifest")
    try:
        cfg=m["config"]
        budget=_protocol_budget(m["question"],m["hypothesis"],m["seeds"],cfg["maxiter"],cfg["popsize"])
        if (set(cfg)!={"maxiter","popsize","polish"} or cfg["polish"] is not False or budget!=m["evaluation_budget_upper_bound"]
            or m["objective_id"]!=evo.OBJECTIVE_ID or m["objective_formula"]!=evo.OBJECTIVE_FORMULA
            or m["bounds"]!=[list(b) for b in evo.BOUNDS] or m["solver"]!="scipy.optimize.differential_evolution"
            or m.get("reference_protocol",REFERENCE_ID)!=REFERENCE_ID):
            raise ArtifactError("manifest protocol inconsistent")
    except (KeyError,TypeError) as exc:
        raise ArtifactError("invalid manifest fields") from exc
    return m


def _directory(cid: str) -> Path:
    artifact_path(CAMPAIGNS, cid)
    root = CAMPAIGNS / cid
    if root.is_symlink() or root.resolve().parent != CAMPAIGNS.resolve():
        raise ArtifactError("campaign directory containment failure")
    return root


def _summary(values: list[float]) -> dict | None:
    if not values:
        return None
    q = np.quantile(values, [.25,.75])
    return {"n": len(values), "min": min(values), "max": max(values), "median": median(values),
            "q25": float(q[0]), "q75": float(q[1]), "iqr": float(q[1]-q[0])}


def _sealed_child(root: Path,key: str) -> dict | None:
    record=read_record(root,key,"record_id")
    if record is not None and not record.get("content_sha256"):
        raise ArtifactError("unsealed campaign child: "+key)
    return record


def _reference() -> tuple[dict,int]:
    root=CAMPAIGNS/"references"
    if root.is_symlink():
        raise ArtifactError("invalid reference directory")
    cached=_sealed_child(root,REFERENCE_ID)
    if cached is not None:
        return cached,0
    record={"record_id":REFERENCE_ID,**reference_grid(REFERENCE_N)}
    try:
        return atomic_record(root,REFERENCE_ID,record),REFERENCE_N**2
    except FileExistsError:
        # Another process published the same deterministic reference.
        cached=_sealed_child(root,REFERENCE_ID)
        if cached is None:
            raise ArtifactError("reference publication failed")
        return cached,REFERENCE_N**2


def inspect(cid: str) -> dict:
    m = _manifest(cid)
    root = _directory(cid)
    started = _sealed_child(root, "execution")
    finished = _sealed_child(root, "finished")
    if started and started.get("manifest_sha256")!=m["content_sha256"]:
        raise ArtifactError("execution claim does not match protocol")
    if finished and (not started or ("reference_protocol" in m and finished.get("manifest_sha256")!=m["content_sha256"])):
        raise ArtifactError("finish record does not match protocol")
    rows, histories = [], {}
    for i, seed in enumerate(m["seeds"]):
        key = f"trial-{i}"
        try:
            row = _sealed_child(root, key)
            if row is None:
                rows.append({"seed":seed, "status":"missing"})
                continue
            if row.get("seed") != seed or row.get("manifest_sha256") != m["content_sha256"]:
                raise ArtifactError("trial does not match manifest")
            if row.get("status") not in ("completed","failed"):
                raise ArtifactError("unknown trial status")
            if row["status"] == "completed":
                record = evo.load_experiment(row["experiment_id"])
                if record is None:
                    raise ArtifactError("missing experiment artifact")
                if record.get("content_sha256") != row["experiment_sha256"] or record.get("seed") != seed or record.get("objective_id") != m["objective_id"]:
                    raise ArtifactError("experiment evidence mismatch")
                cfg = record["solver"]["config"]
                if any(cfg.get(k) != v for k,v in m["config"].items()):
                    raise ArtifactError("experiment configuration mismatch")
                checked = verify_record(record)
                if checked["status"] != "verified":
                    raise ArtifactError("independent scalar verification not complete")
                for g in checked["derived_generations"]:
                    nit, dispersion = g.get("iteration"), g.get("population_dispersion")
                    if nit is not None and dispersion is not None:
                        histories.setdefault(nit, []).append(dispersion)
                row = {**row, "value":record["result"]["value"], "nfev":record["result"]["nfev"],
                       "converged":record["termination"]["success"], "termination_reason":record["termination"]["reason"],
                       "verification":checked, "provenance":record["provenance"], "dependencies":record["dependencies"]}
            rows.append(row)
        except (ArtifactError, KeyError, TypeError, ValueError) as exc:
            rows.append({"seed":seed, "status":"invalid_evidence", "error":str(exc)})
    good = [r for r in rows if r["status"] == "completed"]
    counts = {s:sum(r["status"]==s for r in rows) for s in ("completed","failed","missing","invalid_evidence")}
    # Never infer successful completion from a partial set of results.
    state = "planned" if not started else "finished" if finished else "started_not_finalized"
    return {"manifest":m, "execution_state":state, "trials":rows, "counts":counts,
            "statistics":{"objective":_summary([r["value"] for r in good]),
                          "nfev":_summary([r["nfev"] for r in good]),
                          "total_nfev_verified":sum(r["nfev"] for r in good),
                          "converged_count":sum(bool(r["converged"]) for r in good),
                          "termination_denominator":len(good),
                          "convergence_fraction":sum(bool(r["converged"]) for r in good)/len(good) if good else None,
                          "dispersion_by_native_iteration":[{"iteration":i,**_summary(v)} for i,v in sorted(histories.items())],
                          "uncertainty_note":"IQR describes observed seed variability, not a confidence interval. Later iterations may have fewer trials; no imputation."},
            "reference":finished.get("reference") if finished else None,
            "computational_accounting":{"solver_budget_upper_bound":m["evaluation_budget_upper_bound"],
                "verified_solver_evaluations":sum(r["nfev"] for r in good),
                "reference_evaluations_this_execution":finished.get("reference_evaluations_this_execution",REFERENCE_N**2) if finished else None,
                "scalar_checks_this_inspection":sum(r["verification"]["recomputed_values_including_final_result"] for r in good),
                "note":"Distinct counts, not elapsed time; excludes failed-trial effort, derived-statistic recomputation and prior inspections."},
            "limitations":["Only verified completed trials enter numerical summaries; all trial statuses remain visible.",
                           "Preselected seeds do not constitute random sampling from a defined population.",
                           "Finite-grid reference is not proof of global optimality.",
                           "No automatic retry or resume after interruption. A new campaign requires a new manifest."]}


def execute(cid: str) -> dict:
    m = _manifest(cid)
    root = _directory(cid)
    # Exclusive claim persists across processes and prevents accidental reruns.
    try:
        atomic_record(root, "execution", {"record_id":"execution", "manifest_sha256":m["content_sha256"], "started_at":now()})
    except FileExistsError as exc:
        raise ArtifactError("campaign already claimed; inspect its records") from exc
    for i,seed in enumerate(m["seeds"]):
        row = {"record_id":f"trial-{i}", "seed":seed, "manifest_sha256":m["content_sha256"]}
        try:
            r = evo.run_and_record_scipy_evolution(seed=seed, **m["config"])
            row.update(status="completed", experiment_id=r["experiment_id"], experiment_sha256=r["content_sha256"])
        except Exception as exc:
            row.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        atomic_record(root,row["record_id"],row)
    reference,reference_cost=_reference()
    atomic_record(root,"finished",{"record_id":"finished","manifest_sha256":m["content_sha256"],"finished_at":now(),"reference":reference,"reference_evaluations_this_execution":reference_cost})
    return inspect(cid)


def inventory() -> list[dict]:
    out=[]
    for p in sorted(CAMPAIGNS.glob("*.json")):
        try:
            m=_manifest(p.stem)
            out.append({"campaign_id":p.stem,"question":m["question"],"created_at":m["created_at"],"trial_count":len(m["seeds"])})
        except (ArtifactError, KeyError, TypeError) as exc:
            out.append({"campaign_id":p.stem,"error":str(exc)})
    return out
