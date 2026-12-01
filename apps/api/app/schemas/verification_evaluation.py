from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

GoldClass = Literal["SUPPORTED", "CONTRADICTED", "INSUFFICIENT", "UNCERTAIN"]


class VerificationEvaluationExample(BaseModel):
    model_config = ConfigDict(extra="forbid")

    example_id: Annotated[str, Field(min_length=1, max_length=128)]
    split: Literal["train", "development", "test"]
    source_group: UUID
    assertion_id: UUID
    snapshot_revision: UUID
    document_id: UUID
    chunk_id: UUID
    source_span_id: UUID
    start_char: Annotated[int, Field(ge=0)]
    end_char: Annotated[int, Field(gt=0)]
    original_start_offset: Annotated[int, Field(ge=0)]
    original_end_offset: Annotated[int, Field(gt=0)]
    subject: Annotated[str, Field(min_length=1, max_length=512)]
    subject_aliases: list[Annotated[str, Field(min_length=1, max_length=512)]] = Field(
        default_factory=list
    )
    predicate: Annotated[str, Field(min_length=1, max_length=128)]
    object: Annotated[str, Field(min_length=1, max_length=512)]
    object_aliases: list[Annotated[str, Field(min_length=1, max_length=512)]] = Field(
        default_factory=list
    )
    qualifiers: dict[str, str] = Field(default_factory=dict)
    exact_source_text: Annotated[str, Field(min_length=1, max_length=2_000_000)]
    source_span_valid: bool
    gold_class: GoldClass
    support_kind: Literal[
        "direct", "indirect", "contradictory", "co_occurrence", "missing_relation_cue", "ambiguous"
    ]
    annotator_ids: list[Annotated[str, Field(min_length=1, max_length=128)]] = Field(min_length=1)
    adjudicated: bool = False
    adjudication_note: Annotated[str, Field(max_length=2000)] | None = None

    @model_validator(mode="after")
    def valid_offsets(self) -> Self:
        if self.start_char >= self.end_char:
            raise ValueError("Normalized source interval must be non-empty")
        if self.original_start_offset >= self.original_end_offset:
            raise ValueError("Original source interval must be non-empty")
        return self
