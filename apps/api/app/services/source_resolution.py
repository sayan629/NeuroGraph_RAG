from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Engine, and_, select

from app.models.documents import (
    chunks,
    documents,
    graph_relation_assertions,
    graph_relation_evidence,
    revisions,
    snapshots,
)
from app.schemas.verification import SourceResolutionStatus, SourceSpanReference
from app.services.documents import digest, mapped_normalization, stable_id


class SourceResolutionError(ValueError):
    def __init__(self, code: str, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.code = code
        self.retryable = retryable


@dataclass(frozen=True)
class ResolvedSource:
    assertion_id: UUID
    evidence_id: UUID
    snapshot_revision: UUID
    document_id: UUID
    chunk_id: UUID
    source_span_id: UUID
    start_char: int
    end_char: int
    original_start_offset: int
    original_end_offset: int
    exact_source_text: str
    surrounding_context: str
    source_status: SourceResolutionStatus
    source_group: UUID


class CanonicalSourceResolver:
    """Resolve Phase 5 evidence through the immutable Phase 4 source tuple."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def resolve(
        self,
        assertion_id: UUID,
        reference: SourceSpanReference,
        *,
        expected_exact_text: str | None = None,
        context_window_characters: int = 128,
    ) -> ResolvedSource:
        evidence_stmt = (
            select(
                graph_relation_evidence, graph_relation_assertions.c.assertion_id.label("parent_id")
            )
            .join(
                graph_relation_assertions,
                and_(
                    graph_relation_assertions.c.assertion_id
                    == graph_relation_evidence.c.assertion_id,
                    graph_relation_assertions.c.snapshot_revision
                    == graph_relation_evidence.c.snapshot_revision,
                ),
            )
            .where(graph_relation_evidence.c.evidence_id == reference.evidence_id)
        )
        with self.engine.connect() as conn:
            evidence = conn.execute(evidence_stmt).mappings().one_or_none()
            if evidence is None:
                raise SourceResolutionError("evidence_not_found", "Graph evidence was not found")
            expected_evidence = (
                assertion_id,
                reference.snapshot_revision,
                reference.document_id,
                reference.chunk_id,
                reference.source_span_id,
                reference.start_char,
                reference.end_char,
                reference.original_start_offset,
                reference.original_end_offset,
            )
            stored_evidence = (
                evidence["parent_id"],
                evidence["snapshot_revision"],
                evidence["document_id"],
                evidence["chunk_id"],
                evidence["source_span_id"],
                evidence["start_char"],
                evidence["end_char"],
                evidence["original_start_offset"],
                evidence["original_end_offset"],
            )
            if stored_evidence != expected_evidence:
                raise SourceResolutionError(
                    "evidence_reference_mismatch",
                    "The supplied reference does not match the selected graph evidence",
                )
            expected_alias = stable_id(
                "span",
                reference.snapshot_revision,
                reference.document_id,
                reference.chunk_id,
                reference.start_char,
                reference.end_char,
            )
            if expected_alias != reference.source_span_id:
                raise SourceResolutionError(
                    "source_span_alias_mismatch", "The source span alias does not match its tuple"
                )
            stmt = (
                select(
                    chunks.c.text,
                    chunks.c.text_sha256,
                    chunks.c.document_start,
                    chunks.c.document_end,
                    chunks.c.codepoint_length,
                    revisions.c.normalized_text,
                    revisions.c.original_text,
                    revisions.c.source_group,
                    snapshots.c.published_at,
                    documents.c.withdrawn_at,
                )
                .join(
                    revisions,
                    and_(
                        revisions.c.snapshot_revision == chunks.c.snapshot_revision,
                        revisions.c.document_id == chunks.c.document_id,
                    ),
                )
                .join(
                    documents,
                    documents.c.document_id == revisions.c.document_id,
                )
                .join(
                    snapshots,
                    snapshots.c.snapshot_revision == revisions.c.snapshot_revision,
                )
                .where(
                    chunks.c.snapshot_revision == reference.snapshot_revision,
                    chunks.c.document_id == reference.document_id,
                    chunks.c.chunk_id == reference.chunk_id,
                )
            )
            canonical = conn.execute(stmt).mappings().one_or_none()
            if canonical is None:
                raise SourceResolutionError(
                    "canonical_source_missing", "Canonical document, snapshot, or chunk is missing"
                )
            if canonical["published_at"] is None:
                raise SourceResolutionError(
                    "snapshot_unpublished", "Evidence does not belong to a published snapshot"
                )

        chunk_text = canonical["text"]
        start, end = reference.start_char, reference.end_char
        if (
            canonical["codepoint_length"] != len(chunk_text)
            or digest(chunk_text) != canonical["text_sha256"]
            or not 0 <= start < end <= len(chunk_text)
        ):
            raise SourceResolutionError(
                "canonical_chunk_invalid", "Canonical chunk length, digest, or offsets are invalid"
            )
        absolute_start = canonical["document_start"] + start
        absolute_end = canonical["document_start"] + end
        normalized_text = canonical["normalized_text"]
        original_text = canonical["original_text"]
        if (
            canonical["document_end"] - canonical["document_start"] != len(chunk_text)
            or normalized_text[canonical["document_start"] : canonical["document_end"]]
            != chunk_text
            or not 0 <= absolute_start < absolute_end <= len(normalized_text)
        ):
            raise SourceResolutionError(
                "canonical_chunk_mismatch", "Chunk does not match its immutable document revision"
            )
        try:
            normalized_again, mapping = mapped_normalization(original_text)
        except (ValueError, IndexError) as exc:
            raise SourceResolutionError(
                "source_normalization_invalid",
                "Original source cannot be mapped to normalized text",
            ) from exc
        if normalized_again != normalized_text or absolute_end > len(mapping):
            raise SourceResolutionError(
                "source_normalization_mismatch", "Stored normalized and original text disagree"
            )
        original_start = mapping[absolute_start][0]
        original_end = mapping[absolute_end - 1][1]
        exact = original_text[original_start:original_end]
        context_start = max(0, absolute_start - context_window_characters)
        context_end = min(len(mapping), absolute_end + context_window_characters)
        context = original_text[mapping[context_start][0] : mapping[context_end - 1][1]]
        if (
            original_start != reference.original_start_offset
            or original_end != reference.original_end_offset
            or original_start != evidence["original_start_offset"]
            or original_end != evidence["original_end_offset"]
            or exact != evidence["exact_text"]
            or (expected_exact_text is not None and exact != expected_exact_text)
        ):
            raise SourceResolutionError(
                "source_excerpt_mismatch", "Stored source excerpt or original offsets do not match"
            )
        status = (
            SourceResolutionStatus.WITHDRAWN
            if canonical["withdrawn_at"] is not None
            else SourceResolutionStatus.ACTIVE
        )
        return ResolvedSource(
            assertion_id=assertion_id,
            evidence_id=reference.evidence_id,
            snapshot_revision=reference.snapshot_revision,
            document_id=reference.document_id,
            chunk_id=reference.chunk_id,
            source_span_id=reference.source_span_id,
            start_char=start,
            end_char=end,
            original_start_offset=original_start,
            original_end_offset=original_end,
            exact_source_text=exact,
            surrounding_context=context,
            source_status=status,
            source_group=canonical["source_group"],
        )
