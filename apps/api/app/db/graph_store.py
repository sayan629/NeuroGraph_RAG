import json
import logging
from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from neo4j import Driver
from sqlalchemy import Engine, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.models.documents import graph_projection_outbox

logger = logging.getLogger(__name__)

CONSTRAINTS = (
    "CREATE CONSTRAINT graph_entity_id IF NOT EXISTS FOR (n:Entity) REQUIRE n.entity_id IS UNIQUE",
    "CREATE CONSTRAINT graph_snapshot_id IF NOT EXISTS FOR (n:DocumentSnapshot) "
    "REQUIRE n.snapshot_revision IS UNIQUE",
    "CREATE CONSTRAINT graph_chunk_key IF NOT EXISTS FOR (n:Chunk) "
    "REQUIRE (n.snapshot_revision, n.document_id, n.chunk_id) IS UNIQUE",
    "CREATE CONSTRAINT graph_mention_id IF NOT EXISTS FOR (n:EntityMention) "
    "REQUIRE n.mention_id IS UNIQUE",
    "CREATE CONSTRAINT graph_assertion_id IF NOT EXISTS FOR (n:RelationAssertion) "
    "REQUIRE n.assertion_id IS UNIQUE",
    "CREATE CONSTRAINT graph_evidence_id IF NOT EXISTS FOR (n:RelationEvidence) "
    "REQUIRE n.evidence_id IS UNIQUE",
    "CREATE INDEX graph_entity_name IF NOT EXISTS FOR (n:Entity) "
    "ON (n.normalized_name, n.entity_type)",
    "CREATE INDEX graph_entity_snapshot_active IF NOT EXISTS FOR (n:Entity) "
    "ON (n.snapshot_revision, n.active)",
    "CREATE INDEX graph_assertion_predicate IF NOT EXISTS FOR (n:RelationAssertion) "
    "ON (n.predicate)",
    "CREATE INDEX graph_evidence_source IF NOT EXISTS FOR (n:RelationEvidence) "
    "ON (n.snapshot_revision, n.document_id, n.chunk_id)",
)


class Neo4jUnavailable(RuntimeError):
    pass


