"""Draft research contracts. No retrieval routes currently consume these models."""

from typing import Annotated, Literal, Self

from pydantic import BaseModel, Field, FiniteFloat, model_validator

Nonnegative = Annotated[int, Field(ge=0)]
Budget = dict[str, Annotated[FiniteFloat, Field(ge=0)]]


class Document(BaseModel):
    id: str
    title: str
    snapshot_revision: str


class DocumentChunk(BaseModel):
    id: str
    document_id: str
    snapshot_revision: str
    text: str


class SourceSpan(BaseModel):
    document_id: str
    chunk_id: str
    snapshot_revision: str
    start_char: Nonnegative | None
    end_char: Nonnegative | None

    @model_validator(mode="after")
    def ordered_offsets(self) -> Self:
        if self.start_char is None and self.end_char is None:
            return self
        if self.start_char is None or self.end_char is None or self.start_char >= self.end_char:
            raise ValueError("Provide two ordered offsets or two null offsets")
        return self


class GraphEntity(BaseModel):
    id: str
    label: str


class GraphRelation(BaseModel):
    id: str
    subject_id: str
    predicate: str
    object_id: str
    qualifiers: dict[str, str]
    sources: list[SourceSpan]
    extraction_score: Annotated[FiniteFloat, Field(ge=0, le=1)] | None


class RetrievalRequest(BaseModel):
    query: Annotated[str, Field(min_length=1)]
    budget: Budget
    max_rounds: Nonnegative


class ClaimCitation(BaseModel):
    claim: Annotated[str, Field(min_length=1)]
    sources: Annotated[list[SourceSpan], Field(min_length=1)]


class Answer(BaseModel):
    decision: Literal["ANSWER"]
    answer: str
    citations: Annotated[list[ClaimCitation], Field(min_length=1)]


class Retrieve(BaseModel):
    decision: Literal["RETRIEVE"]
    action: str


class Abstain(BaseModel):
    decision: Literal["ABSTAIN"]
    reason: str


RetrievalResponse = Annotated[Answer | Retrieve | Abstain, Field(discriminator="decision")]


class Experiment(BaseModel):
    id: str
    configuration_revision: str


class AlgorithmExecution(BaseModel):
    id: str
    experiment_id: str | None
    round: Nonnegative
    remaining_budget: Budget
    outcome: RetrievalResponse
