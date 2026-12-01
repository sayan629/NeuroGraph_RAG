from datetime import datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, Field, FiniteFloat, StringConstraints, model_validator

from app.schemas.contracts import SourceSpan


class OriginalSource(BaseModel):
    source_span_id: UUID
    pointer: SourceSpan
    original_text: str
    source_start_offset: int
    source_end_offset: int
    page_number: int | None = None
    heading: str | None = None

    @model_validator(mode="after")
    def original_bounds(self) -> Self:
        if (
            self.source_start_offset < 0
            or self.source_end_offset <= self.source_start_offset
            or self.source_end_offset - self.source_start_offset != len(self.original_text)
            or (self.page_number is not None and self.page_number < 1)
        ):
            raise ValueError("Invalid original source interval")
        return self


class IndexedChunk(BaseModel):
    chunk_id: UUID
    snapshot_revision: UUID
    document_id: UUID
    document_version_id: UUID
    chunk_index: int
    text: str
    document_start: int
    document_end: int
    text_sha256: str
    source_group: UUID
    sources: Annotated[list[OriginalSource], Field(min_length=1)]
    token_count: int | None = None
    created_at: datetime

    @model_validator(mode="after")
    def matching_pointers(self) -> Self:
        for source in self.sources:
            pointer = source.pointer
            if (
                pointer.document_id != str(self.document_id)
                or pointer.chunk_id != str(self.chunk_id)
                or pointer.snapshot_revision != str(self.snapshot_revision)
                or pointer.end_char is None
                or pointer.end_char > len(self.text)
            ):
                raise ValueError("Source pointer does not resolve within the indexed chunk")
        return self


class RetrievalHit(IndexedChunk):
    embedding_id: UUID | None = None
    source_span_id: UUID
    original_text: str
    page_number: int | None
    source_start_offset: int
    source_end_offset: int
    retrieval_score: FiniteFloat
    dense_score: FiniteFloat | None = None
    sparse_score: FiniteFloat | None = None
    fused_score: FiniteFloat | None = None
    retrieval_method: Literal["dense", "sparse", "hybrid"]
    rank: Annotated[int, Field(ge=1)]
    metadata: dict[str, str]


class SearchResponse(BaseModel):
    results: list[RetrievalHit]
    warnings: list[str]


class SearchRequest(BaseModel):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096)]
    snapshot_revision: UUID
    top_k: Annotated[int, Field(ge=1)] = 10
    score_threshold: Annotated[FiniteFloat, Field(ge=-1, le=1)] | None = None


class DocumentSummary(BaseModel):
    document_id: UUID
    snapshot_revision: UUID
    document_version_id: UUID
    filename: str
    media_type: str
    chunk_count: int
