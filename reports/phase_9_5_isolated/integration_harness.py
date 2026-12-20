from __future__ import annotations

import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

ROOT = Path(r"D:\NeuroGraph-RAG")
sys.path.insert(0, str(ROOT / "apps" / "api"))

import httpx
from neo4j import GraphDatabase
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import make_url

from app.core.retrieval_config import RetrievalSettings
from app.db.document_store import DocumentStore
from app.db.graph_store import GraphProjectionStore
from app.db.vector_store import QdrantStore
from app.models.dataset_imports import dataset_import_jobs, dataset_paragraph_map
from app.models.documents import chunks, documents, graph_projection_outbox, revisions, snapshots
from app.services.dataset_import import (
    DatasetImportError,
    build_import_plan,
    index_qdrant,
    mark_vectors_ready,
    stage_postgres,
    withdraw_import,
    write_audit_artifacts,
)
from app.services.documents import digest, normalize, stable_id
from app.services.embeddings import EmbeddingUnavailable, SentenceTransformerEmbeddings

ARTIFACTS = ROOT / "data" / "benchmarks" / "musique" / "v1.0"
RAW = ROOT / "research" / "datasets" / "raw" / "musique_ans_v1.0_dev.jsonl"
REPORTS = ROOT / "reports" / "phase_9_5_isolated"
COHORT = "musique-ans-v1-0-dev-smoke20"


def scalar(conn, stmt):
    return conn.execute(stmt).scalar_one()


def qdrant_snapshot_count(client: httpx.Client, store: QdrantStore, snapshot) -> int:
    response = client.post(
        f"/collections/{store.collection}/points/count",
        json={
            "exact": True,
            "filter": {"must": [{"key": "snapshot_revision", "match": {"value": str(snapshot)}}]},
        },
    )
    response.raise_for_status()
    return response.json()["result"]["count"]


def neo4j_node_count(driver) -> int:
    with driver.session() as session:
        return session.run("MATCH (n) RETURN count(n) AS n").single()["n"]


