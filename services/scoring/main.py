
import logging
import uuid
import datetime

from typing import Annotated, Literal
from uuid import UUID

from fastapi import (
    BackgroundTasks,
    Depends,
    FastAPI,
    HTTPException,
    Request,
)
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from pydantic import BaseModel, BeforeValidator, Field, StrictInt

from audit import emit_audit_event
from security import ApiError, require_lending_service
from features import UnsortedTransactionsError, compute_features


app = FastAPI(title="TrustLend scoring service")

logger = logging.getLogger("scoring")

CORRELATION_HEADER = "X-Correlation-Id"


def get_correlation_id(request: Request) -> str:
    return getattr(request.state, "correlation_id", None) or str(uuid.uuid4())


def error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
) -> JSONResponse:
    correlation_id = get_correlation_id(request)

    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "correlationId": correlation_id,
            }
        },
        headers={CORRELATION_HEADER: correlation_id},
    )


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    # Use the caller's id if there is one, otherwise create one.
    request.state.correlation_id = (
        request.headers.get(CORRELATION_HEADER) or str(uuid.uuid4())
    )

    response = await call_next(request)
    response.headers[CORRELATION_HEADER] = request.state.correlation_id

    return response


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
):
    details = "; ".join(
        f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
        for error in exc.errors()
    )

    return error_response(request, 400, "VALIDATION_ERROR", details)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(
    request: Request,
    exc: StarletteHTTPException,
):
    # Unknown routes arrive here as 404.
    if exc.status_code == 404:
        return error_response(request, 404, "NOT_FOUND", "Route not found")

    if exc.status_code in (400, 422):
        return error_response(
            request,
            400,
            "VALIDATION_ERROR",
            str(exc.detail),
        )

    return error_response(
        request,
        exc.status_code,
        "HTTP_ERROR",
        str(exc.detail),
    )


@app.exception_handler(ApiError)
async def api_error_handler(request: Request, exc: ApiError):
    return error_response(
        request,
        exc.status_code,
        exc.code,
        exc.message,
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(request: Request, exc: Exception):
    logger.exception(
        "Unhandled error, correlationId=%s",
        get_correlation_id(request),
    )

    return error_response(
        request,
        500,
        "INTERNAL_ERROR",
        "Unexpected error",
    )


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


def _to_date(value):
    """Accept YYYY-MM-DD or a full ISO timestamp such as 2026-06-01T09:30:00Z."""

    if isinstance(value, str):
        try:
            return datetime.date.fromisoformat(value)
        except ValueError:
            pass

        try:
            parsed = datetime.datetime.fromisoformat(value)
        except ValueError:
            return value  # Not a date or timestamp: Pydantic raises the usual 422.

        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(datetime.timezone.utc)

        return parsed.date()

    return value


IsoDate = Annotated[datetime.date, BeforeValidator(_to_date)]


class Transaction(BaseModel):
    date: IsoDate
    amountPaise: StrictInt
    balancePaise: StrictInt
    category: str


class FeaturesRequest(BaseModel):
    transactions: list[Transaction]


@app.get("/health")
def health():
    return {"status": "ok", "service": "scoring"}


@app.post(
    "/features",
    response_model=Features,
    dependencies=[Depends(require_lending_service)],
)
def features_from_transactions(request: FeaturesRequest):
    transactions = [
        tx.model_dump(mode="json")
        for tx in request.transactions
    ]

    try:
        return compute_features(transactions)

    except UnsortedTransactionsError as error:
        raise HTTPException(status_code=422, detail=str(error))


@app.post(
    "/score",
    response_model=ScoreResponse,
    dependencies=[Depends(require_lending_service)],
)
def score(
    request: ScoreRequest,
    http_request: Request,
    background_tasks: BackgroundTasks,
):
    # Stub: hard-coded answer in the final shape.
    # The real model replaces this later.
    result = ScoreResponse(
        applicantId=request.applicantId,
        score=720,
        riskBand="medium",
        confidence=0.82,
        reasons=[
            Reason(
                feature="incomeStability",
                direction="up",
                impact=0.18,
            ),
            Reason(
                feature="lowBalanceDays",
                direction="down",
                impact=0.07,
            ),
        ],
    )

    background_tasks.add_task(
        emit_audit_event,
        "score.computed",
        get_correlation_id(http_request),
        {
            "applicantId": str(request.applicantId),
            "riskBand": result.riskBand,
            "confidence": result.confidence,
        },
    )

    return result
