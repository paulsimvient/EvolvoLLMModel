"""FastAPI routes for geospatial maritime sessions and scientific competition."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from evostrategy.studio.geo.competition import run_competition
from evostrategy.studio.geo.maritime_lab import get_lab, start_geo_runner
from evostrategy.studio.geo.sessions import session_store

router = APIRouter(prefix="/api/geo", tags=["geospatial"])


class GeoConfig(BaseModel):
    seed: int = Field(default=42, ge=0, le=1_000_000)
    population: int = Field(default=80, ge=1, le=500)
    max_steps: int = Field(default=600, ge=10, le=5000)


class SeekRequest(BaseModel):
    frame_index: int = Field(ge=0)


class CompetitionRequest(BaseModel):
    n_obs: int = Field(default=24, ge=4, le=200)
    forecast_horizon_s: float = Field(default=1800.0, ge=60.0, le=86400.0)
    obs_seed: int = Field(default=0, ge=0)


def _session_or_404(session_id: str):
    try:
        return session_store().get(session_id)
    except KeyError as e:
        raise HTTPException(status_code=404, detail="session not found") from e


# ---- Legacy singleton (compat) -------------------------------------------------

@router.get("/state")
def geo_state() -> dict[str, Any]:
    """Read-only. Does not advance the simulation clock."""
    start_geo_runner()
    return get_lab().state()


@router.post("/reset")
def geo_reset(body: GeoConfig) -> dict[str, Any]:
    return get_lab().reset(
        seed=body.seed, population=body.population, max_steps=body.max_steps
    )


@router.post("/play")
def geo_play() -> dict[str, Any]:
    lab = get_lab()
    lab.play()
    return lab.state()


@router.post("/pause")
def geo_pause() -> dict[str, Any]:
    lab = get_lab()
    lab.pause()
    return lab.state()


@router.post("/step")
def geo_step(n: int = 1) -> dict[str, Any]:
    return get_lab().step(n=max(1, min(n, 50)))


@router.post("/tick")
def geo_tick() -> dict[str, Any]:
    """Advance one step if playing; otherwise return current state unchanged."""
    lab = get_lab()
    lab.tick_if_playing()
    return lab.state()


@router.post("/seek")
def geo_seek(body: SeekRequest) -> dict[str, Any]:
    result = get_lab().seek_frame(body.frame_index)
    if result.get("error") == "observation_unavailable":
        raise HTTPException(status_code=404, detail=result)
    return result


@router.get("/particle/{particle_id}")
def geo_particle(particle_id: str) -> dict[str, Any]:
    data = get_lab().particle(particle_id)
    if data is None:
        raise HTTPException(status_code=404, detail="particle not found")
    return data


@router.get("/model")
def geo_model() -> dict[str, Any]:
    meta = get_lab().state()
    return {
        k: meta[k]
        for k in (
            "model_id",
            "model_assumptions",
            "parameters",
            "units",
            "environmental_data",
            "known_limitations",
            "crs_render",
            "crs_compute",
            "study_center",
            "coupled_to_openevolve",
            "experiment_id",
        )
        if k in meta
    }


@router.post("/competition")
def geo_competition(body: CompetitionRequest) -> dict[str, Any]:
    return run_competition(
        get_lab(),
        n_obs=body.n_obs,
        forecast_horizon_s=body.forecast_horizon_s,
        obs_seed=body.obs_seed,
    )


# ---- Independent sessions ------------------------------------------------------

@router.post("/sessions")
def create_session(body: GeoConfig) -> dict[str, Any]:
    rec = session_store().create(
        seed=body.seed, population=body.population, max_steps=body.max_steps
    )
    state = rec.lab.state()
    return {"session_id": rec.session_id, "state": state}


@router.get("/sessions")
def list_sessions() -> dict[str, Any]:
    return {"session_ids": session_store().list_ids(), **session_store().stats()}


@router.get("/sessions/{session_id}/state")
def session_state(session_id: str) -> dict[str, Any]:
    """Read-only presentation. Does not advance the session clock."""
    rec = _session_or_404(session_id)
    return {"session_id": session_id, **rec.lab.state()}


@router.post("/sessions/{session_id}/tick")
def session_tick(session_id: str) -> dict[str, Any]:
    """Advance one step if the session is playing."""
    rec = _session_or_404(session_id)
    rec.lab.tick_if_playing()
    return {"session_id": session_id, **rec.lab.state()}


@router.post("/sessions/{session_id}/reset")
def session_reset(session_id: str, body: GeoConfig) -> dict[str, Any]:
    rec = _session_or_404(session_id)
    state = rec.lab.reset(
        seed=body.seed, population=body.population, max_steps=body.max_steps
    )
    rec.competition = {}
    return {"session_id": session_id, **state}


@router.post("/sessions/{session_id}/play")
def session_play(session_id: str) -> dict[str, Any]:
    rec = _session_or_404(session_id)
    rec.lab.play()
    return {"session_id": session_id, **rec.lab.state()}


@router.post("/sessions/{session_id}/pause")
def session_pause(session_id: str) -> dict[str, Any]:
    rec = _session_or_404(session_id)
    rec.lab.pause()
    return {"session_id": session_id, **rec.lab.state()}


@router.post("/sessions/{session_id}/step")
def session_step(session_id: str, n: int = 1) -> dict[str, Any]:
    rec = _session_or_404(session_id)
    state = rec.lab.step(n=max(1, min(n, 50)))
    return {"session_id": session_id, **state}


@router.post("/sessions/{session_id}/seek")
def session_seek(session_id: str, body: SeekRequest) -> dict[str, Any]:
    rec = _session_or_404(session_id)
    frame = rec.lab.seek_frame(body.frame_index)
    if frame.get("error") == "observation_unavailable":
        raise HTTPException(status_code=404, detail=frame)
    return {"session_id": session_id, **frame}


@router.get("/sessions/{session_id}/particle/{particle_id}")
def session_particle(session_id: str, particle_id: str) -> dict[str, Any]:
    rec = _session_or_404(session_id)
    data = rec.lab.particle(particle_id)
    if data is None:
        raise HTTPException(status_code=404, detail="particle not found")
    return {"session_id": session_id, **data}


@router.post("/sessions/{session_id}/competition")
def session_competition(session_id: str, body: CompetitionRequest) -> dict[str, Any]:
    rec = _session_or_404(session_id)
    result = run_competition(
        rec.lab,
        n_obs=body.n_obs,
        forecast_horizon_s=body.forecast_horizon_s,
        obs_seed=body.obs_seed,
    )
    rec.competition = result
    return {"session_id": session_id, **result}


@router.delete("/sessions/{session_id}")
def delete_session(session_id: str) -> dict[str, Any]:
    session_store().delete(session_id)
    return {"deleted": session_id}
