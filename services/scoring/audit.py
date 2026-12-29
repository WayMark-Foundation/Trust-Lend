import logging
import os
import time
from datetime import datetime, timezone
from uuid import uuid4

import httpx

logger = logging.getLogger("scoring.audit")

ATTEMPTS = 3
TIMEOUT_SECONDS = 8


def emit_audit_event(action: str, correlation_id: str, payload: dict | None = None) -> bool:
    """Send one audit event to review-audit. Never raises: returns False on failure.

    The payload must hold ids and numbers only, never personal data.
    """
    try:
        base_url = os.environ.get("REVIEW_AUDIT_URL", "http://localhost:4005").rstrip("/")
        url = f"{base_url}/audit/events"
        body = {
            "eventId": str(uuid4()),  # same id on every retry, so duplicates can be spotted
            "service": "scoring",
            "action": action,
            "actorId": None,
            "correlationId": correlation_id,
            "occurredAt": datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z"),
            "payload": payload or {},
        }
        headers = {
            "X-Service-Key": os.environ.get("AUDIT_SERVICE_KEY", ""),
            "X-Correlation-Id": correlation_id,
        }

        for attempt in range(1, ATTEMPTS + 1):
            try:
                response = httpx.post(url, json=body, headers=headers, timeout=TIMEOUT_SECONDS)
                if response.is_success:
                    return True
                logger.warning("audit rejected: status=%s attempt=%s", response.status_code, attempt)
            except Exception as error:  # network errors, timeouts
                logger.warning("audit call failed: attempt=%s error=%s", attempt, type(error).__name__)
            if attempt < ATTEMPTS:
                time.sleep(0.5 * attempt)
    except Exception as error:
        logger.warning("audit event could not be built: %s", type(error).__name__)
    return False