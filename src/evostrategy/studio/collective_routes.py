"""Explicit bounded computation for the abstract collective estimation game."""
from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from evostrategy.studio import collective_archive
from evostrategy.studio.sensing_benchmark import record_protocol
from evostrategy.studio.evidence_integrity import ArtifactError, canonical_bytes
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


@router.get("/validation/reports")
def validation_inventory() -> dict:
    return collective_archive.inventory()


def _report(report_id: str) -> dict:
    try:
        r=collective_archive.load(report_id)
    except ArtifactError as exc:
        raise HTTPException(422,detail=str(exc)) from exc
    if r is None:
        raise HTTPException(404,detail="recorded validation report not found")
    return r


@router.get("/validation/reports/{report_id}")
def validation_overview(report_id: str) -> dict:
    return collective_archive.overview(_report(report_id))


@router.get("/validation/reports/{report_id}/trial")
def validation_trial(report_id: str,schedule: str,condition: str,seed: int) -> dict:
    t=collective_archive.trial(_report(report_id),schedule,condition,seed)
    if t is None:
        raise HTTPException(404,detail="recorded trial not found")
    return t


@router.get("/validation/reports/{report_id}/download")
def validation_download(report_id: str) -> Response:
    return Response(canonical_bytes(_report(report_id)),media_type="application/json",
                    headers={"Content-Disposition":f'attachment; filename="{report_id}.json"'})


@router.post("/sensing-benchmark")
def sensing_benchmark() -> dict:
    """Explicit fixed offline measurement experiment; never actuates hardware."""
    return record_protocol()
