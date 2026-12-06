"""FastAPI application for EvoStrategy Studio v0.6."""
from __future__ import annotations

from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, AsyncIterator

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from evostrategy.studio import STUDIO_VERSION
from evostrategy.studio.evidence_integrity import ArtifactError
from evostrategy.studio.env_status import collect_status
from evostrategy.studio.geo.maritime_lab import start_geo_runner, stop_geo_runner
from evostrategy.studio.geo.routes import router as geo_router
from evostrategy.studio.evolution_experiments import (
    compare_experiments,
    list_recorded_experiments,
    load_experiment,
    objective_grid,
    run_and_record_scipy_evolution,
)
from evostrategy.studio.evolution_inventory import inventory as evolution_inventory
from evostrategy.studio.historical_attempts import historical_attempts
from evostrategy.studio.lineage_inventory import (
    get_program as lineage_get_program,
    inventory as lineage_inventory,
    lineage_graph, graph_from_inventory, SnapshotChanged,
)
from evostrategy.studio.math_discovery import (
    MATH_EXECUTION_HOLD,
    MathExecutionHoldError,
    get_job,
    list_historical,
    list_jobs,
    scipy_numpy_baseline,
    start_job,
)
from evostrategy.studio.openspiel_ref import kuhn_cfr_plus
from evostrategy.studio.paths import ROOT, SIM_ARTIFACTS, STATIC_DIR
from evostrategy.studio.sim_control import (
    continuous_loop_status,
    latest_status,
    run_trusted_batch,
    start_continuous_loop,
    stop_continuous_loop,
)

FRONTEND_DIST = ROOT / "frontend" / "dist"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    # Geographic lab runner (authoritative particle dynamics).
    start_geo_runner(interval_s=0.25)
    # Legacy MPE2 trusted loop remains available but is not the primary surface.
    start_continuous_loop(interval_seconds=2.0, max_steps=25, retain_frames=5000)
    try:
        yield
    finally:
        stop_geo_runner()
        stop_continuous_loop()


