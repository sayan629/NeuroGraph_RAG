import json
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import Engine, and_, func, insert, select, text, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.db.vector_store import VectorUnavailable
from app.models.documents import (
    chunks,
    documents,
    graph_projection_outbox,
    revisions,
    snapshots,
    vector_jobs,
)
from app.schemas.contracts import SourceSpan
from app.schemas.retrieval import DocumentSummary, IndexedChunk
from app.services.chunking import ChunkingConfig, chunk_document
from app.services.documents import NORMALIZATION_VERSION, ExtractedDocument, digest, stable_id


class DocumentConflict(ValueError):
    pass


class DocumentStore:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    @contextmanager
    def projection_lock(self) -> Iterator[None]:
        # Coordinates projection writes and withdrawals across workers using this database.
        with self.engine.begin() as conn:
            if not conn.scalar(text("SELECT pg_try_advisory_xact_lock(607435124)")):
                raise VectorUnavailable("Qdrant projection is busy")
            yield

    def publish(
        self,
        corpus: str,
        files: list[tuple[ExtractedDocument, bytes]],
        profile: ChunkingConfig,
        max_chunks: int = 10000,
    ) -> list[DocumentSummary]:
        names = [document.filename for document, _ in files]
        if not files or len(set(names)) != len(names):
            raise DocumentConflict("Provide distinct source filenames within the snapshot")
        manifest = digest(
            json.dumps(
                [
                    corpus,
                    NORMALIZATION_VERSION,
                    "chunk-v1",
                    profile.model_dump(),
                    sorted((doc.filename, doc.file_digest) for doc, _ in files),
                ],
                sort_keys=True,
            )
        )
        snapshot = stable_id("snapshot", manifest)
        summaries = []
        prepared = []
        chunk_count = 0
        for doc, raw in sorted(files, key=lambda entry: entry[0].filename):
            doc_id = stable_id("document", corpus, doc.filename)
            indexed = chunk_document(doc, snapshot, doc_id, profile, max_chunks - chunk_count)
            chunk_count += len(indexed)
            summaries.append(
                DocumentSummary(
                    document_id=doc_id,
                    snapshot_revision=snapshot,
                    document_version_id=stable_id("document-version", snapshot, doc_id),
                    filename=doc.filename,
                    media_type=doc.media_type,
                    chunk_count=len(indexed),
                )
            )
            prepared.append((doc, raw, doc_id, indexed))
        with self.engine.begin() as conn:
            # Serialize publication of the same manifest without changing an existing snapshot.
            conn.execute(
                pg_insert(snapshots)
                .values(
                    snapshot_revision=snapshot,
                    corpus_id=corpus,
                    manifest_sha256=manifest,
                    normalization_version=NORMALIZATION_VERSION,
                    chunking_profile={"version": "chunk-v1", **profile.model_dump()},
                )
                .on_conflict_do_nothing()
            )
            state = (
                conn.execute(
                    select(snapshots)
                    .where(snapshots.c.snapshot_revision == snapshot)
                    .with_for_update()
                )
                .mappings()
                .one()
            )
            if state["manifest_sha256"] != manifest:
                raise DocumentConflict("Snapshot manifest conflict")
            for doc, raw, doc_id, indexed in prepared:
                conn.execute(
                    pg_insert(documents)
                    .values(
                        document_id=doc_id,
                        corpus_id=corpus,
                        source_key=doc.filename,
                    )
                    .on_conflict_do_nothing()
                )
                logical = (
                    conn.execute(
                        select(documents).where(documents.c.document_id == doc_id).with_for_update()
                    )
                    .mappings()
                    .one()
                )
                if logical["withdrawn_at"] is not None:
                    raise DocumentConflict("The source document has been withdrawn")
                if state["published_at"] is not None:
                    revision = conn.execute(
                        select(revisions.c.original_sha256, revisions.c.text_sha256).where(
                            revisions.c.snapshot_revision == snapshot,
                            revisions.c.document_id == doc_id,
                        )
                    ).one_or_none()
                    if revision is None or tuple(revision) != (
                        doc.file_digest,
                        digest(doc.normalized_text),
                    ):
                        raise DocumentConflict(
                            "Published document revision conflicts with the upload"
                        )
                    continue
                conn.execute(
                    insert(revisions).values(
                        snapshot_revision=snapshot,
                        document_id=doc_id,
                        corpus_id=corpus,
                        title=doc.filename,
                        media_type=doc.media_type,
                        source_group=stable_id("origin", snapshot, doc_id),
                        text_sha256=digest(doc.normalized_text),
                        original_sha256=doc.file_digest,
                        original_file=raw,
                        original_text=doc.original_text,
                        normalized_text=doc.normalized_text,
                    )
                )
                rows = [
                    dict(
                        snapshot_revision=snapshot,
                        document_id=doc_id,
                        chunk_id=chunk.chunk_id,
                        chunk_index=chunk.chunk_index,
                        text=chunk.text,
                        text_sha256=chunk.text_sha256,
                        codepoint_length=len(chunk.text),
                        document_start=chunk.document_start,
                        document_end=chunk.document_end,
                        created_at=chunk.created_at,
                        sources=[source.model_dump(mode="json") for source in chunk.sources],
                    )
                    for chunk in indexed
                ]
                if rows:
                    conn.execute(insert(chunks), rows)
            if state["published_at"] is None:
                conn.execute(
                    update(snapshots)
                    .where(snapshots.c.snapshot_revision == snapshot)
                    .values(published_at=datetime.now(UTC))
                )
        return summaries

    def summaries(
        self,
        snapshot: UUID | None = None,
        document_id: UUID | None = None,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> list[DocumentSummary]:
        count = (
            select(func.count())
            .select_from(chunks)
            .where(
                chunks.c.snapshot_revision == revisions.c.snapshot_revision,
                chunks.c.document_id == revisions.c.document_id,
            )
            .scalar_subquery()
        )
        stmt = (
            select(
                revisions.c.document_id,
                revisions.c.snapshot_revision,
                revisions.c.title.label("filename"),
                revisions.c.media_type,
                count.label("chunk_count"),
            )
            .join(documents)
            .join(snapshots)
            .where(documents.c.withdrawn_at.is_(None), snapshots.c.published_at.is_not(None))
        )
        if snapshot is not None:
            stmt = stmt.where(revisions.c.snapshot_revision == snapshot)
        if document_id is not None:
            stmt = stmt.where(revisions.c.document_id == document_id)
        stmt = stmt.order_by(revisions.c.snapshot_revision, revisions.c.document_id)
        with self.engine.connect() as conn:
            rows = conn.execute(stmt.limit(limit).offset(offset)).mappings()
            return [
                DocumentSummary(
                    **dict(row),
                    document_version_id=stable_id(
                        "document-version", row["snapshot_revision"], row["document_id"]
                    ),
                )
                for row in rows
            ]

    def active_chunks(self, snapshot: UUID) -> list[IndexedChunk] | None:
        with self.engine.connect() as conn:
            exists = conn.scalar(
                select(snapshots.c.snapshot_revision).where(
                    snapshots.c.snapshot_revision == snapshot, snapshots.c.published_at.is_not(None)
                )
            )
            if exists is None:
                return None
            rows = conn.execute(
                select(chunks, revisions.c.source_group)
                .join(
                    revisions,
                    and_(
                        chunks.c.snapshot_revision == revisions.c.snapshot_revision,
                        chunks.c.document_id == revisions.c.document_id,
                    ),
                )
                .join(documents, documents.c.document_id == chunks.c.document_id)
                .where(chunks.c.snapshot_revision == snapshot, documents.c.withdrawn_at.is_(None))
                .order_by(chunks.c.document_id, chunks.c.chunk_index)
            ).mappings()
            return [
                IndexedChunk.model_validate(
                    dict(row)
                    | {
                        "document_version_id": stable_id(
                            "document-version", snapshot, row["document_id"]
                        ),
                    }
                )
                for row in rows
            ]

    def original_text(self, snapshot: UUID, document_id: UUID) -> str | None:
        with self.engine.connect() as conn:
            return conn.scalar(
                select(revisions.c.original_text)
                .join(snapshots)
                .where(
                    revisions.c.snapshot_revision == snapshot,
                    revisions.c.document_id == document_id,
                    snapshots.c.published_at.is_not(None),
                )
            )

    def snapshot_corpus(self, snapshot: UUID) -> str | None:
        with self.engine.connect() as conn:
            return conn.scalar(
                select(snapshots.c.corpus_id).where(
                    snapshots.c.snapshot_revision == snapshot,
                    snapshots.c.published_at.is_not(None),
                )
            )

    def resolve_span(
        self,
        pointer: SourceSpan,
        snapshot: UUID,
        *,
        allow_whole: bool = False,
        include_withdrawn: bool = False,
    ) -> str | None:
        try:
            revision = UUID(pointer.snapshot_revision)
            document_id = UUID(pointer.document_id)
            chunk_id = UUID(pointer.chunk_id)
        except ValueError:
            return None
        if revision != snapshot:
            return None
        stmt = (
            select(chunks.c.text)
            .join(documents, documents.c.document_id == chunks.c.document_id)
            .join(snapshots, snapshots.c.snapshot_revision == chunks.c.snapshot_revision)
            .where(
                chunks.c.snapshot_revision == snapshot,
                chunks.c.document_id == document_id,
                chunks.c.chunk_id == chunk_id,
                snapshots.c.published_at.is_not(None),
            )
        )
        if not include_withdrawn:
            stmt = stmt.where(documents.c.withdrawn_at.is_(None))
        with self.engine.connect() as conn:
            value = conn.scalar(stmt)
        if value is None:
            return None
        start, end = pointer.start_char, pointer.end_char
        if start is None and end is None:
            return value if allow_whole else None
        if start is None or end is None or not 0 <= start < end <= len(value):
            return None
        return value[start:end]

    def withdraw(self, document_id: UUID) -> bool:
        with self.engine.begin() as conn:
            row = conn.execute(
                select(documents.c.withdrawn_at)
                .where(documents.c.document_id == document_id)
                .with_for_update()
            ).one_or_none()
            if row is None:
                return False
            if row.withdrawn_at is None:
                now = datetime.now(UTC)
                conn.execute(
                    update(documents)
                    .where(documents.c.document_id == document_id)
                    .values(withdrawn_at=now)
                )
                conn.execute(insert(vector_jobs).values(document_id=document_id, created_at=now))
                revision_ids = conn.execute(
                    select(revisions.c.snapshot_revision).where(
                        revisions.c.document_id == document_id
                    )
                ).scalars()
                for snapshot_revision in revision_ids:
                    event_id = stable_id(
                        "graph-outbox", "deactivate", snapshot_revision, document_id
                    )
                    event_key = f"deactivate:{snapshot_revision}:{document_id}"
                    conn.execute(
                        pg_insert(graph_projection_outbox)
                        .values(
                            event_id=event_id,
                            event_key=event_key,
                            snapshot_revision=snapshot_revision,
                            event_type="deactivate",
                            payload={
                                "snapshot_revision": str(snapshot_revision),
                                "document_id": str(document_id),
                            },
                            attempts=0,
                            created_at=now,
                        )
                        .on_conflict_do_nothing(
                            index_elements=[graph_projection_outbox.c.event_key]
                        )
                    )
            return True

    def pending_cleanup(self, document_id: UUID) -> bool:
        with self.engine.connect() as conn:
            return (
                conn.scalar(
                    select(vector_jobs.c.document_id).where(
                        vector_jobs.c.document_id == document_id
                    )
                )
                is not None
            )

    def finish_cleanup(self, document_id: UUID) -> None:
        with self.engine.begin() as conn:
            conn.execute(vector_jobs.delete().where(vector_jobs.c.document_id == document_id))
