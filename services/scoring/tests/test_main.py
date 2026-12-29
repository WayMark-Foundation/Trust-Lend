
import uuid
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from main import app
from auth_helpers import auth_headers


client = TestClient(app, headers=auth_headers())

APPLICANT_ID = "3f2b8c1e-5a47-4d6b-9c3e-1a2b3c4d5e6f"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "scoring"}


def test_score_returns_stub_in_final_shape():
    body = {
        "applicantId": APPLICANT_ID,
        "features": {
            "avgMonthlyIncomePaise": 5000000,
            "incomeStability": 0.8,
            "surplusRatio": 0.3,
            "lowBalanceDays": 2,
        },
    }

    response = client.post("/score", json=body)

    assert response.status_code == 200
    assert response.json() == {
        "applicantId": APPLICANT_ID,
        "score": 720,
        "riskBand": "medium",
        "confidence": 0.82,
        "reasons": [
            {
                "feature": "incomeStability",
                "direction": "up",
                "impact": 0.18,
            },
            {
                "feature": "lowBalanceDays",
                "direction": "down",
                "impact": 0.07,
            },
        ],
    }


def test_score_rejects_invalid_body():
    response = client.post("/score", json={"applicantId": "not-a-uuid"})

    assert response.status_code == 400


def test_features_endpoint_computes_from_transactions():
    # Same hand-worked example as the unit tests:
    # income 100000 (Jan) and 60000 (Feb),
    # average 80000, stability 1 - 20000/80000 = 0.75,
    # debits 135000 so surplus = 25000/160000,
    # and 15 low-balance days once quiet days carry
    # the last closing balance forward.

    body = {
        "transactions": [
            {
                "date": "2026-01-05",
                "amountPaise": 100000,
                "balancePaise": 120000,
                "category": "salary",
            },
            {
                "date": "2026-01-10",
                "amountPaise": -40000,
                "balancePaise": 80000,
                "category": "rent",
            },
            {
                "date": "2026-01-20",
                "amountPaise": -30000,
                "balancePaise": 50000,
                "category": "groceries",
            },
            {
                "date": "2026-02-03",
                "amountPaise": 60000,
                "balancePaise": 110000,
                "category": "gig_income",
            },
            {
                "date": "2026-02-12",
                "amountPaise": -20000,
                "balancePaise": 90000,
                "category": "groceries",
            },
            {
                "date": "2026-02-25",
                "amountPaise": -45000,
                "balancePaise": 45000,
                "category": "groceries",
            },
        ]
    }

    response = client.post("/features", json=body)

    assert response.status_code == 200

    result = response.json()

    assert result["avgMonthlyIncomePaise"] == 80000
    assert result["incomeStability"] == pytest.approx(0.75)
    assert result["surplusRatio"] == pytest.approx(0.15625)
    assert result["lowBalanceDays"] == 15


def test_features_endpoint_empty_list_returns_zeros():
    response = client.post("/features", json={"transactions": []})

    assert response.status_code == 200

    assert response.json() == {
        "avgMonthlyIncomePaise": 0,
        "incomeStability": 0.0,
        "surplusRatio": 0.0,
        "lowBalanceDays": 0,
    }


def test_features_endpoint_rejects_invalid_transaction():
    bad_date = {
        "date": "not-a-date",
        "amountPaise": 100,
        "balancePaise": 100,
        "category": "salary",
    }

    float_money = {
        "date": "2026-01-05",
        "amountPaise": 100.5,
        "balancePaise": 100,
        "category": "salary",
    }

    assert client.post(
        "/features",
        json={"transactions": [bad_date]},
    ).status_code == 400

    assert client.post(
        "/features",
        json={"transactions": [float_money]},
    ).status_code == 400


def test_features_endpoint_rejects_newest_first_statement():
    body = {
        "transactions": [
            {
                "date": "2026-02-03",
                "amountPaise": 60000,
                "balancePaise": 110000,
                "category": "gig_income",
            },
            {
                "date": "2026-01-05",
                "amountPaise": 100000,
                "balancePaise": 120000,
                "category": "salary",
            },
        ]
    }

    response = client.post("/features", json=body)

    assert response.status_code == 400

    error = response.json()["error"]

    assert error["code"] == "VALIDATION_ERROR"
    assert "oldest first" in error["message"]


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
    response = client.get(
        "/health",
        headers={"X-Correlation-Id": "abc-123"},
    )

    assert response.headers["X-Correlation-Id"] == "abc-123"


def test_correlation_id_is_created_when_missing():
    response = client.get("/health")

    uuid.UUID(response.headers["X-Correlation-Id"])


def test_error_body_uses_the_request_correlation_id():
    response = client.post(
        "/score",
        json={"applicantId": "bad"},
        headers={"X-Correlation-Id": "abc-123"},
    )

    assert response.headers["X-Correlation-Id"] == "abc-123"
    assert response.json()["error"]["correlationId"] == "abc-123"


def test_unexpected_error_returns_standard_body(monkeypatch):
    def boom(_transactions):
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr("main.compute_features", boom)

    # raise_server_exceptions=False lets the test see the 500
    # instead of re-raising the exception.
    safe_client = TestClient(
        app,
        raise_server_exceptions=False,
        headers=auth_headers(),
    )

    body = {
        "transactions": [
            {
                "date": "2026-01-05",
                "amountPaise": 100,
                "balancePaise": 100,
                "category": "salary",
            }
        ]
    }

    response = safe_client.post("/features", json=body)

    assert response.status_code == 500

    error = response.json()["error"]

    assert error["code"] == "INTERNAL_ERROR"
    assert "secret" not in error["message"]
    assert error["correlationId"] == response.headers["X-Correlation-Id"]
