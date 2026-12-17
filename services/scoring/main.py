import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, StrictInt

from features import compute_features

app = FastAPI(title="TrustLend scoring service")

logger = logging.getLogger("scoring")

CORRELATION_HEADER = "X-Correlation-Id"


def get_correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", None) or str(uuid.uuid4())


def error_response(request: Request, status_code: int, code: str, message: str) -> JSONResponse:
    correlation_id = get_correlation_id(request)
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "correlationId": correlation_id}},
        headers={CORRELATION_HEADER: correlation_id},
    )


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    # Use the caller's id if there is one, otherwise create one.
    request.state.correlation_id = request.headers.get(CORRELATION_HEADER) or str(uuid.uuid4())
    response = await call_next(request)
    response.headers[CORRELATION_HEADER] = request.state.correlation_id
    return response


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    details = "; ".join(
        f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
        for error in exc.errors()
    )
    return error_response(request, 400, "VALIDATION_ERROR", details)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(request: Request, exc: StarletteHTTPException):
    # Unknown routes arrive here as 404.
    if exc.status_code == 404:
        return error_response(request, 404, "NOT_FOUND", "Route not found")
    if exc.status_code in (400, 422):
        return error_response(request, 400, "VALIDATION_ERROR", str(exc.detail))
    return error_response(request, exc.status_code, "HTTP_ERROR", str(exc.detail))


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error, correlationId=%s", get_correlation_id(request))
    return error_response(request, 500, "INTERNAL_ERROR", "Unexpected error")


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
    return compute_features(transactions)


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


def test_bad_body_returns_standard_error():
    response = client.post("/score", json={"applicantId": "not-a-uuid"})
    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "VALIDATION_ERROR"
    assert error["message"]
    assert error["correlationId"] == response.headers["X-Correlation-Id"]


def test_unknown_route_returns_not_found():
    response = client.get("/no-such-route")
    assert response.status_code == 404
    error = response.json()["error"]
    assert error["code"] == "NOT_FOUND"
    assert error["correlationId"] == response.headers["X-Correlation-Id"]


def test_correlation_id_from_request_is_returned_in_header():
    response = client.get("/health", headers={"X-Correlation-Id": "abc-123"})
    assert response.headers["X-Correlation-Id"] == "abc-123"


def test_correlation_id_is_created_when_missing():
    response = client.get("/health")
    uuid.UUID(response.headers["X-Correlation-Id"])  # raises if it is not a UUID


def test_error_body_uses_the_request_correlation_id():
    response = client.post(
        "/score", json={"applicantId": "bad"}, headers={"X-Correlation-Id": "abc-123"}
    )
    assert response.headers["X-Correlation-Id"] == "abc-123"
    assert response.json()["error"]["correlationId"] == "abc-123"


def test_unexpected_error_returns_standard_body(monkeypatch):
    def boom(_transactions):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr("main.compute_features", boom)
    # raise_server_exceptions=False lets the test see the 500 instead of re-raising it
    safe_client = TestClient(app, raise_server_exceptions=False)
    body = {
        "transactions": [
            {"date": "2026-01-05", "amountPaise": 100, "balancePaise": 100, "category": "salary"}
        ]
    }
    response = safe_client.post("/features", json=body)
    assert response.status_code == 500
    error = response.json()["error"]
    assert error["code"] == "INTERNAL_ERROR"
    assert "secret" not in error["message"]
    assert error["correlationId"] == response.headers["X-Correlation-Id"]