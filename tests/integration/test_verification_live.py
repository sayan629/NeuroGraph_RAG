"""Exercise canonical verification persistence and API behavior with PostgreSQL."""

from datetime import UTC, datetime
from types import SimpleNamespace
from uuid import UUID, uuid4

import httpx
import pytest
from sqlalchemy import create_engine, delete, insert, text, update

from app.core.config import Settings
from app.core.verification_config import VerificationSettings
from app.db.document_store import DocumentStore
from app.db.verification_store import VerificationStore
from app.main import create_app
from app.models.documents import (
    graph_entities,
    graph_relation_assertions,
    graph_relation_evidence,
    metadata,
    snapshots,
)
from app.schemas.verification import (
    EvidenceVerificationRequest,
    SourceResolutionStatus,
    VerificationBatchRequest,
    VerificationClassification,
)
from app.services.chunking import ChunkingConfig
from app.services.documents import extract_document, mapped_normalization, stable_id
from app.services.source_resolution import CanonicalSourceResolver, SourceResolutionError
from app.services.verification import VerificationLimitExceeded, VerificationService

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.skipif(not Settings().database_url, reason="requires the local PostgreSQL service")
async def test_source_span_verification_persistence_history_api_and_withdrawal():
    settings = Settings()
    schema = "p6_verify_" + uuid4().hex
    admin = create_engine(settings.database_url.get_secret_value())
    engine = create_engine(
        settings.database_url.get_secret_value(),
        connect_args={"options": f"-c search_path={schema}"},
    )
    with admin.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA "{schema}"'))
    metadata.create_all(engine)
    try:
        documents = DocumentStore(engine)
        original = "Cafe\u0301 founded Acme. Cafe\u0301 never founded Acme.\r\n"
        summary = documents.publish(
            "phase6-test",
            [(extract_document("source.txt", original.encode("utf-8"), 10_000), original.encode())],
            ChunkingConfig(size=500, minimum=50, maximum=500, overlap=0, mode="fixed"),
        )[0]
        chunk = documents.active_chunks(summary.snapshot_revision)[0]
        subject_id, object_id, assertion_id = uuid4(), uuid4(), uuid4()
        now = datetime.now(UTC)
        with engine.begin() as connection:
            connection.execute(
                insert(graph_entities),
                [
                    {
                        "entity_id": subject_id,
                        "corpus_id": "phase6-test",
                        "snapshot_revision": summary.snapshot_revision,
                        "canonical_name": "Café",
                        "normalized_name": "café",
                        "entity_type": "ORG",
                        "aliases": ["Café"],
                        "metadata": {},
                        "created_at": now,
                        "updated_at": now,
                    },
                    {
                        "entity_id": object_id,
                        "corpus_id": "phase6-test",
                        "snapshot_revision": summary.snapshot_revision,
                        "canonical_name": "Acme",
                        "normalized_name": "acme",
                        "entity_type": "ORG",
                        "aliases": ["Acme"],
                        "metadata": {},
                        "created_at": now,
                        "updated_at": now,
                    },
                ],
            )
            connection.execute(
                insert(graph_relation_assertions).values(
                    assertion_id=assertion_id,
                    snapshot_revision=summary.snapshot_revision,
                    subject_entity_id=subject_id,
                    predicate="founded",
                    object_entity_id=object_id,
                    relation_type="FOUNDED",
                    qualifiers={"polarity": "positive"},
                    extractor_metadata={"name": "test", "version": "1"},
                    created_at=now,
                )
            )
            for sentence in ("Café founded Acme.", "Café never founded Acme."):
                start = chunk.text.index(sentence)
                end = start + len(sentence)
                absolute_start = chunk.document_start + start
                absolute_end = chunk.document_start + end
                _, mapping = mapped_normalization(original)
                original_start = mapping[absolute_start][0]
                original_end = mapping[absolute_end - 1][1]
                evidence_id = uuid4()
                connection.execute(
                    insert(graph_relation_evidence).values(
                        evidence_id=evidence_id,
                        assertion_id=assertion_id,
                        snapshot_revision=summary.snapshot_revision,
                        document_id=summary.document_id,
                        chunk_id=chunk.chunk_id,
                        source_span_id=stable_id(
                            "span",
                            summary.snapshot_revision,
                            summary.document_id,
                            chunk.chunk_id,
                            start,
                            end,
                        ),
                        start_char=start,
                        end_char=end,
                        original_start_offset=original_start,
                        original_end_offset=original_end,
                        exact_text=original[original_start:original_end],
                        extractor_metadata={"name": "test", "version": "1"},
                        created_at=now,
                    )
                )

        store = VerificationStore(engine)
        service = VerificationService(
            store,
            CanonicalSourceResolver(engine),
            VerificationSettings(_env_file=None),
        )
        limited_service = VerificationService(
            store,
            CanonicalSourceResolver(engine),
            VerificationSettings(_env_file=None, max_relation_evidence=1),
        )
        with pytest.raises(VerificationLimitExceeded):
            limited_service.verify_relation(assertion_id)
        limited_service.close()
        reference, _ = store.evidence_references(assertion_id)[0]
        with pytest.raises(SourceResolutionError) as missing:
            service.resolver.resolve(
                assertion_id, reference.model_copy(update={"evidence_id": uuid4()})
            )
        assert missing.value.code == "evidence_not_found"
        with pytest.raises(SourceResolutionError) as mismatched:
            service.resolver.resolve(
                assertion_id, reference.model_copy(update={"document_id": uuid4()})
            )
        assert mismatched.value.code == "evidence_reference_mismatch"

        with engine.begin() as connection:
            connection.execute(
                update(snapshots)
                .where(snapshots.c.snapshot_revision == summary.snapshot_revision)
                .values(published_at=None)
            )
        with pytest.raises(SourceResolutionError) as unpublished:
            service.resolver.resolve(assertion_id, reference)
        assert unpublished.value.code == "snapshot_unpublished"
        with engine.begin() as connection:
            connection.execute(
                update(snapshots)
                .where(snapshots.c.snapshot_revision == summary.snapshot_revision)
                .values(published_at=now)
            )

        invalid_evidence_id = uuid4()
        invalid_start, invalid_end = len(chunk.text) + 1, len(chunk.text) + 2
        with engine.begin() as connection:
            connection.execute(
                insert(graph_relation_evidence).values(
                    evidence_id=invalid_evidence_id,
                    assertion_id=assertion_id,
                    snapshot_revision=summary.snapshot_revision,
                    document_id=summary.document_id,
                    chunk_id=chunk.chunk_id,
                    source_span_id=stable_id(
                        "span",
                        summary.snapshot_revision,
                        summary.document_id,
                        chunk.chunk_id,
                        invalid_start,
                        invalid_end,
                    ),
                    start_char=invalid_start,
                    end_char=invalid_end,
                    original_start_offset=0,
                    original_end_offset=1,
                    exact_text="x",
                    extractor_metadata={"name": "corrupt-fixture", "version": "1"},
                    created_at=now,
                )
            )
        invalid_reference = reference.model_copy(
            update={
                "evidence_id": invalid_evidence_id,
                "source_span_id": stable_id(
                    "span",
                    summary.snapshot_revision,
                    summary.document_id,
                    chunk.chunk_id,
                    invalid_start,
                    invalid_end,
                ),
                "start_char": invalid_start,
                "end_char": invalid_end,
                "original_start_offset": 0,
                "original_end_offset": 1,
                "expected_exact_text": None,
            }
        )
        with pytest.raises(SourceResolutionError) as out_of_bounds:
            service.resolver.resolve(assertion_id, invalid_reference)
        assert out_of_bounds.value.code == "canonical_chunk_invalid"
        with engine.begin() as connection:
            connection.execute(
                delete(graph_relation_evidence).where(
                    graph_relation_evidence.c.evidence_id == invalid_evidence_id
                )
            )

        app = create_app(Settings(_env_file=None, database_url=None))
        app.state.verification = service
        app.state.connections = SimpleNamespace(probes={"database": lambda: None})
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            health = await client.get("/api/v1/verification/health")
            assert health.status_code == 200
            assert health.json() == {"service": "verification", "status": "healthy"}
            config = await client.get("/api/v1/verification/config")
            assert config.status_code == 200
            assert config.json()["selected_method"] == "deterministic-lexical"
            assert not config.json()["scores_calibrated"]

            response = await client.post(
                f"/api/v1/verification/relations/{assertion_id}",
                headers={"Idempotency-Key": "phase6-stable-run"},
            )
            assert response.status_code == 200, response.text
            assessment = response.json()
            assert assessment["classification"] == "MIXED"
            assert assessment["supporting_evidence_count"] == 1
            assert assessment["contradicting_evidence_count"] == 1
            assert assessment["evidence_diversity"] == 0.5
            run_id = assessment["run_id"]

            repeated = await client.post(
                f"/api/v1/verification/relations/{assertion_id}",
                headers={"Idempotency-Key": "phase6-stable-run"},
            )
            assert repeated.status_code == 200
            assert repeated.json()["run_id"] == run_id

            history = await client.get(
                f"/api/v1/verification/relations/{assertion_id}",
                params={"limit": 10, "offset": 0},
            )
            assert history.status_code == 200
            assert history.json()["history"]["total"] == 2
            assert history.json()["latest_assessment"]["classification"] == "MIXED"

            first_result = store.results_for_run(UUID(run_id))[0]
            result_response = await client.get(
                f"/api/v1/verification/{first_result.verification_id}"
            )
            assert result_response.status_code == 200
            assert result_response.json()["exact_source_text"] in {
                "Cafe\u0301 founded Acme.",
                "Cafe\u0301 never founded Acme.",
            }
            assert result_response.json()["source_status"] == "active"

            evidence_request = EvidenceVerificationRequest(
                assertion_id=assertion_id,
                source=reference,
                idempotency_key="phase6-evidence-run",
            )
            evidence_response = await client.post(
                "/api/v1/verification/evidence",
                json=evidence_request.model_dump(mode="json"),
            )
            assert evidence_response.status_code == 200, evidence_response.text
            assert evidence_response.json()["assessment"]["classification"] == "SUPPORTED"

            bad_source = reference.model_copy(update={"start_char": reference.start_char + 1})
            bad_request = EvidenceVerificationRequest(
                assertion_id=assertion_id,
                source=bad_source,
                idempotency_key="phase6-invalid-pointer",
            )
            bad_response = await client.post(
                "/api/v1/verification/evidence",
                json=bad_request.model_dump(mode="json"),
            )
            assert bad_response.status_code == 200
            assert bad_response.json()["assessment"]["classification"] == "SOURCE_UNAVAILABLE"
            assert bad_response.json()["error_code"] == "evidence_reference_mismatch"
            assert bad_response.json()["exact_source_text"] is None

            conflict = await client.post(
                "/api/v1/verification/evidence",
                json=evidence_request.model_copy(update={"source": bad_source}).model_dump(
                    mode="json"
                ),
            )
            assert conflict.status_code == 409

            batch = VerificationBatchRequest(
                requests=[
                    EvidenceVerificationRequest(assertion_id=assertion_id, source=reference),
                    EvidenceVerificationRequest(assertion_id=uuid4(), source=reference),
                ]
            )
            batch_response = await client.post(
                "/api/v1/verification/batch", json=batch.model_dump(mode="json")
            )
            assert batch_response.status_code == 200
            assert len(batch_response.json()["results"]) == 1
            assert batch_response.json()["errors"][0]["error_code"] == "evidence_not_found"

        assert documents.withdraw(summary.document_id)
        withdrawn_assessment = service.verify_relation(assertion_id)
        assert withdrawn_assessment.classification == VerificationClassification.SOURCE_UNAVAILABLE
        assert withdrawn_assessment.unavailable_evidence_count == 2
        withdrawn_results = store.results_for_run(withdrawn_assessment.run_id)
        assert all(
            item.source_status == SourceResolutionStatus.WITHDRAWN for item in withdrawn_results
        )
        assert all(item.exact_source_text is not None for item in withdrawn_results)
        assert withdrawn_assessment.uncertain_evidence_count == 0
    finally:
        engine.dispose()
        with admin.begin() as connection:
            connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
        admin.dispose()
