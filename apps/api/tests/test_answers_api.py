import httpx
import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.main import create_app
from app.schemas.answers import AnswerGenerationRequest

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
            yield client


async def test_answer_config_has_no_credentials(api):
    response = await api.get("/api/v1/answers/config")
    assert response.status_code == 200
    payload = response.json()
    assert payload["provider"] == "unavailable"
    assert payload["provider_available"] is False
    assert payload["paid_provider_assumed"] is False
    assert "api_key" not in payload


async def test_answer_generation_requires_database_and_only_accepts_run_reference(api):
    with pytest.raises(ValidationError):
        AnswerGenerationRequest.model_validate(
            {"agra_run_id": "not-a-uuid", "evidence": "caller supplied"}
        )
    unavailable = await api.post(
        "/api/v1/answers/generate",
        json={
            "agra_run_id": "a808b4c8-672d-4eb4-9caa-77f1916411c4",
            "evidence": "caller supplied",
        },
    )
    assert unavailable.status_code == 503


async def test_answer_health_reports_unavailable_database(api):
    response = await api.get("/api/v1/answers/health")
    assert response.status_code == 200
    assert response.json()["status"] == "unavailable"
