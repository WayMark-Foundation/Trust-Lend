
# Scoring service

Python (FastAPI) service that will turn an applicant's cash-flow features into a score with explainable reasons.

**Status:** `POST /features` computes real features from bank transactions. `POST /score` is still a stub that returns a fixed response in the final shape, so other services can integrate now. The real model replaces it later.

- Port: `4007`
- Requires: Python 3.11 or newer

## Setup

Run from the repo root.

Windows (PowerShell):

```powershell
cd services/scoring
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

If PowerShell blocks the activate script, run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` once and try again.

macOS / Linux:

```bash
cd services/scoring
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

From `services/scoring` with the virtual environment active:

```bash
uvicorn main:app --port 4007
```

Then open http://localhost:4007/health. Interactive API docs are at http://localhost:4007/docs.

## Test

From `services/scoring` with the virtual environment active:

```bash
pytest
```

Expected: `12 passed`. A Starlette deprecation warning about `httpx` may appear. It is harmless.

## Errors and correlation ids

Every error uses the standard body from `contracts/conventions.md`:

    { "error": { "code": "...", "message": "...", "correlationId": "..." } }

| Situation | Status | Code |
| --- | --- | --- |
| Invalid body or input | 400 | `VALIDATION_ERROR` |
| Unknown route | 404 | `NOT_FOUND` |
| Unexpected failure | 500 | `INTERNAL_ERROR` |

The service reads `X-Correlation-Id` from the request, or creates a UUID if it is missing,
and returns it in the `X-Correlation-Id` response header and in `error.correlationId`.

## API

### `GET /health`

```json
{ "status": "ok", "service": "scoring" }
```

### `POST /features`

Turns bank transactions into the four features the model uses.

Request (`amountPaise` is positive for credits and negative for debits):

```json
{
  "transactions": [
    { "date": "2026-01-05", "amountPaise": 100000, "balancePaise": 100000, "category": "salary" },
    { "date": "2026-01-10", "amountPaise": -40000, "balancePaise": 60000, "category": "rent" }
  ]
}
```

Response:

```json
{
  "avgMonthlyIncomePaise": 100000,
  "incomeStability": 1.0,
  "surplusRatio": 0.6,
  "lowBalanceDays": 0
}
```

How the features are computed:

- `avgMonthlyIncomePaise`: total credits in the categories `salary` and `gig_income`, divided by the number of distinct months in the data, rounded down to whole paise. A month with no income still counts as a month.
- `incomeStability`: 1 minus min(1, standard deviation / mean of monthly income). The standard deviation is the population version. It is 0 when the mean is 0, and 1 when there is only one month.
- `surplusRatio`: (income minus total debits) / income, limited to the range -1 to 1. It is 0 when income is 0. Credits outside `salary` and `gig_income`, such as refunds, are not counted as income.
- `lowBalanceDays`: number of distinct dates whose closing balance is 50,000 paise or less. The closing balance is the `balancePaise` of the last transaction listed for that date.
- An empty list returns all zeros.
- `date` must be a real `YYYY-MM-DD` date, and `amountPaise` and `balancePaise` must be integers. Anything else returns `422`.

## `/features` input rules

- `transactions` must be listed **oldest first**.
- Several transactions may share a date. The **last one listed** for a date gives that day's closing balance.
- If a date is earlier than the one before it, the service returns **422** with a message such as
  `transactions must be listed oldest first: 2026-01-05 comes after 2026-02-03`.

### `POST /score`

Request:

```json
{
  "applicantId": "3f2b8c1e-5a47-4d6b-9c3e-1a2b3c4d5e6f",
  "features": {
    "avgMonthlyIncomePaise": 5000000,
    "incomeStability": 0.8,
    "surplusRatio": 0.3,
    "lowBalanceDays": 2
  }
}
```

Response (currently hard-coded):

```json
{
  "applicantId": "3f2b8c1e-5a47-4d6b-9c3e-1a2b3c4d5e6f",
  "score": 720,
  "riskBand": "medium",
  "confidence": 0.82,
  "reasons": [
    { "feature": "incomeStability", "direction": "up", "impact": 0.18 },
    { "feature": "lowBalanceDays", "direction": "down", "impact": 0.07 }
  ]
}
```

Validation rules:

- `applicantId` must be a UUID.
- `avgMonthlyIncomePaise` must be a non-negative integer. Money is always integer paise, never a float.
- `incomeStability` must be between 0 and 1.
- `lowBalanceDays` must be a non-negative integer.
- `riskBand` is one of `low`, `medium`, `high`. Each reason's `direction` is `up` or `down`.
- An invalid body returns `422` with FastAPI's default error format.

## Files

- `main.py`: the FastAPI app and request/response models
- `features.py`: `compute_features`, the feature calculation
- `requirements.txt`: dependencies
- `tests/test_main.py`: endpoint tests
- `tests/test_features.py`: hand-calculated tests for the feature calculation


## Authentication and audit

`/features` and `/score` accept only a service token from `lending`: `Authorization: Bearer <JWT>`,
RS256, issuer `trustlend-identity`, audience `trustlend`, with `exp` and `sub`, `role` = `service`
and `sub` = `lending`. A missing, expired or badly signed token returns 401 `UNAUTHORIZED`;
a user token or a service token from another service returns 403 `FORBIDDEN`. `/health` is open.

Environment variables:

- `JWT_PUBLIC_KEY_B64`: base64 of the identity service's public key PEM (required)
- `REVIEW_AUDIT_URL`: default `http://localhost:4005`
- `AUDIT_SERVICE_KEY`: shared secret sent as `X-Service-Key`

`/score` sends a `score.computed` audit event (applicant id, band, confidence). It makes 3 attempts
with an 8 second timeout and never fails the request if the audit service is down.