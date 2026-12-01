"""Live HTTP integration tests. Start the API and Compose services first."""

import os

import httpx
import pytest


@pytest.mark.parametrize("service", ["api", "database", "vector-db", "graph-db", "cache"])
def test_live_component(service: str) -> None:
    base = os.environ.get("NEUROGRAPH_LIVE_API_URL", "http://127.0.0.1:8000")
    path = "/api/v1/health" if service == "api" else f"/api/v1/health/{service}"
    response = httpx.get(f"{base.rstrip('/')}{path}", timeout=15)
    assert response.status_code == 200, response.text
    assert response.json() == {"status": "ok", "service": service}
