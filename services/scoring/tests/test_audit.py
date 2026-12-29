import re
from uuid import UUID

import httpx
from fastapi.testclient import TestClient

import audit
from auth_helpers import auth_headers
from main import app

APPLICANT_ID = "3f2b8c1e-5a47-4d6b-9c3e-1a2b3c4d5e6f"
SCORE_BODY = {
    "applicantId": APPLICANT_ID,
    "features": {
        "avgMonthlyIncomePaise": 5000000,
        "incomeStability": 0.8,
        "surplusRatio": 0.3,
        "lowBalanceDays": 2,
    },
}


def test_emit_posts_the_event_with_the_service_key(fake_audit, monkeypatch):
    monkeypatch.setenv("REVIEW_AUDIT_URL", "http://audit.test")
    monkeypatch.setenv("AUDIT_SERVICE_KEY", "secret-key")
    assert audit.emit_audit_event("score.computed", "corr-1", {"confidence": 0.8}) is True

    assert len(fake_audit) == 1
    call = fake_audit[0]
    assert call["url"] == "http://audit.test/audit/events"
    assert call["headers"]["X-Service-Key"] == "secret-key"
    assert call["timeout"] == 8
    body = call["json"]
    UUID(body["eventId"])
    assert body["service"] == "scoring"
    assert body["action"] == "score.computed"
    assert body["actorId"] is None
    assert body["correlationId"] == "corr-1"
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z", body["occurredAt"])
    assert body["payload"] == {"confidence": 0.8}


def test_emit_tries_three_times_then_gives_up(monkeypatch):
    attempts = []

    def failing_post(url, **kwargs):
        attempts.append(url)
        return httpx.Response(503)

    monkeypatch.setattr("audit.httpx.post", failing_post)
    assert audit.emit_audit_event("score.computed", "corr-1", {}) is False
    assert len(attempts) == 3


def test_emit_never_raises_on_network_errors(monkeypatch):
    def broken_post(url, **kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr("audit.httpx.post", broken_post)
    assert audit.emit_audit_event("score.computed", "corr-1", {}) is False


def test_score_emits_an_audit_event(fake_audit):
    client = TestClient(app, headers=auth_headers())
    response = client.post(
        "/score", json=SCORE_BODY, headers={"X-Correlation-Id": "corr-42"}
    )
    assert response.status_code == 200
    assert len(fake_audit) == 1
    body = fake_audit[0]["json"]
    assert body["action"] == "score.computed"
    assert body["correlationId"] == "corr-42"
    assert body["payload"]["applicantId"] == APPLICANT_ID
    assert body["payload"]["riskBand"] == response.json()["riskBand"]
    assert body["payload"]["confidence"] == response.json()["confidence"]


def test_audit_failure_does_not_break_score(monkeypatch):
    def broken_post(url, **kwargs):
        raise httpx.ConnectError("down")

    monkeypatch.setattr("audit.httpx.post", broken_post)
    client = TestClient(app, headers=auth_headers())
    assert client.post("/score", json=SCORE_BODY).status_code == 200