class GraphProjectionStore:
    def __init__(self, driver: Driver | None, engine: Engine) -> None:
        self.driver = driver
        self.engine = engine

    @property
    def available(self) -> bool:
        return self.driver is not None

    def ensure_schema(self) -> None:
        if self.driver is None:
            raise Neo4jUnavailable("Neo4j is not configured")
        try:
            with self.driver.session() as session:
                for statement in CONSTRAINTS:
                    session.run(statement).consume()
        except Exception as exc:
            raise Neo4jUnavailable("Neo4j schema setup is unavailable") from exc

    def enqueue(
        self,
        conn,
        event_id: UUID,
        event_key: str,
        snapshot: UUID,
        event_type: str,
        payload: dict[str, Any],
        created_at,
    ) -> None:
        conn.execute(
            pg_insert(graph_projection_outbox)
            .values(
                event_id=event_id,
                event_key=event_key,
                snapshot_revision=snapshot,
                event_type=event_type,
                payload=payload,
                attempts=0,
                created_at=created_at,
            )
            .on_conflict_do_nothing(index_elements=[graph_projection_outbox.c.event_key])
        )

    def pending(self, snapshot: UUID | None = None, limit: int = 100) -> list[Mapping[str, Any]]:
        stmt = (
            select(graph_projection_outbox)
            .where(graph_projection_outbox.c.completed_at.is_(None))
            .order_by(graph_projection_outbox.c.created_at)
            .limit(limit)
        )
        if snapshot is not None:
            stmt = stmt.where(graph_projection_outbox.c.snapshot_revision == snapshot)
        with self.engine.connect() as conn:
            return [dict(row) for row in conn.execute(stmt).mappings()]

    def pending_document_deactivation(self, document_id: UUID) -> bool:
        stmt = (
            select(graph_projection_outbox.c.event_id)
            .where(
                graph_projection_outbox.c.event_type == "deactivate",
                graph_projection_outbox.c.payload["document_id"].astext == str(document_id),
                graph_projection_outbox.c.completed_at.is_(None),
            )
            .limit(1)
        )
        with self.engine.connect() as conn:
            return conn.scalar(stmt) is not None

    def synchronize(self, snapshot: UUID | None = None, limit: int = 100) -> tuple[int, int]:
        if self.driver is None:
            return 0, len(self.pending(snapshot, limit))
        self.ensure_schema()
        events = self.pending(snapshot, limit)
        if not events:
            return 0, 0
        outcomes: list[tuple[Mapping[str, Any], str | None]] = []
        try:
            self._apply_many(events)
            outcomes = [(event, None) for event in events]
        except Exception as batch_error:
            logger.warning(
                "graph_projection_batch_failed",
                extra={"error_type": type(batch_error).__name__, "event_count": len(events)},
            )
            for event in events:
                try:
                    self._apply(str(event["event_type"]), event["payload"])
                except Exception as exc:
                    logger.warning(
                        "graph_projection_failed",
                        extra={
                            "event_id": str(event["event_id"]),
                            "error_type": type(exc).__name__,
                        },
                    )
                    outcomes.append((event, type(exc).__name__[:128]))
                else:
                    outcomes.append((event, None))
        completed = failed = 0
        with self.engine.begin() as conn:
            for event, error_type in outcomes:
                if error_type is None:
                    completed += 1
                    conn.execute(
                        update(graph_projection_outbox)
                        .where(graph_projection_outbox.c.event_id == event["event_id"])
                        .values(
                            attempts=graph_projection_outbox.c.attempts + 1,
                            last_error=None,
                            completed_at=datetime.now(UTC),
                        )
                    )
                else:
                    failed += 1
                    conn.execute(
                        update(graph_projection_outbox)
                        .where(graph_projection_outbox.c.event_id == event["event_id"])
                        .values(
                            attempts=graph_projection_outbox.c.attempts + 1,
                            last_error=error_type,
                        )
                    )
        return completed, failed

    @staticmethod
    def _queries() -> dict[str, str]:
        return {
            "entity": """
                MERGE (s:DocumentSnapshot {snapshot_revision: $snapshot_revision})
                SET s.corpus_id = $corpus_id, s.active = $active
                MERGE (e:Entity {entity_id: $entity_id})
                SET e.corpus_id = $corpus_id, e.snapshot_revision = $snapshot_revision,
                    e.canonical_name = $canonical_name, e.normalized_name = $normalized_name,
                    e.entity_type = $entity_type, e.aliases = $aliases,
                    e.extraction_confidence = $confidence,
                    e.active = $active
                MERGE (e)-[:IN_SNAPSHOT]->(s)
            """,
            "mention": """
                MERGE (s:DocumentSnapshot {snapshot_revision: $snapshot_revision})
                SET s.corpus_id = $corpus_id, s.active = $active
                MERGE (c:Chunk {snapshot_revision: $snapshot_revision,
                                document_id: $document_id, chunk_id: $chunk_id})
                SET c.active = $active
                MERGE (e:Entity {entity_id: $entity_id})
                MERGE (e)-[:IN_SNAPSHOT]->(s)
                MERGE (m:EntityMention {mention_id: $mention_id})
                SET m.snapshot_revision = $snapshot_revision, m.document_id = $document_id,
                    m.chunk_id = $chunk_id, m.source_span_id = $source_span_id,
                    m.start_char = $start_char, m.end_char = $end_char,
                    m.original_start_offset = $original_start_offset,
                    m.original_end_offset = $original_end_offset,
                    m.exact_text = $exact_text, m.entity_type = $entity_type,
                    m.confidence = $confidence, m.active = $active
                MERGE (e)-[:HAS_MENTION]->(m)
                MERGE (m)-[:IN_CHUNK]->(c)
            """,
            "assertion": """
                MERGE (s:DocumentSnapshot {snapshot_revision: $snapshot_revision})
                SET s.corpus_id = $corpus_id, s.active = $active
                MERGE (subject:Entity {entity_id: $subject_entity_id})
                MERGE (object:Entity {entity_id: $object_entity_id})
                MERGE (a:RelationAssertion {assertion_id: $assertion_id})
                SET a.snapshot_revision = $snapshot_revision, a.predicate = $predicate,
                    a.relation_type = $relation_type,
                    a.qualifiers_json = $qualifiers_json, a.confidence = $confidence,
                    a.active = false
                MERGE (subject)-[:SUBJECT_OF]->(a)
                MERGE (a)-[:OBJECT]->(object)
                MERGE (a)-[:IN_SNAPSHOT]->(s)
            """,
            "evidence": """
                MERGE (a:RelationAssertion {assertion_id: $assertion_id})
                MERGE (s:DocumentSnapshot {snapshot_revision: $snapshot_revision})
                SET s.corpus_id = $corpus_id, s.active = $active
                MERGE (c:Chunk {snapshot_revision: $snapshot_revision,
                                document_id: $document_id, chunk_id: $chunk_id})
                SET c.active = $active
                MERGE (e:RelationEvidence {evidence_id: $evidence_id})
                SET e.assertion_id = $assertion_id, e.snapshot_revision = $snapshot_revision,
                    e.document_id = $document_id, e.chunk_id = $chunk_id,
                    e.source_span_id = $source_span_id, e.start_char = $start_char,
                    e.end_char = $end_char, e.original_start_offset = $original_start_offset,
                    e.original_end_offset = $original_end_offset, e.exact_text = $exact_text,
                    e.confidence = $confidence, e.active = $active
                MERGE (a)-[:SUPPORTED_BY]->(e)
                MERGE (e)-[:IN_CHUNK]->(c)
                SET a.active = true
            """,
            "deactivate": """
                MATCH (c:Chunk {snapshot_revision: $snapshot_revision,
                                document_id: $document_id})
                SET c.active = false
                WITH c
                OPTIONAL MATCH (m:EntityMention)-[:IN_CHUNK]->(c)
                SET m.active = false
                WITH c
                OPTIONAL MATCH (e:RelationEvidence {snapshot_revision: $snapshot_revision,
                                                     document_id: $document_id})
                SET e.active = false
                WITH c
                OPTIONAL MATCH (a:RelationAssertion)-[:SUPPORTED_BY]->(evidence:RelationEvidence)
                WITH a, count(CASE WHEN evidence.active = true THEN 1 END) AS active_evidence
                WHERE a IS NOT NULL AND active_evidence = 0
                SET a.active = false
                WITH a
                OPTIONAL MATCH (entity:Entity)-[:HAS_MENTION]->(mention:EntityMention)
                WITH entity, count(CASE WHEN mention.active = true THEN 1 END) AS active_mentions
                WHERE entity IS NOT NULL AND active_mentions = 0
                SET entity.active = false
            """,
        }

    def _apply(self, event_type: str, payload: Mapping[str, Any]) -> None:
        if self.driver is None:
            raise Neo4jUnavailable("Neo4j is not configured")
        try:
            with self.driver.session() as session:
                session.execute_write(lambda tx: self._run_event(tx, event_type, payload))
        except Exception as exc:
            raise Neo4jUnavailable("Neo4j graph write failed") from exc

    def _apply_many(self, events: list[Mapping[str, Any]]) -> None:
        if self.driver is None:
            raise Neo4jUnavailable("Neo4j is not configured")
        try:
            with self.driver.session() as session:
                session.execute_write(
                    lambda tx: [
                        self._run_event(tx, str(event["event_type"]), event["payload"])
                        for event in events
                    ]
                )
        except Exception as exc:
            raise Neo4jUnavailable("Neo4j graph batch failed") from exc

    @classmethod
    def _run_event(cls, tx, event_type: str, payload: Mapping[str, Any]) -> None:
        if event_type == "deactivate":
            cls._deactivate(tx, payload)
            return
        query = cls._queries().get(event_type)
        if query is None:
            raise ValueError("Unknown graph projection event")
        values = dict(payload)
        if event_type == "assertion":
            values["qualifiers_json"] = json.dumps(
                values.pop("qualifiers"), sort_keys=True, separators=(",", ":")
            )
        tx.run(query, **values).consume()

    @staticmethod
    def _deactivate(tx, payload: Mapping[str, Any]) -> None:
        params = dict(payload)
        tx.run(
            "MATCH (c:Chunk {snapshot_revision: $snapshot_revision, document_id: $document_id}) "
            "SET c.active = false",
            **params,
        ).consume()
        tx.run(
            "MATCH (m:EntityMention {snapshot_revision: $snapshot_revision, "
            "document_id: $document_id}) SET m.active = false",
            **params,
        ).consume()
        tx.run(
            "MATCH (e:RelationEvidence {snapshot_revision: $snapshot_revision, "
            "document_id: $document_id}) SET e.active = false",
            **params,
        ).consume()
        tx.run(
            "MATCH (a:RelationAssertion)-[:SUPPORTED_BY]->"
            "(e:RelationEvidence {snapshot_revision: $snapshot_revision, "
            "document_id: $document_id}) "
            "WITH DISTINCT a MATCH (a)-[:SUPPORTED_BY]->(allEvidence:RelationEvidence) "
            "WITH a, count(CASE WHEN allEvidence.active = true THEN 1 END) AS active_count "
            "WHERE active_count = 0 SET a.active = false",
            **params,
        ).consume()
        tx.run(
            "MATCH (entity:Entity)-[:HAS_MENTION]->"
            "(m:EntityMention {snapshot_revision: $snapshot_revision, document_id: $document_id}) "
            "WITH DISTINCT entity MATCH (entity)-[:HAS_MENTION]->(allMentions:EntityMention) "
            "WITH entity, count(CASE WHEN allMentions.active = true THEN 1 END) AS active_count "
            "WHERE active_count = 0 SET entity.active = false",
            **params,
        ).consume()

    def traverse(
        self,
        entity_id: UUID,
        depth: int,
        limit: int,
        snapshot: UUID | None = None,
        entity_type: str | None = None,
        document_id: UUID | None = None,
    ) -> list[dict]:
        if self.driver is None:
            raise Neo4jUnavailable("Neo4j is not configured")
        query = """
            MATCH (seed:Entity {entity_id: $entity_id, active: true})
            WHERE $snapshot IS NULL OR seed.snapshot_revision = $snapshot
            MATCH p=(seed)-[:SUBJECT_OF|OBJECT*1..10]-(target:Entity)
            WHERE all(node IN nodes(p) WHERE coalesce(node.active, true) = true)
              AND length(p) <= $max_steps
              AND ($entity_type IS NULL OR target.entity_type = $entity_type)
              AND ($document_id IS NULL OR all(assertion IN [node IN nodes(p)
                  WHERE node:RelationAssertion] WHERE EXISTS {
                    MATCH (assertion)-[:SUPPORTED_BY]->(e:RelationEvidence)
                    WHERE e.document_id = $document_id AND e.active = true
                  }))
            RETURN [node IN nodes(p) WHERE node:Entity | node.entity_id] AS entity_ids,
                   [node IN nodes(p) WHERE node:RelationAssertion | node.assertion_id]
                       AS assertion_ids
            LIMIT $limit
        """
        try:
            with self.driver.session() as session:
                records = session.run(
                    query,
                    entity_id=str(entity_id),
                    max_steps=depth * 2,
                    limit=limit,
                    snapshot=str(snapshot) if snapshot else None,
                    entity_type=entity_type,
                    document_id=str(document_id) if document_id else None,
                )
                return [
                    {
                        "entity_ids": record["entity_ids"],
                        "assertion_ids": record["assertion_ids"],
                    }
                    for record in records
                ]
        except Exception as exc:
            raise Neo4jUnavailable("Neo4j traversal is unavailable") from exc
