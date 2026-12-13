import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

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