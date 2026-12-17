
import datetime
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StrictInt

from features import UnsortedTransactionsError, compute_features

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


class Transaction(BaseModel):
    date: datetime.date
    amountPaise: StrictInt
    balancePaise: StrictInt
    category: str


class FeaturesRequest(BaseModel):
    transactions: list[Transaction]


@app.get("/health")
def health():
    return {"status": "ok", "service": "scoring"}


@app.post("/features", response_model=Features)
def features_from_transactions(request: FeaturesRequest):
    transactions = [tx.model_dump(mode="json") for tx in request.transactions]
    try:
        return compute_features(transactions)
    except UnsortedTransactionsError as error:
        raise HTTPException(status_code=422, detail=str(error))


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
