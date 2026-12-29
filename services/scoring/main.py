
import datetime
from typing import Literal
from uuid import UUID
from pathlib import Path

import joblib
import numpy as np
import shap

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, StrictInt

from features import compute_features

app = FastAPI(title="TrustLend scoring service")


# Load the model lazily on first use.
# Only load model files you trained yourself, because joblib files are pickles.
MODEL_PATH = Path(__file__).resolve().parent / "model" / "model.joblib"
_state: dict | None = None


def get_state() -> dict:
    """Load the model on first use, so importing main never needs the model file."""
    global _state

    if _state is None:
        if not MODEL_PATH.exists():
            raise RuntimeError("Model file not found. Run: python ml/train.py")

        bundle = joblib.load(MODEL_PATH)

        _state = {
            "model": bundle["model"],
            "features": bundle["features"],
            "explainer": shap.TreeExplainer(bundle["model"]),
        }

    return _state


# Choices to confirm with the team: where the risk bands start.
LOW_RISK_BELOW = 0.15
MEDIUM_RISK_BELOW = 0.40
NEEDS_REVIEW_BELOW = 0.6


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
    needsReview: bool | None = None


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
    return compute_features(transactions)


def _risk_band(p_default: float) -> str:
    if p_default < LOW_RISK_BELOW:
        return "low"
    if p_default < MEDIUM_RISK_BELOW:
        return "medium"
    return "high"


def _top_reasons(row: np.ndarray, count: int = 3) -> list[Reason]:
    state = get_state()

    values = state["explainer"].shap_values(row)

    if isinstance(values, list):  # some SHAP versions return one array per class
        values = values[-1]

    values = np.asarray(values)

    if values.ndim == 3:
        values = values[:, :, -1]

    contributions = values[0]

    order = np.argsort(-np.abs(contributions))[:count]

    return [
        Reason(
            feature=state["features"][i],
            # Positive SHAP raises default risk, so it pushes the score down.
            direction="down" if contributions[i] > 0 else "up",
            impact=round(float(abs(contributions[i])), 4),
        )
        for i in order
    ]


@app.post(
    "/score",
    response_model=ScoreResponse,
    response_model_exclude_none=True,
)
def score(request: ScoreRequest):
    state = get_state()

    values = request.features.model_dump()
    row = np.array(
        [[values[name] for name in state["features"]]],
        dtype=float,
    )

    p_default = float(state["model"].predict_proba(row)[0][1])
    confidence = max(p_default, 1 - p_default)

    return ScoreResponse(
        applicantId=request.applicantId,
        score=round(300 + 600 * (1 - p_default)),
        riskBand=_risk_band(p_default),
        confidence=round(confidence, 4),
        reasons=_top_reasons(row),
        needsReview=True if confidence < NEEDS_REVIEW_BELOW else None,
    )
