import httpx
import pytest

from app.core.config import Settings
from app.main import create_app

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def api():
    app = create_app(
        Settings(
            _env_file=None,
            app_env="test",
            database_url=None,
            qdrant_url=None,
            neo4j_uri=None,
            redis_url=None,
        )
    )
    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            yield app, client


@pytest.mark.parametrize("path", ["/health", "/api/v1/health"])
async def test_lifespan_and_liveness(api, path):
    app, client = api
    assert app.state.connections is not None
    response = await client.get(path, headers={"Origin": "http://localhost:3000"})
    assert response.status_code == 200
    assert response.json() == {"service": "api", "status": "ok"}
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"


@pytest.mark.parametrize("service", ["database", "vector-db", "graph-db", "cache"])
async def test_no_external_service_configured(api, service):
    _, client = api
    response = await client.get(f"/health/{service}")
    assert response.status_code == 503
    assert response.json() == {
        "status": "unavailable",
        "service": service,
        "reason": "not_configured",
    }


async def test_probe_failure_does_not_disclose_error(api):
    app, client = api

    def failing_probe():
        raise RuntimeError("private backend detail")

    app.state.connections.probes["database"] = failing_probe
    response = await client.get("/api/v1/health/database")
    assert response.status_code == 503
    assert response.json()["reason"] == "connection_failed"
    assert "private backend detail" not in response.text


async def test_verification_health_reports_missing_database(api):
    _, client = api
    response = await client.get("/api/v1/verification/health")
    assert response.status_code == 200
    assert response.json() == {"service": "verification", "status": "unavailable"}

    config = await client.get("/api/v1/verification/config")
    assert config.status_code == 503
