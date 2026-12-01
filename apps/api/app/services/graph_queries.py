from uuid import UUID

from sqlalchemy import Engine, and_, exists, select

from app.db.document_store import DocumentStore
from app.db.graph_store import GraphProjectionStore
from app.models.documents import (
    chunks,
    documents,
    graph_entities,
    graph_entity_mentions,
    graph_relation_assertions,
    graph_relation_evidence,
    snapshots,
)
from app.schemas.contracts import SourceSpan
from app.schemas.graph import (
    EntityMention,
    GraphEntity,
    GraphRelation,
    GraphTraversalResult,
    RelationEvidence,
)
from app.services.documents import mapped_normalization, stable_id


class GraphEvidenceUnavailable(LookupError):
    pass


class GraphQueryService:
    def __init__(
        self, engine: Engine, documents_store: DocumentStore, projection: GraphProjectionStore
    ) -> None:
        self.engine = engine
        self.documents = documents_store
        self.projection = projection

    def list_entities(
        self,
        *,
        snapshot: UUID | None = None,
        entity_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[GraphEntity]:
        active_mention = exists(
            select(graph_entity_mentions.c.mention_id)
            .join(documents, documents.c.document_id == graph_entity_mentions.c.document_id)
            .where(
                graph_entity_mentions.c.entity_id == graph_entities.c.entity_id,
                documents.c.withdrawn_at.is_(None),
            )
        )
        stmt = (
            select(graph_entities)
            .join(snapshots, snapshots.c.snapshot_revision == graph_entities.c.snapshot_revision)
            .where(snapshots.c.published_at.is_not(None), active_mention)
        )
        if snapshot is not None:
            stmt = stmt.where(graph_entities.c.snapshot_revision == snapshot)
        if entity_type is not None:
            stmt = stmt.where(graph_entities.c.entity_type == entity_type.upper())
        stmt = stmt.order_by(graph_entities.c.normalized_name, graph_entities.c.entity_id)
        with self.engine.connect() as conn:
            rows = list(conn.execute(stmt.limit(limit).offset(offset)).mappings())
        return [self._entity(dict(row)) for row in rows]

    def get_entity(self, entity_id: UUID) -> GraphEntity | None:
        active_mention = exists(
            select(graph_entity_mentions.c.mention_id)
            .join(documents, documents.c.document_id == graph_entity_mentions.c.document_id)
            .where(
                graph_entity_mentions.c.entity_id == graph_entities.c.entity_id,
                documents.c.withdrawn_at.is_(None),
            )
        )
        with self.engine.connect() as conn:
            row = (
                conn.execute(
                    select(graph_entities)
                    .join(
                        snapshots,
                        snapshots.c.snapshot_revision == graph_entities.c.snapshot_revision,
                    )
                    .where(
                        graph_entities.c.entity_id == entity_id,
                        snapshots.c.published_at.is_not(None),
                        active_mention,
                    )
                )
                .mappings()
                .one_or_none()
            )
            if row is None:
                return None
            mentions = (
                conn.execute(
                    select(graph_entity_mentions.c.mention_id)
                    .join(documents, documents.c.document_id == graph_entity_mentions.c.document_id)
                    .where(
                        graph_entity_mentions.c.entity_id == entity_id,
                        documents.c.withdrawn_at.is_(None),
                    )
                    .order_by(graph_entity_mentions.c.original_start_offset)
                )
                .scalars()
                .all()
            )
        return self._entity(dict(row), [UUID(str(value)) for value in mentions])

    def list_mentions(
        self, entity_id: UUID, *, limit: int = 50, offset: int = 0
    ) -> list[EntityMention]:
        stmt = (
            select(
                graph_entity_mentions,
                graph_entities.c.entity_type,
                chunks.c.text,
                chunks.c.document_start,
            )
            .join(graph_entities, graph_entities.c.entity_id == graph_entity_mentions.c.entity_id)
            .join(documents, documents.c.document_id == graph_entity_mentions.c.document_id)
            .join(
                chunks,
                and_(
                    chunks.c.snapshot_revision == graph_entity_mentions.c.snapshot_revision,
                    chunks.c.document_id == graph_entity_mentions.c.document_id,
                    chunks.c.chunk_id == graph_entity_mentions.c.chunk_id,
                ),
            )
            .join(
                snapshots,
                snapshots.c.snapshot_revision == graph_entity_mentions.c.snapshot_revision,
            )
            .where(
                graph_entity_mentions.c.entity_id == entity_id,
                documents.c.withdrawn_at.is_(None),
                snapshots.c.published_at.is_not(None),
            )
            .order_by(graph_entity_mentions.c.original_start_offset)
            .limit(limit)
            .offset(offset)
        )
        with self.engine.connect() as conn:
            rows = list(conn.execute(stmt).mappings())
        result = []
        source_cache: dict[tuple[UUID, UUID], tuple[str, list[tuple[int, int]]]] = {}
        for row in rows:
            pointer = self._pointer(row)
            snapshot = UUID(str(row["snapshot_revision"]))
            document_id = UUID(str(row["document_id"]))
            normalized = self.documents.resolve_span(pointer, snapshot)
            start, end = row["original_start_offset"], row["original_end_offset"]
            source = source_cache.get((snapshot, document_id))
            if source is None:
                original = self.documents.original_text(snapshot, document_id)
                if original is None:
                    continue
                source = (original, mapped_normalization(original)[1])
                source_cache[(snapshot, document_id)] = source
            original, mapping = source
            absolute_start = row["document_start"] + row["start_char"]
            absolute_end = row["document_start"] + row["end_char"]
            expected = self._mapped_interval(mapping, absolute_start, absolute_end)
            expected_span_id = stable_id("span", snapshot, document_id, row["chunk_id"], start, end)
            if (
                normalized is None
                or expected != (start, end)
                or expected_span_id != row["source_span_id"]
                or original[start:end] != row["exact_text"]
                or row["text"][row["start_char"] : row["end_char"]] != normalized
            ):
                continue
            result.append(
                EntityMention(
                    mention_id=row["mention_id"],
                    entity_id=row["entity_id"],
                    snapshot_revision=row["snapshot_revision"],
                    document_id=row["document_id"],
                    chunk_id=row["chunk_id"],
                    source_span_id=row["source_span_id"],
                    start_char=row["start_char"],
                    end_char=row["end_char"],
                    original_start_offset=start,
                    original_end_offset=end,
                    exact_text=row["exact_text"],
                    normalized_text=normalized,
                    entity_type=row["entity_type"],
                    extraction_confidence=row["extraction_confidence"],
                    extractor_metadata=row["extractor_metadata"],
                    created_at=row["created_at"],
                )
            )
        return result

    def list_relations(
        self,
        *,
        snapshot: UUID | None = None,
        document_id: UUID | None = None,
        predicate: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[GraphRelation]:
        stmt = (
            select(graph_relation_assertions.c.assertion_id)
            .join(
                snapshots,
                snapshots.c.snapshot_revision == graph_relation_assertions.c.snapshot_revision,
            )
            .join(
                graph_relation_evidence,
                and_(
                    graph_relation_evidence.c.assertion_id
                    == graph_relation_assertions.c.assertion_id,
                    graph_relation_evidence.c.snapshot_revision
                    == graph_relation_assertions.c.snapshot_revision,
                ),
            )
            .join(documents, documents.c.document_id == graph_relation_evidence.c.document_id)
            .where(snapshots.c.published_at.is_not(None), documents.c.withdrawn_at.is_(None))
            .distinct()
        )
        if snapshot is not None:
            stmt = stmt.where(graph_relation_assertions.c.snapshot_revision == snapshot)
        if document_id is not None:
            stmt = stmt.where(graph_relation_evidence.c.document_id == document_id)
        if predicate is not None:
            stmt = stmt.where(graph_relation_assertions.c.predicate == predicate)
        stmt = stmt.order_by(graph_relation_assertions.c.assertion_id).limit(limit).offset(offset)
        with self.engine.connect() as conn:
            ids = list(conn.execute(stmt).scalars())
        result = []
        for assertion_id in ids:
            relation = self.get_relation(assertion_id, document_id=document_id)
            if relation is not None:
                result.append(relation)
        return result

    def get_relation(
        self, assertion_id: UUID, *, document_id: UUID | None = None
    ) -> GraphRelation | None:
        with self.engine.connect() as conn:
            assertion = (
                conn.execute(
                    select(graph_relation_assertions)
                    .join(
                        snapshots,
                        snapshots.c.snapshot_revision
                        == graph_relation_assertions.c.snapshot_revision,
                    )
                    .where(
                        graph_relation_assertions.c.assertion_id == assertion_id,
                        snapshots.c.published_at.is_not(None),
                    )
                )
                .mappings()
                .one_or_none()
            )
            if assertion is None:
                return None
            stmt = (
                select(graph_relation_evidence, chunks.c.document_start)
                .join(documents, documents.c.document_id == graph_relation_evidence.c.document_id)
                .join(
                    chunks,
                    and_(
                        chunks.c.snapshot_revision == graph_relation_evidence.c.snapshot_revision,
                        chunks.c.document_id == graph_relation_evidence.c.document_id,
                        chunks.c.chunk_id == graph_relation_evidence.c.chunk_id,
                    ),
                )
                .where(
                    graph_relation_evidence.c.assertion_id == assertion_id,
                    documents.c.withdrawn_at.is_(None),
                )
                .order_by(graph_relation_evidence.c.original_start_offset)
            )
            if document_id is not None:
                stmt = stmt.where(graph_relation_evidence.c.document_id == document_id)
            evidence_rows = list(conn.execute(stmt).mappings())
        evidence = []
        source_cache: dict[UUID, tuple[str, list[tuple[int, int]]]] = {}
        for row in evidence_rows:
            pointer = self._pointer(row)
            snapshot = UUID(str(row["snapshot_revision"]))
            normalized = self.documents.resolve_span(pointer, snapshot)
            document_id = UUID(str(row["document_id"]))
            source = source_cache.get(document_id)
            if source is None:
                original = self.documents.original_text(snapshot, document_id)
                if original is None:
                    continue
                source = (original, mapped_normalization(original)[1])
                source_cache[document_id] = source
            original, mapping = source
            start, end = row["original_start_offset"], row["original_end_offset"]
            expected = self._mapped_interval(
                mapping,
                row["document_start"] + row["start_char"],
                row["document_start"] + row["end_char"],
            )
            expected_span_id = stable_id(
                "span",
                snapshot,
                document_id,
                row["chunk_id"],
                row["start_char"],
                row["end_char"],
            )
            if (
                normalized is None
                or expected != (start, end)
                or expected_span_id != row["source_span_id"]
                or original[start:end] != row["exact_text"]
            ):
                continue
            evidence.append(
                RelationEvidence(
                    evidence_id=row["evidence_id"],
                    assertion_id=row["assertion_id"],
                    snapshot_revision=snapshot,
                    document_id=row["document_id"],
                    chunk_id=row["chunk_id"],
                    source_span_id=row["source_span_id"],
                    start_char=row["start_char"],
                    end_char=row["end_char"],
                    original_start_offset=start,
                    original_end_offset=end,
                    exact_text=row["exact_text"],
                    extraction_confidence=row["extraction_confidence"],
                    extractor_metadata=row["extractor_metadata"],
                    created_at=row["created_at"],
                )
            )
        if not evidence:
            return None
        return GraphRelation(
            assertion_id=assertion["assertion_id"],
            snapshot_revision=assertion["snapshot_revision"],
            subject_entity_id=assertion["subject_entity_id"],
            predicate=assertion["predicate"],
            object_entity_id=assertion["object_entity_id"],
            relation_type=assertion["relation_type"],
            qualifiers=assertion["qualifiers"],
            extraction_confidence=assertion["extraction_confidence"],
            evidence=evidence,
            created_at=assertion["created_at"],
        )

    def traverse(
        self,
        entity_id: UUID,
        *,
        depth: int,
        limit: int,
        snapshot: UUID | None = None,
        entity_type: str | None = None,
        document_id: UUID | None = None,
    ) -> GraphTraversalResult:
        if self.get_entity(entity_id) is None:
            raise GraphEvidenceUnavailable(str(entity_id))
        paths = self.projection.traverse(
            entity_id, depth, limit, snapshot, entity_type, document_id
        )
        entity_ids: set[UUID] = {entity_id}
        relation_ids: set[UUID] = set()
        max_depth = 0
        for path in paths:
            entity_ids.update(UUID(value) for value in path["entity_ids"])
            relation_ids.update(UUID(value) for value in path["assertion_ids"])
            max_depth = max(max_depth, len(path["assertion_ids"]))
        entities = []
        for item_id in entity_ids:
            entity = self.get_entity(item_id)
            if entity is not None and (snapshot is None or entity.snapshot_revision == snapshot):
                entities.append(entity)
        relations = [
            relation
            for relation_id in relation_ids
            if (relation := self.get_relation(relation_id, document_id=document_id)) is not None
            and (snapshot is None or relation.snapshot_revision == snapshot)
        ]
        if any(not relation.evidence for relation in relations):
            raise GraphEvidenceUnavailable("A graph relation has no resolvable canonical evidence")
        return GraphTraversalResult(
            entities=entities, relations=relations, depth=max_depth, snapshot_revision=snapshot
        )

    @staticmethod
    def _entity(row: dict, mention_ids: list[UUID] | None = None) -> GraphEntity:
        return GraphEntity(
            entity_id=row["entity_id"],
            corpus_id=row["corpus_id"],
            snapshot_revision=row["snapshot_revision"],
            canonical_name=row["canonical_name"],
            normalized_name=row["normalized_name"],
            entity_type=row["entity_type"],
            description=row["description"],
            aliases=row["aliases"],
            extraction_confidence=row["extraction_confidence"],
            mention_ids=mention_ids or [],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )

    @staticmethod
    def _pointer(row) -> SourceSpan:
        return SourceSpan(
            snapshot_revision=str(row["snapshot_revision"]),
            document_id=str(row["document_id"]),
            chunk_id=str(row["chunk_id"]),
            start_char=row["start_char"],
            end_char=row["end_char"],
        )

    @staticmethod
    def _mapped_interval(
        mapping: list[tuple[int, int]], start: int, end: int
    ) -> tuple[int, int] | None:
        if not 0 <= start < end <= len(mapping):
            return None
        return mapping[start][0], mapping[end - 1][1]
