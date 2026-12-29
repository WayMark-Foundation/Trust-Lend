import jwt
from fastapi.testclient import TestClient

from auth_helpers import OTHER_PRIVATE_PEM, auth_headers, make_token
from main import app

client = TestClient(app)  # no default token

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


def post_score(headers=None):
    return client.post("/score", json=SCORE_BODY, headers=headers)


def assert_error(response, status, code):
    assert response.status_code == status
    error = response.json()["error"]
    assert error["code"] == code
    assert error["correlationId"] == response.headers["X-Correlation-Id"]


def test_health_is_open():
    assert client.get("/health").status_code == 200


def test_no_token_is_401():
    assert_error(post_score(), 401, "UNAUTHORIZED")
    assert_error(client.post("/features", json={"transactions": []}), 401, "UNAUTHORIZED")


def test_missing_token_wins_over_bad_body():
    assert_error(client.post("/score", json={"applicantId": "bad"}), 401, "UNAUTHORIZED")


def test_expired_token_is_401():
    assert_error(post_score(auth_headers(expires_in=-60)), 401, "UNAUTHORIZED")


def test_badly_signed_token_is_401():
    assert_error(post_score(auth_headers(key=OTHER_PRIVATE_PEM)), 401, "UNAUTHORIZED")


def test_wrong_audience_is_401():
    assert_error(post_score(auth_headers(audience="someone-else")), 401, "UNAUTHORIZED")


def test_other_algorithm_is_401():
    token = jwt.encode({"sub": "lending", "role": "service"}, "x" * 40, algorithm="HS256")
    assert_error(post_score({"Authorization": f"Bearer {token}"}), 401, "UNAUTHORIZED")


def test_user_token_is_403():
    headers = auth_headers(sub="b1f0c6a2-0000-4000-8000-000000000001", role="applicant")
    assert_error(post_score(headers), 403, "FORBIDDEN")


def test_service_token_from_consent_is_403():
    assert_error(post_score(auth_headers(sub="consent", role="service")), 403, "FORBIDDEN")


def test_service_token_from_lending_is_200():
    assert post_score(auth_headers()).status_code == 200
    features = client.post("/features", json={"transactions": []}, headers=auth_headers())
    assert features.status_code == 200