def main() -> None:
    db_url = os.environ["DATABASE_URL"]
    qdrant_url = os.environ["QDRANT_URL"]
    qdrant_key = os.environ["QDRANT_API_KEY"]
    neo_uri = os.environ["NEO4J_URI"]
    neo_password = os.environ["NEO4J_PASSWORD"]
    engine = create_engine(make_url(db_url), pool_pre_ping=True)
    qclient = httpx.Client(base_url=qdrant_url, headers={"api-key": qdrant_key}, timeout=60)
    graph_driver = GraphDatabase.driver(neo_uri, auth=("neo4j", neo_password), connection_timeout=5)
    results: dict = {"cohort": COHORT, "tests": {}, "counts": {}}
    try:
        graph_driver.verify_connectivity()
        plan = build_import_plan(ARTIFACTS, cohort=COHORT, source_path=RAW)
        assert (len(plan.paragraphs), plan.occurrence_count, plan.chunk_count) == (391, 400, 436)
        results["counts"].update(
            paragraphs=len(plan.paragraphs), occurrences=plan.occurrence_count, chunks=plan.chunk_count,
            source_sha256=plan.source_sha256, confirmation_digest=plan.confirmation_digest,
        )
        assert neo4j_node_count(graph_driver) == 0
        results["tests"]["neo4j_initial_empty"] = "passed"

        with engine.connect() as conn:
            assert conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0009"
            result = conn.execute(text("""
                SELECT conname FROM pg_constraint
                WHERE conrelid = 'dataset_import_jobs'::regclass
            """))
            constraint_names = {row.conname for row in result}
            required = {
                "uq_dataset_import_jobs_idempotency_key", "uq_dataset_import_cohort",
                "ck_dataset_import_jobs_status", "ck_dataset_import_jobs_counts_nonnegative",
                "fk_dataset_import_jobs_snapshot_revision_corpus_snapshots",
            }
            assert required <= constraint_names
            map_columns = set(conn.execute(text("""
                SELECT column_name FROM information_schema.columns
                WHERE table_name = 'dataset_paragraph_map'
            """)).scalars())
            assert not ({"question_id", "answer", "supporting", "is_supporting"} & map_columns)
        results["tests"]["migration_0009_and_constraints"] = "passed"

        # Fail the second two-paragraph batch deterministically, then prove its transaction rolled back.
        failure_key = plan.paragraphs[2].paragraph.source_key
        failure_key_sql = failure_key.replace("'", "''")
        with engine.begin() as conn:
            conn.execute(text(f"""
                CREATE OR REPLACE FUNCTION phase95_fail_one_document() RETURNS trigger AS $$
                BEGIN
                  IF NEW.source_key = '{failure_key_sql}' THEN RAISE EXCEPTION 'phase95 controlled failure'; END IF;
                  RETURN NEW;
                END;
                $$ LANGUAGE plpgsql
            """))
            conn.execute(text("""
                CREATE TRIGGER phase95_fail_one_document
                BEFORE INSERT ON documents FOR EACH ROW EXECUTE FUNCTION phase95_fail_one_document()
            """))
        failed = False
        try:
            stage_postgres(plan, engine, batch_size=2)
        except Exception as exc:
            failed = "phase95 controlled failure" in str(exc)
            if not failed:
                raise
        finally:
            with engine.begin() as conn:
                conn.execute(text("DROP TRIGGER IF EXISTS phase95_fail_one_document ON documents"))
                conn.execute(text("DROP FUNCTION IF EXISTS phase95_fail_one_document()"))
        assert failed
        expected_first_chunks = sum(len(item.chunks) for item in plan.paragraphs[:2])
        with engine.connect() as conn:
            assert scalar(conn, select(func.count()).select_from(dataset_paragraph_map)) == 2
            assert scalar(conn, select(func.count()).select_from(chunks).where(
                chunks.c.snapshot_revision == plan.snapshot_revision)) == expected_first_chunks
            assert conn.execute(select(documents.c.document_id).where(
                documents.c.source_key == failure_key)).first() is None
        results["tests"]["postgres_batch_rollback"] = "passed"

        import_id = stage_postgres(plan, engine, batch_size=64)
        expected_import_id = stable_id("dataset-import", plan.confirmation_digest)
        assert import_id == expected_import_id
        with engine.connect() as conn:
            assert scalar(conn, select(func.count()).select_from(dataset_paragraph_map)) == 391
            assert scalar(conn, select(func.count()).select_from(documents)) == 391
            assert scalar(conn, select(func.count()).select_from(revisions).where(
                revisions.c.snapshot_revision == plan.snapshot_revision)) == 391
            assert scalar(conn, select(func.count()).select_from(chunks).where(
                chunks.c.snapshot_revision == plan.snapshot_revision)) == 436
            job = conn.execute(select(dataset_import_jobs).where(
                dataset_import_jobs.c.import_id == import_id)).mappings().one()
            assert job["status"] == "staged"
            assert conn.execute(select(snapshots.c.published_at).where(
                snapshots.c.snapshot_revision == plan.snapshot_revision)).scalar_one() is None
            assert scalar(conn, select(func.count()).select_from(graph_projection_outbox)) == 0
        results["tests"]["postgres_recovery_and_staging"] = "passed"

        # A repeated import is idempotent. A concurrent same-key retry shares the cohort lock.
        with ThreadPoolExecutor(max_workers=2) as pool:
            ids = list(pool.map(lambda _: stage_postgres(plan, engine, batch_size=64), range(2)))
        assert ids == [import_id, import_id]
        conflicting_plan = replace(plan, confirmation_digest="a" * 64)
        conflict = False
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(
                lambda p: (stage_postgres(p, engine, batch_size=64), None)
                if p is plan else _capture_conflict(p, engine),
                [plan, conflicting_plan],
            ))
        assert outcomes[0][0] == import_id and outcomes[1][1] == "cohort_conflict"
        with engine.connect() as conn:
            assert scalar(conn, select(func.count()).select_from(dataset_import_jobs)) == 1
            assert scalar(conn, select(func.count()).select_from(dataset_paragraph_map)) == 391
        results["tests"]["duplicate_retry_and_concurrent_cohort_conflict"] = "passed"

        config = RetrievalSettings().embedding.model_copy(update={"local_files_only": False})
        embedder = SentenceTransformerEmbeddings(config)
        store = QdrantStore(qclient, config)
        store.ensure_collection()
        indexed = [chunk for item in plan.paragraphs for chunk in item.chunks]
        stable_ids_before = [store.point_id(chunk) for chunk in indexed]
        assert stable_ids_before == [store.point_id(chunk) for chunk in indexed]
        class FailSecondEmbeddingBatch:
            def __init__(self, delegate):
                self.delegate = delegate
                self.config = delegate.config
                self.calls = 0
            def embed_documents(self, texts):
                self.calls += 1
                if self.calls == 2:
                    raise EmbeddingUnavailable("phase95 controlled Qdrant interruption")
                return self.delegate.embed_documents(texts)
        partial_failure = False
        try:
            index_qdrant(plan, qclient, FailSecondEmbeddingBatch(embedder))
        except EmbeddingUnavailable as exc:
            partial_failure = "controlled Qdrant interruption" in str(exc)
        assert partial_failure and qdrant_snapshot_count(qclient, store, plan.snapshot_revision) == 128
        results["tests"]["qdrant_partial_index_failure"] = "passed"
        vector_count = index_qdrant(plan, qclient, embedder)
        assert vector_count == 436
        assert qdrant_snapshot_count(qclient, store, plan.snapshot_revision) == 436
        existing = store.existing(indexed)
        assert set(existing) == set(stable_ids_before)
        assert all(existing[point_id] == store.payload(chunk)
                   for point_id, chunk in zip(stable_ids_before, indexed, strict=True))
        assert all(not ({"answer", "question", "supporting", "is_supporting"} & payload.keys())
                   for payload in existing.values())
        other_snapshot_count = qdrant_snapshot_count(qclient, store, uuid4())
        assert other_snapshot_count == 0
        point_response = qclient.post(
            f"/collections/{store.collection}/points",
            json={"ids": stable_ids_before[:1], "with_payload": True, "with_vector": True},
        )
        point_response.raise_for_status()
        point = point_response.json()["result"][0]
        assert len(point["vector"]) == config.dimension
        mark_vectors_ready(engine, import_id, vector_count)
        # Full retry confirms duplicate point IDs do not add extra points.
        assert index_qdrant(plan, qclient, embedder) == 436
        assert qdrant_snapshot_count(qclient, store, plan.snapshot_revision) == 436
        results["tests"]["qdrant_payload_dimensions_retry_and_isolation"] = "passed"

        with engine.connect() as conn:
            job = conn.execute(select(dataset_import_jobs).where(
                dataset_import_jobs.c.import_id == import_id)).mappings().one()
            assert job["status"] == "vectors_ready"
            assert job["vector_points"] == 436
            assert job["phase6_status"] == "pending"
            assert conn.execute(select(snapshots.c.published_at).where(
                snapshots.c.snapshot_revision == plan.snapshot_revision)).scalar_one() is None
            map_rows = conn.execute(select(
                dataset_paragraph_map.c.document_id,
                dataset_paragraph_map.c.content_sha256,
                revisions.c.original_text,
                revisions.c.original_sha256,
            ).join(revisions, (revisions.c.snapshot_revision == dataset_paragraph_map.c.snapshot_revision)
                   & (revisions.c.document_id == dataset_paragraph_map.c.document_id))
             .where(dataset_paragraph_map.c.import_id == import_id)).all()
            assert len(map_rows) == 391
            expected_by_doc = {item.paragraph.document_id: item.paragraph for item in plan.paragraphs}
            for row in map_rows:
                expected = expected_by_doc[row.document_id]
                assert row.original_text == expected.text
                assert row.content_sha256 == expected.content_sha256
                assert row.original_sha256 == expected.content_sha256
            span_rows = conn.execute(select(
                chunks.c.document_id, chunks.c.text, chunks.c.document_start, chunks.c.document_end,
                chunks.c.sources, revisions.c.normalized_text,
            ).join(revisions, (revisions.c.snapshot_revision == chunks.c.snapshot_revision)
                   & (revisions.c.document_id == chunks.c.document_id))
             .where(chunks.c.snapshot_revision == plan.snapshot_revision)).all()
            assert len(span_rows) == 436
            for row in span_rows:
                assert row.normalized_text[row.document_start:row.document_end] == row.text
                original = expected_by_doc[row.document_id].text
                for span in row.sources:
                    start, end = span["source_start_offset"], span["source_end_offset"]
                    assert original[start:end] == span["original_text"]
        results["tests"]["postgres_exact_source_and_offset_roundtrip"] = "passed"
        results["counts"].update(
            postgres_documents=391, postgres_revisions=391, postgres_chunks=436,
            qdrant_points_before_withdrawal=436, qdrant_dimension=config.dimension,
            neo4j_nodes_before_withdrawal=neo4j_node_count(graph_driver),
        )
        assert results["counts"]["neo4j_nodes_before_withdrawal"] == 0
        audit = write_audit_artifacts(plan, import_id, REPORTS)
        audit_rows = [json.loads(line) for line in audit.with_name(
            f"{import_id}.occurrences.jsonl").read_text(encoding="utf-8").splitlines()]
        assert len(audit_rows) == 400
        assert all(not ({"answer", "support", "is_supporting", "question"} & row.keys())
                   for row in audit_rows)
        results["tests"]["occurrence_mapping_and_audit_label_isolation"] = "passed"

        withdraw_import(engine, qclient, graph_driver, import_id, plan.confirmation_digest)
        withdraw_import(engine, qclient, graph_driver, import_id, plan.confirmation_digest)
        assert qdrant_snapshot_count(qclient, store, plan.snapshot_revision) == 0
        with engine.connect() as conn:
            job = conn.execute(select(dataset_import_jobs).where(
                dataset_import_jobs.c.import_id == import_id)).mappings().one()
            assert job["status"] == "withdrawn"
            assert scalar(conn, select(func.count()).select_from(dataset_paragraph_map)) == 391
            assert scalar(conn, select(func.count()).select_from(revisions).where(
                revisions.c.snapshot_revision == plan.snapshot_revision)) == 391
            assert scalar(conn, select(func.count()).select_from(chunks).where(
                chunks.c.snapshot_revision == plan.snapshot_revision)) == 436
            assert scalar(conn, select(func.count()).select_from(documents).where(
                documents.c.withdrawn_at.is_not(None))) == 391
            pending = scalar(conn, select(func.count()).select_from(graph_projection_outbox).where(
                graph_projection_outbox.c.completed_at.is_(None)))
            assert pending == 0
            assert scalar(conn, select(func.count()).select_from(graph_projection_outbox)) == 391
            assert scalar(conn, select(func.count()).select_from(dataset_import_jobs)) == 1
        assert neo4j_node_count(graph_driver) == 0
        with engine.connect() as conn:
            assert scalar(conn, select(func.count()).select_from(chunks).where(
                chunks.c.snapshot_revision == plan.snapshot_revision)) == 436
        results["tests"]["withdrawal_idempotency_vector_cleanup_graph_outbox_history"] = "passed"
        results["tests"]["cohort_status"] = "vectors_ready before withdrawal; withdrawn after explicit test withdrawal"
        results["status"] = "passed"
    finally:
        graph_driver.close()
        qclient.close()
        engine.dispose()
    output = REPORTS / "integration_results.json"
    output.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2, sort_keys=True))


def _capture_conflict(plan, engine):
    try:
        stage_postgres(plan, engine, batch_size=64)
    except DatasetImportError as exc:
        if "Cohort is already bound" in str(exc):
            return None, "cohort_conflict"
        raise
    raise AssertionError("conflicting cohort plan was accepted")


if __name__ == "__main__":
    main()
