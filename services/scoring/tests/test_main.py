
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "ml"))

import numpy as np
import joblib
import pytest
import main
import train

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

APPLICANT_ID = "3f2b8c1e-5a47-4d6b-9c3e-1a2b3c4d5e6f"

FEATURE_NAMES = {
    "avgMonthlyIncomePaise",
    "incomeStability",
    "surplusRatio",
    "lowBalanceDays",
}

STRONG = {
    "avgMonthlyIncomePaise": 8_000_000,
    "incomeStability": 0.95,
    "surplusRatio": 0.5,
    "lowBalanceDays": 0,
}

WEAK = {
    "avgMonthlyIncomePaise": 800_000,
    "incomeStability": 0.2,
    "surplusRatio": -0.3,
    "lowBalanceDays": 40,
}


@pytest.fixture(scope="session")
def small_model_path(tmp_path_factory):
    model, _auc, _rate = train.train_model(rows=1500)
    path = tmp_path_factory.mktemp("model") / "model.joblib"
    train.save_model(model, path)
    return path


@pytest.fixture
def small_model(small_model_path, monkeypatch):
    monkeypatch.setattr(main, "MODEL_PATH", small_model_path)
    monkeypatch.setattr(main, "_state", None)


def post_score(features):
    return client.post(
        "/score",
        json={"applicantId": APPLICANT_ID, "features": features},
    )


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "scoring"}


def test_score_response_shape(small_model):
    response = post_score(STRONG)
    assert response.status_code == 200

    body = response.json()

    assert body["applicantId"] == APPLICANT_ID
    assert isinstance(body["score"], int) and 300 <= body["score"] <= 900
    assert body["riskBand"] in {"low", "medium", "high"}
    assert 0.5 <= body["confidence"] <= 1.0
    assert len(body["reasons"]) == 3

    for reason in body["reasons"]:
        assert reason["feature"] in FEATURE_NAMES
        assert reason["direction"] in {"up", "down"}
        assert reason["impact"] >= 0

    impacts = [reason["impact"] for reason in body["reasons"]]
    assert impacts == sorted(impacts, reverse=True)


def test_strong_profile_scores_higher_than_weak(small_model):
    strong = post_score(STRONG).json()
    weak = post_score(WEAK).json()

    assert strong["score"] > weak["score"]


def test_needs_review_is_absent_when_confident(small_model):
    assert "needsReview" not in post_score(STRONG).json()


def test_needs_review_is_added_when_confidence_is_low(small_model, monkeypatch):
    class Unsure:
        def predict_proba(self, row):
            return np.array([[0.45, 0.55]])

    monkeypatch.setitem(main.get_state(), "model", Unsure())

    body = post_score(STRONG).json()

    assert body["confidence"] == pytest.approx(0.55)
    assert body["needsReview"] is True


def test_missing_model_file_gives_a_clear_error(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "MODEL_PATH", tmp_path / "missing.joblib")
    monkeypatch.setattr(main, "_state", None)

    with pytest.raises(RuntimeError, match="python ml/train.py"):
        main.get_state()


def test_score_rejects_invalid_body():
    response = client.post("/score", json={"applicantId": "not-a-uuid"})
    assert response.status_code == 422


def test_features_endpoint_computes_from_transactions():
    # Same hand-worked example as the unit tests: income 100000 (Jan) and 60000 (Feb),
    # average 80000, stability 1 - 20000/80000 = 0.75, debits 135000 so surplus = 25000/160000,
    # and two closing balances at or below 50000.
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

    assert client.post("/features", json={"transactions": [bad_date]}).status_code == 422
    assert client.post("/features", json={"transactions": [float_money]}).status_code == 422
