from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, model_validator

Probability = Annotated[FiniteFloat, Field(ge=0, le=1)]
NonEmpty = Annotated[str, Field(min_length=1, max_length=512)]


class GraphBuildStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    PARTIAL = "partial"
    FAILED = "failed"
    SUCCEEDED = "succeeded"


class EntityMention(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mention_id: UUID
    entity_id: UUID
    snapshot_revision: UUID
    document_id: UUID
    chunk_id: UUID
    source_span_id: UUID
    start_char: Annotated[int, Field(ge=0)]
    end_char: Annotated[int, Field(gt=0)]
    original_start_offset: Annotated[int, Field(ge=0)]
    original_end_offset: Annotated[int, Field(gt=0)]
    exact_text: Annotated[str, Field(min_length=1)]
    normalized_text: Annotated[str, Field(min_length=1)]
    entity_type: NonEmpty
    extraction_confidence: Probability | None = None
    extractor_metadata: dict[str, Any]
    created_at: datetime | None = None

    @model_validator(mode="after")
    def valid_intervals(self) -> Self:
        if self.start_char >= self.end_char:
            raise ValueError("Normalized mention interval must be non-empty")
        if len(self.normalized_text) != self.end_char - self.start_char:
            raise ValueError("Normalized mention text must match its normalized interval")
        if self.original_start_offset >= self.original_end_offset:
            raise ValueError("Original mention interval must be non-empty")
        if len(self.exact_text) != self.original_end_offset - self.original_start_offset:
            raise ValueError("Exact mention text must match its original interval")
        return self


class GraphEntity(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_id: UUID
    corpus_id: NonEmpty
    snapshot_revision: UUID
    canonical_name: NonEmpty
    normalized_name: NonEmpty
    entity_type: NonEmpty
    description: str | None = None
    aliases: list[str] = Field(default_factory=list)
    extraction_confidence: Probability | None = None
    mention_ids: list[UUID] = Field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None


class RelationEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: UUID
    assertion_id: UUID
    snapshot_revision: UUID
    document_id: UUID
    chunk_id: UUID
    source_span_id: UUID
    start_char: Annotated[int, Field(ge=0)]
    end_char: Annotated[int, Field(gt=0)]
    original_start_offset: Annotated[int, Field(ge=0)]
    original_end_offset: Annotated[int, Field(gt=0)]
    exact_text: Annotated[str, Field(min_length=1)]
    extraction_confidence: Probability | None = None
    extractor_metadata: dict[str, Any]
    created_at: datetime | None = None

    @model_validator(mode="after")
    def valid_intervals(self) -> Self:
        if self.start_char >= self.end_char:
            raise ValueError("Normalized evidence interval must be non-empty")
        if self.original_start_offset >= self.original_end_offset:
            raise ValueError("Original evidence interval must be non-empty")
        if len(self.exact_text) != self.original_end_offset - self.original_start_offset:
            raise ValueError("Exact evidence text must match its original interval")
        return self


class GraphRelation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assertion_id: UUID
    snapshot_revision: UUID
    subject_entity_id: UUID
    predicate: NonEmpty
    object_entity_id: UUID
    relation_type: NonEmpty
    qualifiers: dict[str, str] = Field(default_factory=dict)
    extraction_confidence: Probability | None = None
    evidence: list[RelationEvidence] = Field(min_length=1)
    created_at: datetime | None = None

    @model_validator(mode="after")
    def evidence_matches_assertion(self) -> Self:
        if any(
            record.assertion_id != self.assertion_id
            or record.snapshot_revision != self.snapshot_revision
            for record in self.evidence
        ):
            raise ValueError("Relation evidence must belong to this assertion and snapshot")
        return self


class GraphExtractionResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    snapshot_revision: UUID
    document_id: UUID
    chunk_id: UUID
    extractor_name: NonEmpty
    extractor_version: NonEmpty
    extractor_config: dict[str, Any]
    executed_at: datetime
    entities: list[EntityMention] = Field(default_factory=list)
    relations: list[GraphRelation] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def results_match_chunk(self) -> Self:
        if any(
            (item.snapshot_revision, item.document_id, item.chunk_id)
            != (self.snapshot_revision, self.document_id, self.chunk_id)
            for item in self.entities
        ):
            raise ValueError("Extracted entity mentions must point to this canonical chunk")
        if any(
            relation.snapshot_revision != self.snapshot_revision
            or any(
                (evidence.document_id, evidence.chunk_id) != (self.document_id, self.chunk_id)
                for evidence in relation.evidence
            )
            for relation in self.relations
        ):
            raise ValueError("Extracted relation evidence must point to this canonical chunk")
        return self


class GraphBuildJob(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: UUID
    snapshot_revision: UUID
    build_key: Annotated[str, Field(min_length=64, max_length=64)]
    status: GraphBuildStatus
    graph_schema_version: NonEmpty
    extractor_name: NonEmpty
    extractor_version: NonEmpty
    extractor_config: dict[str, Any]
    total_chunks: Annotated[int, Field(ge=0)]
    completed_chunks: Annotated[int, Field(ge=0)]
    failed_chunks: list[UUID] = Field(default_factory=list)
    chunk_errors: list[dict[str, str]] = Field(default_factory=list)
    error_summary: str | None = None
    created_at: datetime
    updated_at: datetime

    @model_validator(mode="after")
    def completed_not_exceed_total(self) -> Self:
        if self.completed_chunks > self.total_chunks:
            raise ValueError("Completed chunk count cannot exceed total chunks")
        if self.status == GraphBuildStatus.SUCCEEDED and (
            self.failed_chunks or self.completed_chunks != self.total_chunks
        ):
            raise ValueError("A successful build must complete every chunk without failures")
        return self


class GraphTraversalResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entities: list[GraphEntity]
    relations: list[GraphRelation]
    depth: Annotated[int, Field(ge=0)]
    snapshot_revision: UUID | None = None
    warnings: list[str] = Field(default_factory=list)
