"""FastAPI routes for the geospatial maritime laboratory."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from evostrategy.studio.geo.maritime_lab import get_lab

router = APIRouter(prefix="/api/geo", tags=["geospatial"])


class GeoConfig(BaseModel):
    seed: int = Field(default=42, ge=0, le=1_000_000)
    population: int = Field(default=80, ge=1, le=500)
    max_steps: int = Field(default=600, ge=10, le=5000)


class SeekRequest(BaseModel):
    frame_index: int = Field(ge=0)


@router.get("/state")
def geo_state() -> dict[str, Any]:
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


@router.post("/seek")
def geo_seek(body: SeekRequest) -> dict[str, Any]:
    return get_lab().seek_frame(body.frame_index)


@router.get("/particle/{particle_id}")
def geo_particle(particle_id: str) -> dict[str, Any]:
    data = get_lab().particle(particle_id)
    if data is None:
        raise HTTPException(status_code=404, detail="particle not found")
    return data


@router.get("/model")
def geo_model() -> dict[str, Any]:
    lab = get_lab()
    meta = lab.state()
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
        )
        if k in meta
    }
