from datetime import UTC, datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.schemas.contracts import SourceSpan
from app.schemas.retrieval import IndexedChunk, OriginalSource
from app.services.documents import (
    ExtractedDocument,
    InvalidDocument,
    digest,
    mapped_normalization,
    stable_id,
)


class ChunkingConfig(BaseModel):
    size: int = Field(default=800, ge=1, le=8192)
    overlap: int = Field(default=120, ge=0)
    minimum: int = Field(default=160, ge=1)
    maximum: int = Field(default=1000, ge=1, le=8192)
    mode: Literal["fixed", "structural"] = "structural"

    @model_validator(mode="after")
    def ordered(self) -> Self:
        if not self.minimum <= self.size <= self.maximum or self.overlap >= self.minimum:
            # The minimum must exceed overlap so every window advances.
            raise ValueError("Require overlap < minimum <= size <= maximum")
        return self


def windows(text: str, config: ChunkingConfig):
    start = 0
    while start < len(text):
        end = min(start + config.size, len(text))
        if config.mode == "structural" and end < len(text):
            lower = start + config.minimum
            for boundary in ("\n\n", "\n", ". ", " "):
                split = text.rfind(boundary, lower - len(boundary), end)
                if split >= 0 and split + len(boundary) >= lower:
                    end = split + len(boundary)
                    break
        if 0 < len(text) - end < config.minimum and len(text) - start <= config.maximum:
            end = len(text)
        if text[start:end].strip():
            yield start, end
        if end == len(text):
            break
        start = end - config.overlap


def chunk_document(
    document: ExtractedDocument,
    snapshot: UUID,
    document_id: UUID,
    config: ChunkingConfig,
    max_chunks: int = 10000,
) -> list[IndexedChunk]:
    chunks: list[IndexedChunk] = []
    original_base = normalized_base = 0
    version_id = stable_id("document-version", snapshot, document_id)
    now = datetime.now(UTC)
    for section in document.sections:
        text, mapping = mapped_normalization(section.text)
        for start, end in windows(text, config):
            if len(chunks) >= max_chunks:
                raise InvalidDocument("Snapshot exceeds the chunk limit")
            value = text[start:end]
            raw_start, raw_end = mapping[start][0], mapping[end - 1][1]
            absolute_start, absolute_end = normalized_base + start, normalized_base + end
            chunk_id = stable_id("chunk", snapshot, document_id, absolute_start, absolute_end)
            source = OriginalSource(
                source_span_id=stable_id("span", snapshot, document_id, chunk_id, 0, len(value)),
                pointer=SourceSpan(
                    snapshot_revision=str(snapshot),
                    document_id=str(document_id),
                    chunk_id=str(chunk_id),
                    start_char=0,
                    end_char=len(value),
                ),
                original_text=section.text[raw_start:raw_end],
                source_start_offset=original_base + raw_start,
                source_end_offset=original_base + raw_end,
                page_number=section.page,
                heading=section.heading,
            )
            chunks.append(
                IndexedChunk(
                    chunk_id=chunk_id,
                    document_id=document_id,
                    document_version_id=version_id,
                    snapshot_revision=snapshot,
                    chunk_index=len(chunks),
                    text=value,
                    document_start=absolute_start,
                    document_end=absolute_end,
                    text_sha256=digest(value),
                    source_group=stable_id("origin", snapshot, document_id),
                    sources=[source],
                    created_at=now,
                )
            )
        normalized_base += len(text)
        original_base += len(section.text)
    return chunks
