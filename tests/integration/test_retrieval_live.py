"""Uses real PostgreSQL and Qdrant. The deterministic encoder is an integration test double."""

import os
from uuid import UUID, uuid4

import httpx
import pytest
from sqlalchemy import create_engine, text

from app.core.config import Settings
from app.db.document_store import DocumentStore
from app.db.vector_store import QdrantStore, VectorUnavailable
from app.main import create_app
from app.models.documents import metadata
from app.schemas.contracts import SourceSpan
from app.services.embeddings import EmbeddingConfig, SentenceTransformerEmbeddings

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


class ToyEncoder:
    def __init__(self):
        self.config = EmbeddingConfig(
            model="integration-fixture", revision=uuid4().hex, dimension=2
        )
        self.indexed = 0

    def embed_documents(self, texts):
        self.indexed += len(texts)
        return [self.embed_query(value) for value in texts]

    def embed_query(self, value):
        return [1.0, 0.0] if "neptune" in value.lower() else [0.0, 1.0]


@pytest.mark.parametrize(
    "real_encoder",
    [
        False,
        pytest.param(
            True,
            marks=pytest.mark.skipif(
                os.getenv("NEUROGRAPH_TEST_REAL_ENCODER") != "1",
                reason="requires the cached CPU encoder and embedding extra",
            ),
        ),
    ],
)
async def test_upload_search_withdraw_and_retry(monkeypatch, real_encoder):
    settings = Settings()
    assert settings.database_url and settings.qdrant_url
    schema = "p4_test_" + uuid4().hex
    url = settings.database_url.get_secret_value()
    admin = create_engine(url)
    engine = create_engine(url, connect_args={"options": f"-c search_path={schema}"})
    with admin.begin() as conn:
        conn.execute(text(f'CREATE SCHEMA "{schema}"'))
    app = create_app(settings)
    try:
        metadata.create_all(engine)
        async with app.router.lifespan_context(app):
            service = app.state.retrieval
            service.documents = DocumentStore(engine)
            encoder = (
                SentenceTransformerEmbeddings(EmbeddingConfig()) if real_encoder else ToyEncoder()
            )
            service.encoder = encoder
            vectors = QdrantStore(app.state.connections.qdrant, encoder.config)
            vectors.collection += "_fixture_" + uuid4().hex
            vectors.path = f"/collections/{vectors.collection}"
            service.vectors = vectors
            try:
                transport = httpx.ASGITransport(app=app)
                async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                    await exercise(client, encoder, vectors, service.documents, monkeypatch)
            finally:
                cleaned = vectors.client.delete(vectors.path)
                if cleaned.status_code != 404:
                    cleaned.raise_for_status()
    finally:
        engine.dispose()
        with admin.begin() as conn:
            conn.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()


async def exercise(client, encoder, vectors, store, monkeypatch):
    base = "/api/v1"
    files = [
        ("files", ("a.md", "# Neptune\r\nNeptune and e\u0301 😀".encode(), "text/markdown")),
        ("files", ("b.txt", b"Venus is far away.", "text/plain")),
    ]
    response = await client.post(f"{base}/documents/upload", files=files)
    assert response.status_code == 201, response.text
    assert response.headers["x-request-id"]
    first, second = response.json()
    snapshot, document = first["snapshot_revision"], first["document_id"]
    assert second["snapshot_revision"] == snapshot
    duplicate = await client.post(f"{base}/documents/upload", files=files)
    assert duplicate.json() == response.json()
    assert len((await client.get(f"{base}/documents")).json()) == 2
    detail = await client.get(
        f"{base}/documents/{document}", params={"snapshot_revision": snapshot}
    )
    assert detail.status_code == 200 and detail.json() == first
    payload = {"query": "Neptune", "snapshot_revision": snapshot, "top_k": 2}
    for method in ("sparse", "dense", "dense", "hybrid"):
        result = await client.post(f"{base}/retrieval/{method}", json=payload)
        assert result.status_code == 200, result.text
        assert not result.json()["warnings"]
        hit = result.json()["results"][0]
        assert hit["document_id"] == document and hit["retrieval_method"] == method
        assert hit["document_version_id"] == first["document_version_id"]
        assert (hit["embedding_id"] is not None) == (method != "sparse")
        assert "é 😀" in hit["text"]
        assert "e\u0301 😀" in hit["original_text"]
        assert hit["sources"][0]["pointer"]["snapshot_revision"] == snapshot
        assert hit["source_end_offset"] == len("# Neptune\r\nNeptune and e\u0301 😀")
    pointer = SourceSpan.model_validate(hit["sources"][0]["pointer"])
    scope = UUID(snapshot)
    assert store.resolve_span(pointer, scope) == hit["text"]
    assert store.resolve_span(pointer, uuid4()) is None
    assert (
        store.resolve_span(pointer.model_copy(update={"document_id": second["document_id"]}), scope)
        is None
    )
    assert store.resolve_span(pointer.model_copy(update={"end_char": 9999}), scope) is None
    whole = pointer.model_copy(update={"start_char": None, "end_char": None})
    assert store.resolve_span(whole, scope) is None
    assert store.resolve_span(whole, scope, allow_whole=True) == hit["text"]
    if isinstance(encoder, ToyEncoder):
        assert encoder.indexed == 2
    assert (await client.get(f"{base}/retrieval/config")).status_code == 200

    embedding_id = hit["embedding_id"]
    assert vectors.client.get(f"{vectors.path}/points/{embedding_id}").status_code == 200
    original = vectors.delete_document

    def unavailable(_document):
        raise VectorUnavailable("simulated outage during cleanup")

    monkeypatch.setattr(vectors, "delete_document", unavailable)
    assert (await client.delete(f"{base}/documents/{document}")).status_code == 202
    result = await client.post(f"{base}/retrieval/hybrid", json=payload)
    assert all(item["document_id"] != document for item in result.json()["results"])
    assert store.resolve_span(pointer, scope) is None
    assert store.resolve_span(pointer, scope, include_withdrawn=True) == hit["text"]
    monkeypatch.setattr(vectors, "delete_document", original)
    assert (await client.delete(f"{base}/documents/{document}")).status_code == 204
    assert vectors.client.get(f"{vectors.path}/points/{embedding_id}").status_code == 404
    assert (
        await client.get(f"{base}/documents/{document}", params={"snapshot_revision": snapshot})
    ).status_code == 404
