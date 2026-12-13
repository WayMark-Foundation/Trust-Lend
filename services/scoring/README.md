# Scoring service

Python (FastAPI) service that will turn an applicant's cash-flow features into a score with explainable reasons.

**Status: stub.** `POST /score` returns a fixed response in the final shape, so other services can integrate now. The real model replaces it later.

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

Expected: `3 passed`. A Starlette deprecation warning about `httpx` may appear. It is harmless.

## API

### `GET /health`

```json
{ "status": "ok", "service": "scoring" }
```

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
- `requirements.txt`: dependencies
- `tests/test_main.py`: one test per endpoint, plus an invalid-body test