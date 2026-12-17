import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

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
            {"feature": "incomeStability", "direction": "up", "impact": 0.18},
            {"feature": "lowBalanceDays", "direction": "down", "impact": 0.07},
        ],
    }


def test_score_rejects_invalid_body():
    response = client.post("/score", json={"applicantId": "not-a-uuid"})
    assert response.status_code == 422


def test_features_endpoint_computes_from_transactions():
    # Same hand-worked example as the unit tests: income 100000 (Jan) and 60000 (Feb),
    # average 80000, stability 1 - 20000/80000 = 0.75, debits 135000 so surplus = 25000/160000,
    # and two closing balances at or below 50000.
    body = {
        "transactions": [
            {"date": "2026-01-05", "amountPaise": 100000, "balancePaise": 120000, "category": "salary"},
            {"date": "2026-01-10", "amountPaise": -40000, "balancePaise": 80000, "category": "rent"},
            {"date": "2026-01-20", "amountPaise": -30000, "balancePaise": 50000, "category": "groceries"},
            {"date": "2026-02-03", "amountPaise": 60000, "balancePaise": 110000, "category": "gig_income"},
            {"date": "2026-02-12", "amountPaise": -20000, "balancePaise": 90000, "category": "groceries"},
            {"date": "2026-02-25", "amountPaise": -45000, "balancePaise": 45000, "category": "groceries"},
        ]
    }
    response = client.post("/features", json=body)
    assert response.status_code == 200
    result = response.json()
    assert result["avgMonthlyIncomePaise"] == 80000
    assert result["incomeStability"] == pytest.approx(0.75)
    assert result["surplusRatio"] == pytest.approx(0.15625)
    assert result["lowBalanceDays"] == 2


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
    bad_date = {"date": "not-a-date", "amountPaise": 100, "balancePaise": 100, "category": "salary"}
    float_money = {"date": "2026-01-05", "amountPaise": 100.5, "balancePaise": 100, "category": "salary"}
    assert client.post("/features", json={"transactions": [bad_date]}).status_code == 422
    assert client.post("/features", json={"transactions": [float_money]}).status_code == 422

def test_features_endpoint_rejects_newest_first_statement():
    body = {
        "transactions": [
            {"date": "2026-02-03", "amountPaise": 60000, "balancePaise": 110000, "category": "gig_income"},
            {"date": "2026-01-05", "amountPaise": 100000, "balancePaise": 120000, "category": "salary"},
        ]
    }
    response = client.post("/features", json=body)
    assert response.status_code == 422
    assert "oldest first" in response.json()["detail"]    