app = FastAPI(
    title="EvoStrategy Studio",
    version=STUDIO_VERSION,
    lifespan=lifespan,
    description=(
        "Unified computational learning laboratory. "
        "Active experiment context drives World, Engineering, and Evidence perspectives. "
        "Geographic transport and OpenEvolve archives remain independent protocols."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:8765",
        "http://localhost:8765",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(geo_router)
from evostrategy.studio.campaign_routes import router as campaign_router
app.include_router(campaign_router)
from evostrategy.studio.collective_routes import router as collective_router
app.include_router(collective_router)
from evostrategy.studio import representation_experiment as representation
from evostrategy.studio import scalar_openevolve
from evostrategy.studio import comparative_llm_sample
from evostrategy.studio import comparative_compression_sample
from evostrategy.studio import comparative_composition_sample
from evostrategy.studio import comparative_experiment
from evostrategy.studio import computational_composition
from evostrategy.studio import computational_knowledge
from evostrategy.studio import discovery_contracts
from evostrategy.studio.discovery_contracts import (
    CONDITION_EVOLUTIONARY,
    CONDITION_LLM_SAMPLE,
)

if STATIC_DIR.is_dir():
    app.mount("/legacy-static", StaticFiles(directory=str(STATIC_DIR)), name="legacy-static")


class MathStartRequest(BaseModel):
    iterations: int = Field(default=2, ge=1, le=20)
    model: str = Field(default="qwen2.5-coder:7b")


class SimRunRequest(BaseModel):
    episodes: int = Field(default=3, ge=1, le=20)
    max_steps: int = Field(default=25, ge=1, le=200)
    seed: int = Field(default=42)


class OpenSpielRequest(BaseModel):
    iterations: int = Field(default=50, ge=1, le=500)


class EvolutionRunRequest(BaseModel):
    seed: int = Field(default=42, ge=0)
    maxiter: int = Field(default=40, ge=1, le=200)
    popsize: int = Field(default=15, ge=5, le=50)
    polish: bool = False


class EvolutionCompareRequest(BaseModel):
    experiment_ids: list[str] = Field(default_factory=list, min_length=1, max_length=8)


@app.get("/api/health")
def health() -> dict[str, Any]:
    status = collect_status()
    status["studio_version"] = STUDIO_VERSION
    try:
        import pyproj

        status["packages"]["pyproj"] = {"ok": True, "version": pyproj.__version__}
    except Exception as e:  # noqa: BLE001
        status["packages"]["pyproj"] = {"ok": False, "error": str(e)}
    status["tracks"] = {
        "geographic_estuary": "independent",
        "mathematical_openevolve": "independent",
        "mpe2_trusted": "legacy_available",
        "representation_structure": "positive_control",
        "scalar_expression_openevolve": "allowed_bounded",
        "sorting_network_openevolve": "allowed_bounded",
        "coupled": False,
    }
    status["lab"] = {
        "unifying_question": (
            "How does changing the structure of a computational program "
            "change its ability to understand and solve a problem?"
        ),
        "perspectives": ["world", "engineering", "evidence"],
        "default_protocol": "discovery",
        "adr": "ADR-016 / unified discovery research slice",
    }
    return status


@app.get("/api/math/historical")
def math_historical() -> dict[str, Any]:
    return {"items": list_historical(), "preserved": True, "clock": "openevolve_generations"}


@app.get("/api/math/jobs")
def math_jobs() -> dict[str, Any]:
    return {"jobs": list_jobs(), "clock": "openevolve_generations"}


@app.get("/api/math/jobs/{job_id}")
def math_job(job_id: str) -> dict[str, Any]:
    job = get_job(job_id)
    if job is None:
        from evostrategy.studio.paths import MATH_ARTIFACTS
        import json

        summary = MATH_ARTIFACTS / job_id / "studio_summary.json"
        if summary.is_file():
            return json.loads(summary.read_text(encoding="utf-8"))
        raise HTTPException(status_code=404, detail="job not found")
    return {
        "job_id": job.job_id,
        "status": job.status,
        "started_at": job.started_at,
        "finished_at": job.finished_at,
        "output_dir": job.output_dir,
        "iterations": job.iterations,
        "model": job.model,
        "error": job.error,
        "metrics": job.metrics,
        "log_tail": job.log_tail[-4000:],
        "track": "mathematical_program_discovery",
        "coupled_to_simulation": False,
        "coupled_to_geographic": False,
        "clock": "openevolve_generations",
    }


@app.post("/api/math/discover")
def math_discover(body: MathStartRequest) -> dict[str, Any]:
    """OpenEvolve launch disabled pending independent execution review (R15)."""
    try:
        start_job(iterations=body.iterations, model=body.model)
    except MathExecutionHoldError as e:
        raise HTTPException(
            status_code=403,
            detail={
                "status": "denied",
                "hold": True,
                "message": str(e),
                "policy": MATH_EXECUTION_HOLD,
                "allowed": [
                    "GET /api/math/historical",
                    "GET /api/math/lineage-inventory",
                    "GET /api/math/evolution-inventory",
                    "POST /api/math/scipy-baseline",
                    "POST /api/representation/openevolve/run",
                    "GET /api/representation/openevolve/runs",
                ],
            },
        ) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    raise HTTPException(status_code=500, detail="unreachable")


@app.post("/api/math/scipy-baseline")
def math_scipy(body: EvolutionRunRequest | None = None) -> dict[str, Any]:
    """Explicit SciPy evolution run (persists a recorded experiment)."""
    cfg = body or EvolutionRunRequest()
    return scipy_numpy_baseline(seed=cfg.seed, maxiter=cfg.maxiter, popsize=cfg.popsize)


@app.get("/api/math/evolution-inventory")
def math_evolution_inventory() -> dict[str, Any]:
    """Read-only evolution inventory — does not run SciPy."""
    return evolution_inventory()


@app.get("/api/evolution/inventory")
def evolution_inventory_api() -> dict[str, Any]:
    return evolution_inventory()


@app.post("/api/evolution/run")
def evolution_run(body: EvolutionRunRequest) -> dict[str, Any]:
    return run_and_record_scipy_evolution(
        seed=body.seed,
        maxiter=body.maxiter,
        popsize=body.popsize,
        polish=body.polish,
    )


@app.get("/api/evolution/experiments")
def evolution_experiments() -> dict[str, Any]:
    return {"items": list_recorded_experiments()}


@app.get("/api/evolution/experiments/{experiment_id}")
def evolution_experiment(experiment_id: str) -> dict[str, Any]:
    try:
        data = load_experiment(experiment_id)
    except ArtifactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if data is None:
        raise HTTPException(status_code=404, detail="evolution experiment not found")
    return data


@app.post("/api/evolution/compare")
def evolution_compare(body: EvolutionCompareRequest) -> dict[str, Any]:
    return compare_experiments(body.experiment_ids)


@app.get("/api/evolution/objective-grid")
def evolution_objective_grid(n: int = 61) -> dict[str, Any]:
    return objective_grid(n=max(21, min(n, 121)))


@app.get("/api/math/lineage-inventory")
def math_lineage_inventory(
    run: str | None = None, evaluation_status: str | None = None
) -> dict[str, Any]:
    """Read-only OpenEvolve lineage inventory (source not executed)."""
    return lineage_inventory(run_filter=run, eval_filter=evaluation_status)


@app.get("/api/lineage/inventory")
def lineage_inventory_api(
    run: str | None = None, evaluation_status: str | None = None
) -> dict[str, Any]:
    return lineage_inventory(run_filter=run, eval_filter=evaluation_status)


@app.get("/api/lineage/snapshot")
def lineage_snapshot(run: str | None = None, evaluation_status: str | None = None) -> dict[str, Any]:
    inv = lineage_inventory(run_filter=run, eval_filter=evaluation_status)
    return {"inventory": inv, "graph": graph_from_inventory(inv)}


@app.get("/api/lineage/graph")
def lineage_graph_api(
    run: str | None = None, evaluation_status: str | None = None
) -> dict[str, Any]:
    return lineage_graph(run_filter=run, eval_filter=evaluation_status)


@app.get("/api/lineage/historical-attempts/{run}")
def lineage_attempt_history(run: str) -> dict[str, Any]:
    try:
        return historical_attempts(run)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/lineage/programs/{program_id}")
def lineage_program(program_id: str, run: str | None = None, snapshot_id: str | None = None, snapshot_scope: str | None = None) -> dict[str, Any]:
    try:
        data = lineage_get_program(program_id, run=run, snapshot_id=snapshot_id, snapshot_scope=snapshot_scope)
    except SnapshotChanged as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if data is None:
        raise HTTPException(status_code=404, detail="program not found")
    return data


@app.post("/api/sim/run")
def sim_run(body: SimRunRequest) -> dict[str, Any]:
    try:
        return run_trusted_batch(
            episodes=body.episodes,
            max_steps=body.max_steps,
            seed=body.seed,
        )
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/api/sim/status")
def sim_status() -> dict[str, Any]:
    return latest_status()


@app.get("/api/sim/loop")
def sim_loop() -> dict[str, Any]:
    return continuous_loop_status()


@app.post("/api/sim/loop/start")
def sim_loop_start() -> dict[str, Any]:
    return start_continuous_loop(interval_seconds=2.0, max_steps=25, retain_frames=5000)


@app.post("/api/sim/loop/stop")
def sim_loop_stop() -> dict[str, Any]:
    return stop_continuous_loop()


@app.get("/api/sim/trajectory")
def sim_trajectory() -> FileResponse:
    path = SIM_ARTIFACTS / "trajectory.html"
    if not path.is_file():
        raise HTTPException(status_code=404, detail="no trajectory yet")
    return FileResponse(path, media_type="text/html")


@app.post("/api/verify/openspiel")
def verify_openspiel(body: OpenSpielRequest) -> dict[str, Any]:
    try:
        return kuhn_cfr_plus(iterations=body.iterations)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/api/representation/protocol")
def representation_protocol() -> dict[str, Any]:
    return representation.protocol_manifest()


@app.get("/api/representation/experiments")
def representation_experiments() -> dict[str, Any]:
    return {"items": representation.list_experiments(), "inventory_runs_fit": False}


@app.post("/api/representation/run")
def representation_run() -> dict[str, Any]:
    try:
        return representation.run_and_record()
    except ArtifactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/representation/experiments/{experiment_id}")
def representation_experiment(experiment_id: str) -> dict[str, Any]:
    try:
        data = representation.load_experiment(experiment_id)
    except ArtifactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if data is None:
        raise HTTPException(status_code=404, detail="representation experiment not found")
    return data


@app.get("/api/representation/experiments/{experiment_id}/bundle")
def representation_bundle(experiment_id: str) -> dict[str, Any]:
    try:
        bundle = representation.evidence_bundle(experiment_id)
    except ArtifactError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if bundle is None:
        raise HTTPException(status_code=404, detail="representation experiment not found")
    return bundle


@app.get("/api/representation/experiments/{experiment_id}/graph")
def representation_graph(experiment_id: str) -> dict[str, Any]:
    try:
        return representation.evidence_graph(experiment_id)
    except ArtifactError as exc:
        detail = str(exc)
        code = 404 if "not found" in detail else 422
        raise HTTPException(status_code=code, detail=detail) from exc


class ScalarOeStartRequest(BaseModel):
    iterations: int = Field(default=5, ge=1, le=40)
    model: str = Field(default="qwen2.5-coder:7b")
    benchmark: str = Field(default="scalar")
    condition: str = Field(default=CONDITION_EVOLUTIONARY)
    samples: int | None = Field(default=None, ge=1, le=8)


class DiscoverySelectionRequest(BaseModel):
    experiment_id: str | None = None
    benchmark_id: str | None = None
    condition: str | None = None
    run_id: str | None = None
    candidate_id: str | None = None
    evaluation_id: str | None = None
    observation_index: int | None = None
    evidence_seal_id: str | None = None
    knowledge_artifact_id: str | None = None


@app.get("/api/discovery/catalog")
def discovery_catalog() -> dict[str, Any]:
    return discovery_contracts.catalog()


@app.get("/api/discovery/methodology")
def discovery_methodology(experiment_id: str | None = None) -> dict[str, Any]:
    if experiment_id == "computational_composition_generalization_v1":
        return computational_composition.methodology()
    return comparative_experiment.methodology()


@app.get("/api/discovery/comparison")
def discovery_comparison(kind: str | None = None) -> dict[str, Any]:
    if kind == "composition":
        latest = computational_composition.latest_comparison()
    else:
        latest = comparative_experiment.latest_comparison()
    composition_latest = computational_composition.latest_comparison()
    return {
        "items": [latest] if latest else [],
        "latest": latest,
        "composition_latest": composition_latest,
        "sorting_latest": comparative_experiment.latest_comparison(),
    }


@app.get("/api/discovery/knowledge")
def discovery_knowledge_catalog(experiment_id: str | None = None, status: str | None = None) -> dict[str, Any]:
    if experiment_id is None and status is None:
        return computational_knowledge.catalog()
    return {
        "kind": "computational_knowledge_catalog",
        "items": computational_knowledge.list_artifacts(experiment_id=experiment_id, status=status),
        "authority": "evidence_integrity_content_addressed",
    }


@app.get("/api/discovery/knowledge/{knowledge_artifact_id}")
def discovery_knowledge_artifact(knowledge_artifact_id: str) -> dict[str, Any]:
    record = computational_knowledge.get_artifact(knowledge_artifact_id)
    if record is None:
        raise HTTPException(status_code=404, detail="knowledge artifact not found")
    return record


@app.post("/api/discovery/knowledge/seed-references")
def discovery_knowledge_seed_references() -> dict[str, Any]:
    published = computational_knowledge.seed_reference_knowledge()
    return {"published": len(published), "items": [
        {"knowledge_artifact_id": p["knowledge_artifact_id"], "scientific_status": p["scientific_status"]}
        for p in published
    ]}


@app.post("/api/discovery/selection/validate")
def discovery_selection_validate(body: DiscoverySelectionRequest) -> dict[str, Any]:
    try:
        selection = discovery_contracts.validate_selection(body.model_dump())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    available = True
    reason = None
    if selection.get("run_id"):
        from evostrategy.studio import discovery_lifecycle as life

        if life.get_run(selection["run_id"]) is None:
            available = False
            reason = "run_not_found"
            selection["run_id"] = None
            selection["candidate_id"] = None
            selection["evaluation_id"] = None
            selection["evidence_seal_id"] = None
    if selection.get("knowledge_artifact_id"):
        if computational_knowledge.get_artifact(selection["knowledge_artifact_id"]) is None:
            available = False
            reason = "knowledge_artifact_not_found"
            selection["knowledge_artifact_id"] = None
    return {"selection": selection, "available": available, "reason": reason}


@app.get("/api/representation/openevolve/runs")
def scalar_oe_runs(benchmark: str = "scalar", condition: str = CONDITION_EVOLUTIONARY) -> dict[str, Any]:
    """Inventory of allowlisted discovery conditions (evolutionary or LLM sample)."""
    try:
        if condition == CONDITION_LLM_SAMPLE:
            if benchmark == "sorting":
                return comparative_llm_sample.inventory()
            if benchmark == "compression":
                return comparative_compression_sample.inventory()
            if benchmark == "composition":
                return comparative_composition_sample.inventory()
            raise ValueError("llm_sample is only defined for sorting, compression and composition")
        data = scalar_openevolve.inventory(benchmark)
        data["condition"] = CONDITION_EVOLUTIONARY
        return data
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/representation/openevolve/runs/{run_id}")
def scalar_oe_run(run_id: str) -> dict[str, Any]:
    from evostrategy.studio import discovery_lifecycle as life

    data = life.get_run(run_id)
    if data is None:
        raise HTTPException(status_code=404, detail="discovery run not found")
    return data


@app.post("/api/representation/openevolve/run")
def scalar_oe_start(body: ScalarOeStartRequest) -> dict[str, Any]:
    """Launch an allowlisted discovery condition.

    evolutionary → native OpenEvolve. llm_sample → independent chat proposals.
    Does not lift general /api/math/discover HOLD or untrusted policy execution.
    """
    try:
        if body.condition == CONDITION_LLM_SAMPLE:
            samples = body.samples if body.samples is not None else min(body.iterations, 8)
            if body.benchmark == "sorting":
                return comparative_llm_sample.start_run(samples=samples, model=body.model)
            if body.benchmark == "compression":
                return comparative_compression_sample.start_run(samples=samples, model=body.model)
            if body.benchmark == "composition":
                return comparative_composition_sample.start_run(samples=samples, model=body.model)
            raise ValueError("llm_sample is only defined for sorting, compression and composition")
        if body.condition not in (CONDITION_EVOLUTIONARY,):
            raise ValueError("unsupported discovery condition")
        return scalar_openevolve.start_run(
            iterations=body.iterations, model=body.model, benchmark=body.benchmark
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/")
def index() -> Any:
    dist_index = FRONTEND_DIST / "index.html"
    if dist_index.is_file():
        return FileResponse(dist_index)
    # Dev fallback: legacy static shell points operators to Vite.
    legacy = STATIC_DIR / "index.html"
    if legacy.is_file():
        return HTMLResponse(
            "<!doctype html><meta charset=utf-8>"
            "<title>EvoStrategy Studio 0.6</title>"
            "<body style='font-family:system-ui;background:#0f1419;color:#e7eef6;padding:2rem'>"
            "<h1>EvoStrategy Studio 0.6</h1>"
            "<p>Frontend dist not built. Run <code>cd frontend && npm run build</code> "
            "or start Vite: <code>npm run dev</code> → "
            "<a href='http://127.0.0.1:5173' style='color:#3d9cf0'>http://127.0.0.1:5173</a></p>"
            "<p>API health: <a href='/api/health' style='color:#3d9cf0'>/api/health</a></p>"
            "<p>Legacy UI: <a href='/legacy-static/index.html' style='color:#3d9cf0'>/legacy-static/</a></p>"
            "</body>"
        )
    raise HTTPException(status_code=404, detail="Studio UI missing")


if FRONTEND_DIST.is_dir():
    assets = FRONTEND_DIST / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=str(assets)), name="frontend-assets")


def create_app() -> FastAPI:
    return app
