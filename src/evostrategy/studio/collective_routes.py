"""Explicit bounded computation for the abstract collective estimation game."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Literal
from evostrategy.studio.collective_game import simulate, ROUNDS
from evostrategy.studio.collective_diversity import Condition, study, compare

router = APIRouter(prefix="/api/collective", tags=["collective estimation"])


class GameRequest(BaseModel):
    seed: int = Field(default=42, ge=0, le=2**32-1)
    actions: list[Literal["discuss","reveal"]] = Field(default_factory=list, max_length=ROUNDS)


@router.post("/simulate")
def game(body: GameRequest) -> dict:
    try:
        return simulate(body.seed, body.actions)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class StudyRequest(GameRequest):
    condition: Condition = "homogeneous"


@router.post("/study")
def run_study(body: StudyRequest) -> dict:
    try:
        return study(body.seed,body.actions,body.condition)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc


@router.post("/compare")
def compare_studies(body: GameRequest) -> dict:
    try:
        return compare(body.seed,body.actions)
    except ValueError as exc:
        raise HTTPException(status_code=422,detail=str(exc)) from exc
