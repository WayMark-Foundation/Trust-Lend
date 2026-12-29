import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
import pytest


@pytest.fixture(autouse=True)
def fake_audit(monkeypatch):
    """Never call the real audit service in tests. Returns the list of captured calls."""
    calls = []

    def fake_post(url, **kwargs):
        calls.append({"url": url, **kwargs})
        return httpx.Response(200)

    monkeypatch.setattr("audit.httpx.post", fake_post)
    monkeypatch.setattr("audit.time.sleep", lambda _seconds: None)
    return calls