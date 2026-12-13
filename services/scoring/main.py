from typing import Literal
from uuid import UUID

from fastapi import FastAPI
from pydantic import BaseModel, Field, StrictInt

app = FastAPI(title="TrustLend scoring service")


class Features(BaseModel):
    avgMonthlyIncomePaise: StrictInt = Field(ge=0)
    incomeStability: float = Field(ge=0, le=1)
    surplusRatio: float
    lowBalanceDays: StrictInt = Field(ge=0)


class ScoreRequest(BaseModel):
    applicantId: UUID
    features: Features


class Reason(BaseModel):
    feature: str
    direction: Literal["up", "down"]
    impact: float


class ScoreResponse(BaseModel):
    applicantId: UUID
    score: int
    riskBand: Literal["low", "medium", "high"]
    confidence: float
    reasons: list[Reason]


@app.get("/health")
def health():
    return {"status": "ok", "service": "scoring"}


@app.post("/score", response_model=ScoreResponse)
def score(request: ScoreRequest):
    # Stub: hard-coded answer in the final shape. The real model replaces this later.
    return ScoreResponse(
        applicantId=request.applicantId,
        score=720,
        riskBand="medium",
        confidence=0.82,
        reasons=[
            Reason(feature="incomeStability", direction="up", impact=0.18),
            Reason(feature="lowBalanceDays", direction="down", impact=0.07),
        ],
    )