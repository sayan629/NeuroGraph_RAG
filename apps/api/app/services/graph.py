import json
import logging
import math
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import Engine, case, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.core.graph_config import GraphSettings
from app.db.document_store import DocumentStore
from app.db.graph_store import GraphProjectionStore
from app.models.documents import (
    graph_build_jobs,
    graph_entities,
    graph_entity_mentions,
    graph_relation_assertions,
    graph_relation_evidence,
)
from app.schemas.graph import GraphBuildJob, GraphBuildStatus
from app.schemas.retrieval import IndexedChunk
from app.services.documents import digest, mapped_normalization, stable_id
from app.services.entity_resolution import EntityResolver
from app.services.graph_extraction import (
    EntityExtractor,
    PatternRelationExtractor,
    RegexEntityExtractor,
    RelationExtractor,
)

logger = logging.getLogger(__name__)


class UnknownGraphSnapshot(LookupError):
    pass


class GraphBuildService:
    def __init__(
        self,
        engine: Engine,
        document_store: DocumentStore,
        projection: GraphProjectionStore,
        settings: GraphSettings | None = None,
        entity_extractor: EntityExtractor | None = None,
        relation_extractor: RelationExtractor | None = None,
    ) -> None:
        self.engine = engine
        self.documents = document_store
        self.projection = projection
        self.settings = settings or GraphSettings()
        self.entity_extractor = entity_extractor or RegexEntityExtractor(
            self.settings.entity_type_patterns
        )
        self.relation_extractor = relation_extractor or PatternRelationExtractor(
            self.settings.relation_rules
        )
        self.entity_resolver = EntityResolver()

    def build(self, snapshot: UUID) -> GraphBuildJob:
        chunks = self.documents.active_chunks(snapshot)
        corpus = self.documents.snapshot_corpus(snapshot)
        if chunks is None or corpus is None:
            raise UnknownGraphSnapshot(str(snapshot))
        relation_rules = [
            rule.model_dump()
            if hasattr(rule, "model_dump")
            else {
                "predicate": rule.predicate,
                "relation_type": rule.relation_type,
                "pattern": rule.pattern,
                "qualifiers": dict(rule.qualifiers or {}),
            }
            for rule in self.settings.relation_rules
        ]
        entity_config = getattr(self.entity_extractor, "config", self.settings.entity_type_patterns)
        relation_config = getattr(self.relation_extractor, "config", relation_rules)
        if hasattr(entity_config, "model_dump"):
            entity_config = entity_config.model_dump(mode="json")
        if hasattr(relation_config, "model_dump"):
            relation_config = relation_config.model_dump(mode="json")
        config = {
            "entity_extractor": self.entity_extractor.name,
            "entity_version": self.entity_extractor.version,
            "relation_extractor": self.relation_extractor.name,
            "relation_version": self.relation_extractor.version,
            "entity_config": entity_config,
            "relation_config": relation_config,
            "entity_type_patterns": self.settings.entity_type_patterns,
            "relation_rules": relation_rules,
        }
        build_key = digest(
            json.dumps(
                [str(snapshot), self.settings.schema_version, config],
                sort_keys=True,
                separators=(",", ":"),
            )
        )
        job_id = stable_id("graph-build", build_key)
        now = datetime.now(UTC)
        with self.engine.begin() as conn:
            conn.execute(
                pg_insert(graph_build_jobs)
                .values(
                    job_id=job_id,
                    snapshot_revision=snapshot,
                    build_key=build_key,
                    status=GraphBuildStatus.QUEUED.value,
                    graph_schema_version=self.settings.schema_version,
                    extractor_name=(
                        f"{self.entity_extractor.name}+{self.relation_extractor.name}"[:128]
                    ),
                    extractor_version=digest(
                        json.dumps(
                            [self.entity_extractor.version, self.relation_extractor.version],
                            separators=(",", ":"),
                        )
                    ),
                    extractor_config=config,
                    total_chunks=len(chunks),
                    completed_chunks=0,
                    failed_chunks=[],
                    chunk_errors=[],
                    created_at=now,
                    updated_at=now,
                )
                .on_conflict_do_nothing(index_elements=[graph_build_jobs.c.build_key])
            )
            existing = (
                conn.execute(
                    select(graph_build_jobs)
                    .where(graph_build_jobs.c.build_key == build_key)
                    .with_for_update()
                )
                .mappings()
                .one()
            )
            if existing["status"] == GraphBuildStatus.SUCCEEDED.value:
                return GraphBuildJob.model_validate(dict(existing))
            conn.execute(
                update(graph_build_jobs)
                .where(graph_build_jobs.c.job_id == job_id)
                .values(
                    status=GraphBuildStatus.RUNNING.value,
                    total_chunks=len(chunks),
                    failed_chunks=[],
                    chunk_errors=[],
                    error_summary=None,
                    updated_at=now,
                )
            )

        completed = 0
        failed: list[str] = []
        chunk_errors: list[dict[str, str]] = []
        for chunk in chunks:
            try:
                original = self.documents.original_text(snapshot, chunk.document_id)
                if original is None:
                    raise ValueError("Canonical original document text is unavailable")
                self._build_chunk(snapshot, corpus, chunk, original, config)
                completed += 1
            except Exception as exc:
                failed.append(str(chunk.chunk_id))
                chunk_errors.append(
                    {"chunk_id": str(chunk.chunk_id), "error_type": type(exc).__name__}
                )
                logger.warning(
                    "graph_chunk_build_failed",
                    extra={
                        "snapshot_revision": str(snapshot),
                        "chunk_id": str(chunk.chunk_id),
                        "error_type": type(exc).__name__,
                    },
                )
        try:
            _, sync_failures = self.projection.synchronize(
                snapshot, max(self.settings.batch_size, len(chunks) * 20, 100)
            )
        except Exception as exc:
            sync_failures = 1
            logger.warning(
                "graph_projection_sync_unavailable",
                extra={"snapshot_revision": str(snapshot), "error_type": type(exc).__name__},
            )
        pending = len(self.projection.pending(snapshot, max(len(chunks) * 20, 100)))
        if failed and completed == 0:
            status = GraphBuildStatus.FAILED
        elif failed or sync_failures or pending:
            status = GraphBuildStatus.PARTIAL
        else:
            status = GraphBuildStatus.SUCCEEDED
        with self.engine.begin() as conn:
            conn.execute(
                update(graph_build_jobs)
                .where(graph_build_jobs.c.job_id == job_id)
                .values(
                    status=status.value,
                    completed_chunks=completed,
                    failed_chunks=failed,
                    chunk_errors=chunk_errors,
                    error_summary=(
                        "Graph projection synchronization pending"
                        if pending
                        else "One or more chunks failed"
                        if failed
                        else None
                    ),
                    updated_at=datetime.now(UTC),
                )
            )
        return self.get_job(job_id)

    def build_many(self, snapshots: list[UUID]) -> list[GraphBuildJob]:
        return [self.build(snapshot) for snapshot in snapshots]

    def get_job(self, job_id: UUID) -> GraphBuildJob:
        with self.engine.connect() as conn:
            row = (
                conn.execute(select(graph_build_jobs).where(graph_build_jobs.c.job_id == job_id))
                .mappings()
                .one_or_none()
            )
        if row is None:
            raise KeyError(str(job_id))
        return GraphBuildJob.model_validate(dict(row))

    def retry_projection(self, snapshot: UUID | None = None) -> tuple[int, int]:
        return self.projection.synchronize(snapshot, self.settings.batch_size)

    def retry_document_projection(self, document_id: UUID) -> bool:
        try:
            self.projection.synchronize(None, max(self.settings.batch_size, 1000))
            return not self.projection.pending_document_deactivation(document_id)
        except Exception as exc:
            logger.warning(
                "graph_document_deactivation_pending",
                extra={"document_id": str(document_id), "error_type": type(exc).__name__},
            )
            return False

    def _build_chunk(
        self,
        snapshot: UUID,
        corpus: str,
        chunk: IndexedChunk,
        original: str,
        config: dict[str, Any],
    ) -> None:
        normalized, mapping = mapped_normalization(original)
        if normalized[chunk.document_start : chunk.document_end] != chunk.text:
            raise ValueError("Canonical chunk does not match the normalized source text")
        raw_mentions = self.entity_extractor.extract(chunk.text)
        resolved: dict[tuple[int, int], UUID] = {}
        now = datetime.now(UTC)
        with self.engine.begin() as conn:
            for raw in raw_mentions:
                self._validate_confidence(raw.confidence)
                if not 0 <= raw.start_char < raw.end_char <= len(chunk.text):
                    raise ValueError("Entity extractor returned an invalid span")
                if chunk.text[raw.start_char : raw.end_char] != raw.text:
                    raise ValueError("Entity text does not match its chunk span")
                resolution = self.entity_resolver.resolve(
                    corpus, snapshot, raw.text, raw.entity_type
                )
                canonical = resolution.canonical_name
                normalized_name = resolution.normalized_name
                entity_type = resolution.entity_type
                entity_id = resolution.entity_id
                resolved[(raw.start_char, raw.end_char)] = entity_id
                entity_insert = pg_insert(graph_entities).values(
                    entity_id=entity_id,
                    corpus_id=corpus,
                    snapshot_revision=snapshot,
                    canonical_name=canonical,
                    normalized_name=normalized_name,
                    entity_type=entity_type,
                    aliases=[canonical],
                    extraction_confidence=raw.confidence,
                    metadata={"resolver": "exact-normalized-name-type", "version": "1"},
                    created_at=now,
                    updated_at=now,
                )
                conn.execute(
                    entity_insert.on_conflict_do_update(
                        index_elements=[graph_entities.c.entity_id],
                        set_={
                            "aliases": case(
                                (
                                    graph_entities.c.aliases.contains([canonical]),
                                    graph_entities.c.aliases,
                                ),
                                else_=graph_entities.c.aliases.op("||")(
                                    entity_insert.excluded.aliases
                                ),
                            ),
                            "updated_at": now,
                        },
                    )
                )
                canonical_row = (
                    conn.execute(
                        select(
                            graph_entities.c.canonical_name,
                            graph_entities.c.aliases,
                            graph_entities.c.extraction_confidence,
                        ).where(graph_entities.c.entity_id == entity_id)
                    )
                    .mappings()
                    .one()
                )
                canonical = canonical_row["canonical_name"]
                aliases = canonical_row["aliases"]
                entity_confidence = canonical_row["extraction_confidence"]
                raw_start, raw_end, exact = self._original_span(
                    chunk, raw.start_char, raw.end_char, mapping, original
                )
                span_id = stable_id(
                    "span",
                    snapshot,
                    chunk.document_id,
                    chunk.chunk_id,
                    raw.start_char,
                    raw.end_char,
                )
                mention_id = stable_id(
                    "graph-mention",
                    snapshot,
                    chunk.document_id,
                    chunk.chunk_id,
                    raw.start_char,
                    raw.end_char,
                    entity_id,
                )
                aliases_key = digest(json.dumps(aliases, ensure_ascii=False, sort_keys=True))
                conn.execute(
                    pg_insert(graph_entity_mentions)
                    .values(
                        mention_id=mention_id,
                        entity_id=entity_id,
                        snapshot_revision=snapshot,
                        document_id=chunk.document_id,
                        chunk_id=chunk.chunk_id,
                        source_span_id=span_id,
                        start_char=raw.start_char,
                        end_char=raw.end_char,
                        original_start_offset=raw_start,
                        original_end_offset=raw_end,
                        exact_text=exact,
                        extraction_confidence=raw.confidence,
                        extractor_metadata={
                            "name": self.entity_extractor.name,
                            "version": self.entity_extractor.version,
                            "config": config["entity_config"],
                            "resolution_method": resolution.method,
                            "resolution_scope": resolution.scope,
                        },
                        created_at=now,
                    )
                    .on_conflict_do_nothing(index_elements=[graph_entity_mentions.c.mention_id])
                )
                self.projection.enqueue(
                    conn,
                    stable_id(
                        "graph-outbox",
                        "entity",
                        entity_id,
                        aliases_key,
                    ),
                    f"entity:{entity_id}:{aliases_key}",
                    snapshot,
                    "entity",
                    {
                        "entity_id": str(entity_id),
                        "corpus_id": corpus,
                        "snapshot_revision": str(snapshot),
                        "canonical_name": canonical,
                        "normalized_name": normalized_name,
                        "entity_type": entity_type,
                        "aliases": aliases,
                        "confidence": entity_confidence,
                        "active": True,
                    },
                    now,
                )
                self.projection.enqueue(
                    conn,
                    stable_id("graph-outbox", "mention", mention_id),
                    f"mention:{mention_id}",
                    snapshot,
                    "mention",
                    {
                        "mention_id": str(mention_id),
                        "entity_id": str(entity_id),
                        "entity_type": entity_type,
                        "corpus_id": corpus,
                        "snapshot_revision": str(snapshot),
                        "document_id": str(chunk.document_id),
                        "chunk_id": str(chunk.chunk_id),
                        "source_span_id": str(span_id),
                        "start_char": raw.start_char,
                        "end_char": raw.end_char,
                        "original_start_offset": raw_start,
                        "original_end_offset": raw_end,
                        "exact_text": exact,
                        "confidence": raw.confidence,
                        "active": True,
                    },
                    now,
                )

            raw_relations = self.relation_extractor.extract(chunk.text, raw_mentions)
            for relation in raw_relations:
                self._validate_confidence(relation.confidence)
                subject_id = resolved.get((relation.subject_start, relation.subject_end))
                object_id = resolved.get((relation.object_start, relation.object_end))
                if subject_id is None or object_id is None:
                    continue
                if not 0 <= relation.evidence_start < relation.evidence_end <= len(chunk.text):
                    raise ValueError("Relation extractor returned an invalid evidence span")
                if (
                    not relation.predicate.strip()
                    or not relation.relation_type.strip()
                    or not relation.evidence_start
                    <= relation.subject_start
                    < relation.subject_end
                    <= relation.evidence_end
                    or not relation.evidence_start
                    <= relation.object_start
                    < relation.object_end
                    <= relation.evidence_end
                ):
                    raise ValueError(
                        "Relation evidence must contain its subject and object mentions"
                    )
                exact_normalized = chunk.text[relation.evidence_start : relation.evidence_end]
                if exact_normalized != relation.evidence_text:
                    raise ValueError("Relation evidence does not match its chunk span")
                qualifiers = dict(sorted(relation.qualifiers.items()))
                assertion_id = stable_id(
                    "graph-assertion",
                    snapshot,
                    subject_id,
                    relation.predicate.casefold(),
                    object_id,
                    relation.relation_type.upper(),
                    json.dumps(qualifiers, sort_keys=True, separators=(",", ":")),
                )
                conn.execute(
                    pg_insert(graph_relation_assertions)
                    .values(
                        assertion_id=assertion_id,
                        snapshot_revision=snapshot,
                        subject_entity_id=subject_id,
                        predicate=relation.predicate,
                        object_entity_id=object_id,
                        relation_type=relation.relation_type.upper(),
                        qualifiers=qualifiers,
                        extraction_confidence=relation.confidence,
                        extractor_metadata={
                            "name": self.relation_extractor.name,
                            "version": self.relation_extractor.version,
                            "config": config["relation_config"],
                        },
                        created_at=now,
                    )
                    .on_conflict_do_nothing(
                        index_elements=[graph_relation_assertions.c.assertion_id]
                    )
                )
                raw_start, raw_end, exact = self._original_span(
                    chunk, relation.evidence_start, relation.evidence_end, mapping, original
                )
                evidence_id = stable_id(
                    "graph-evidence",
                    assertion_id,
                    snapshot,
                    chunk.document_id,
                    chunk.chunk_id,
                    relation.evidence_start,
                    relation.evidence_end,
                )
                span_id = stable_id(
                    "span",
                    snapshot,
                    chunk.document_id,
                    chunk.chunk_id,
                    relation.evidence_start,
                    relation.evidence_end,
                )
                conn.execute(
                    pg_insert(graph_relation_evidence)
                    .values(
                        evidence_id=evidence_id,
                        assertion_id=assertion_id,
                        snapshot_revision=snapshot,
                        document_id=chunk.document_id,
                        chunk_id=chunk.chunk_id,
                        source_span_id=span_id,
                        start_char=relation.evidence_start,
                        end_char=relation.evidence_end,
                        original_start_offset=raw_start,
                        original_end_offset=raw_end,
                        exact_text=exact,
                        extraction_confidence=relation.confidence,
                        extractor_metadata={
                            "name": self.relation_extractor.name,
                            "version": self.relation_extractor.version,
                            "config": config["relation_config"],
                        },
                        created_at=now,
                    )
                    .on_conflict_do_nothing(index_elements=[graph_relation_evidence.c.evidence_id])
                )
                assertion_payload = {
                    "assertion_id": str(assertion_id),
                    "snapshot_revision": str(snapshot),
                    "corpus_id": corpus,
                    "subject_entity_id": str(subject_id),
                    "object_entity_id": str(object_id),
                    "predicate": relation.predicate,
                    "relation_type": relation.relation_type.upper(),
                    "qualifiers": qualifiers,
                    "confidence": relation.confidence,
                    "active": True,
                }
                self.projection.enqueue(
                    conn,
                    stable_id("graph-outbox", "assertion", assertion_id),
                    f"assertion:{assertion_id}",
                    snapshot,
                    "assertion",
                    assertion_payload,
                    now,
                )
                evidence_payload = {
                    "evidence_id": str(evidence_id),
                    "assertion_id": str(assertion_id),
                    "snapshot_revision": str(snapshot),
                    "corpus_id": corpus,
                    "document_id": str(chunk.document_id),
                    "chunk_id": str(chunk.chunk_id),
                    "source_span_id": str(span_id),
                    "start_char": relation.evidence_start,
                    "end_char": relation.evidence_end,
                    "original_start_offset": raw_start,
                    "original_end_offset": raw_end,
                    "exact_text": exact,
                    "confidence": relation.confidence,
                    "active": True,
                }
                self.projection.enqueue(
                    conn,
                    stable_id("graph-outbox", "evidence", evidence_id),
                    f"evidence:{evidence_id}",
                    snapshot,
                    "evidence",
                    evidence_payload,
                    now,
                )

    @staticmethod
    def _original_span(
        chunk: IndexedChunk, start: int, end: int, mapping: list[tuple[int, int]], original: str
    ) -> tuple[int, int, str]:
        absolute_start = chunk.document_start + start
        absolute_end = chunk.document_start + end
        if not 0 <= absolute_start < absolute_end <= len(mapping):
            raise ValueError("Span cannot be mapped to the original extracted text")
        raw_start = mapping[absolute_start][0]
        raw_end = mapping[absolute_end - 1][1]
        return raw_start, raw_end, original[raw_start:raw_end]

    @staticmethod
    def _validate_confidence(value: float | None) -> None:
        if value is not None and (not math.isfinite(value) or not 0 <= value <= 1):
            raise ValueError("Extractor confidence must be finite and between 0 and 1")
