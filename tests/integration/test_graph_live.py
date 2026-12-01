"""Exercises graph construction with real PostgreSQL and Neo4j services."""

from uuid import uuid4

import httpx
import pytest
from app.core.config import Settings
from app.core.graph_config import GraphSettings
from app.db.document_store import DocumentStore
from app.db.graph_store import GraphProjectionStore
from app.main import create_app
from app.models.documents import (
    graph_relation_assertions,
    graph_relation_evidence,
    metadata,
)
from app.services.chunking import ChunkingConfig
from app.services.documents import extract_document
from app.services.graph import GraphBuildService
from app.services.graph_extraction import RelationRule
from app.services.graph_queries import GraphQueryService
from neo4j import GraphDatabase
from sqlalchemy import create_engine, func, select, text

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.skipif(
    not Settings().database_url
    or not Settings().neo4j_uri
    or not Settings().neo4j_password,
    reason="requires local PostgreSQL and Neo4j services",
)
async def test_snapshot_graph_build_projection_evidence_and_withdrawal():
    settings = Settings()
    schema = "p5_graph_" + uuid4().hex
    admin = create_engine(settings.database_url.get_secret_value())
    engine = create_engine(
        settings.database_url.get_secret_value(),
        connect_args={"options": f"-c search_path={schema}"},
    )
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    metadata.create_all(engine)
    driver = GraphDatabase.driver(
        settings.neo4j_uri,
        auth=(settings.neo4j_username, settings.neo4j_password.get_secret_value()),
    )
    app = create_app(settings)
    snapshot_id = None
    document_id = None
    try:
        async with app.router.lifespan_context(app):
            documents = DocumentStore(engine)
            app.state.retrieval.documents = documents
            app.state.retrieval.vectors = None
            projection = GraphProjectionStore(driver, engine)
            graph_settings = GraphSettings(
                relation_rules=[
                    RelationRule(
                        predicate="founded",
                        relation_type="FOUNDED",
                        pattern=r"(?P<subject>Alice Smith) founded (?P<object>Acme Labs)",
                        qualifiers={"polarity": "positive"},
                    ),
                    RelationRule(
                        predicate="founded",
                        relation_type="FOUNDED",
                        pattern=r"(?P<subject>Alice Smith) did not found (?P<object>Acme Labs)",
                        qualifiers={"polarity": "negative"},
                    ),
                ]
            )
            app.state.graph_builder = GraphBuildService(
                engine, documents, GraphProjectionStore(None, engine), graph_settings
            )
            app.state.graph_queries = GraphQueryService(engine, documents, projection)
            original = (
                "Alice Smith founded Acme Labs. Alice Smith did not found Acme Labs. "
                "Alice Smith founded Acme Labs. Café 😀."
            )
            summary = documents.publish(
                "phase5-test",
                [
                    (
                        extract_document("graph.txt", original.encode("utf-8"), 10_000),
                        original.encode(),
                    )
                ],
                ChunkingConfig(
                    size=800, minimum=100, maximum=800, overlap=0, mode="fixed"
                ),
            )[0]
            snapshot_id, document_id = summary.snapshot_revision, summary.document_id

            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(
                transport=transport, base_url="http://test"
            ) as client:
                graph_health = await client.get("/api/v1/graph/health")
                assert graph_health.status_code == 200
                assert graph_health.json() == {"status": "healthy"}
                built = await client.post(f"/api/v1/graph/build/{snapshot_id}")
                assert built.status_code == 200, built.text
                assert built.json()["status"] == "partial"
                app.state.graph_builder = GraphBuildService(
                    engine, documents, projection, graph_settings
                )
                built = await client.post(f"/api/v1/graph/build/{snapshot_id}")
                assert built.status_code == 200, built.text
                assert built.json()["status"] == "succeeded"
                job_id = built.json()["job_id"]
                assert (await client.get(f"/api/v1/graph/build/{job_id}")).json()[
                    "status"
                ] == "succeeded"
                assert (await client.post(f"/api/v1/graph/build/{snapshot_id}")).json()[
                    "job_id"
                ] == job_id

                entities = (
                    await client.get(
                        "/api/v1/graph/entities",
                        params={"snapshot_revision": str(snapshot_id)},
                    )
                ).json()
                alice = next(
                    entity
                    for entity in entities
                    if entity["canonical_name"] == "Alice Smith"
                )
                mentions = await client.get(
                    f"/api/v1/graph/entities/{alice['entity_id']}/mentions"
                )
                assert mentions.status_code == 200
                assert len(mentions.json()) == 3
                relations_response = await client.get(
                    "/api/v1/graph/relations",
                    params={"snapshot_revision": str(snapshot_id)},
                )
                assert relations_response.status_code == 200
                relations = relations_response.json()
                assert {item["qualifiers"]["polarity"] for item in relations} == {
                    "positive",
                    "negative",
                }
                positive = next(
                    item
                    for item in relations
                    if item["qualifiers"]["polarity"] == "positive"
                )
                assert len(positive["evidence"]) == 2
                assert all(
                    "Alice Smith" in item["exact_text"] for item in positive["evidence"]
                )
                relation_detail = await client.get(
                    f"/api/v1/graph/relations/{positive['assertion_id']}"
                )
                assert relation_detail.json()["evidence"] == positive["evidence"]

                traversal = await client.get(
                    f"/api/v1/graph/traverse/{alice['entity_id']}",
                    params={"depth": 1, "snapshot_revision": str(snapshot_id)},
                )
                assert traversal.status_code == 200, traversal.text
                assert traversal.json()["relations"]

                withdrawn = await client.delete(f"/api/v1/documents/{document_id}")
                assert withdrawn.status_code == 202
                assert not projection.pending_document_deactivation(document_id)
                assert (
                    await client.get(
                        "/api/v1/graph/relations",
                        params={"snapshot_revision": str(snapshot_id)},
                    )
                ).json() == []
                assert (
                    await client.get(
                        "/api/v1/graph/entities",
                        params={"snapshot_revision": str(snapshot_id)},
                    )
                ).json() == []

            with engine.connect() as connection:
                assertion_count = connection.scalar(
                    select(func.count()).select_from(graph_relation_assertions)
                )
                evidence_count = connection.scalar(
                    select(func.count()).select_from(graph_relation_evidence)
                )
                assert assertion_count == 2
                assert evidence_count == 3
    finally:
        if snapshot_id is not None:
            with driver.session() as session:
                session.run(
                    "MATCH (n {snapshot_revision: $snapshot}) DETACH DELETE n",
                    snapshot=str(snapshot_id),
                ).consume()
        driver.close()
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()
