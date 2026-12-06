"""Local Studio endpoints for fixed scalar benchmark campaigns."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from evostrategy.studio import campaigns
from evostrategy.studio.evidence_integrity import ArtifactError

router = APIRouter(prefix="/api/campaigns", tags=["scientific campaigns"])

class Protocol(BaseModel):
    question: str = Field(min_length=1,max_length=1000)
    hypothesis: str = Field(min_length=1,max_length=1000)
    seeds: list[int] = Field(min_length=1,max_length=20)
    maxiter: int = Field(default=10,ge=1,le=40)
    popsize: int = Field(default=12,ge=5,le=15)

@router.get("")
def inventory():
    return {"items":campaigns.inventory()}

@router.post("")
def create(body: Protocol):
    try:
        return campaigns.create(**body.model_dump())
    except ArtifactError as exc:
        raise HTTPException(422,str(exc)) from exc

@router.get("/{cid}")
def inspect(cid: str):
    try:
        return campaigns.inspect(cid)
    except KeyError as exc:
        raise HTTPException(404,"campaign not found") from exc
    except ArtifactError as exc:
        raise HTTPException(422,str(exc)) from exc

@router.post("/{cid}/execute")
def execute(cid: str):
    try:
        return campaigns.execute(cid)
    except KeyError as exc:
        raise HTTPException(404,"campaign not found") from exc
    except ArtifactError as exc:
        raise HTTPException(409,str(exc)) from exc
