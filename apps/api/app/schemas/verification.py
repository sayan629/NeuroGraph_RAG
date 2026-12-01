from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.graph import Probability


class VerificationClassification(StrEnum):
    SUPPORTED = "SUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    INSUFFICIENT = "INSUFFICIENT"
    UNCERTAIN = "UNCERTAIN"
    SOURCE_UNAVAILABLE = "SOURCE_UNAVAILABLE"
    MIXED = "MIXED"


class SupportKind(StrEnum):
    DIRECT = "direct"
    INDIRECT = "indirect"
    CONTRADICTORY = "contradictory"
    CO_OCCURRENCE = "co_occurrence"
    MISSING_RELATION_CUE = "missing_relation_cue"
    AMBIGUOUS = "ambiguous"
    UNAVAILABLE = "unavailable"


class VerificationRunStatus(StrEnum):
    ACCEPTED = "accepted"
    RUNNING = "running"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class SourceResolutionStatus(StrEnum):
    ACTIVE = "active"
    WITHDRAWN = "withdrawn"
    UNAVAILABLE = "unavailable"


class VerificationMethodMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    method_name: Annotated[str, Field(min_length=1, max_length=128)]
    method_version: Annotated[str, Field(min_length=1, max_length=64)]
    model_name: Annotated[str, Field(min_length=1, max_length=256)] | None = None
    model_version: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    configuration_version: Annotated[str, Field(min_length=1, max_length=64)]
    configuration_digest: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    score_is_calibrated: bool = False
    calibration_dataset: Annotated[str, Field(max_length=256)] | None = None
    calibration_target: Annotated[str, Field(max_length=256)] | None = None

    @model_validator(mode="after")
    def calibration_metadata_is_complete(self) -> Self:
        if self.score_is_calibrated and (
            not self.calibration_dataset or not self.calibration_target
        ):
            raise ValueError("Calibrated scores require a dataset and target")
        return self


class SourceSpanReference(BaseModel):
    """Canonical chunk-relative pointer plus Phase 5 evidence aliases and expectations."""

    model_config = ConfigDict(extra="forbid")

    evidence_id: UUID
    snapshot_revision: UUID
    document_id: UUID
    chunk_id: UUID
    source_span_id: UUID
    start_char: Annotated[int, Field(ge=0)]
    end_char: Annotated[int, Field(gt=0)]
    original_start_offset: Annotated[int, Field(ge=0)]
    original_end_offset: Annotated[int, Field(gt=0)]
    expected_exact_text: Annotated[str, Field(max_length=32_768)] | None = None

    @model_validator(mode="after")
    def valid_intervals(self) -> Self:
        if self.start_char >= self.end_char:
            raise ValueError("Normalized source interval must be non-empty")
        if self.original_start_offset >= self.original_end_offset:
            raise ValueError("Original source interval must be non-empty")
        if (
            self.expected_exact_text is not None
            and len(self.expected_exact_text)
            != self.original_end_offset - self.original_start_offset
        ):
            raise ValueError("Expected source text does not match its original interval")
        return self


class EvidenceVerificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assertion_id: UUID
    source: SourceSpanReference
    idempotency_key: Annotated[str, Field(min_length=1, max_length=128)] | None = None


class VerificationBatchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    requests: Annotated[list[EvidenceVerificationRequest], Field(min_length=1, max_length=100)]

    @model_validator(mode="after")
    def bounded_expected_text(self) -> Self:
        if sum(len(item.source.expected_exact_text or "") for item in self.requests) > 131_072:
            raise ValueError("Batch expected source text exceeds the configured request bound")
        return self


class EvidenceSupportAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    classification: VerificationClassification
    support_kind: SupportKind
    explanation: Annotated[str, Field(max_length=2000)]
    score: Probability | None = None
    score_is_calibrated: bool = False


class ContradictionAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    detected: bool
    verification_ids: list[UUID] = Field(default_factory=list)
    source_references: list[SourceSpanReference] = Field(default_factory=list)
    explanation: Annotated[str, Field(max_length=2000)]


class EvidenceUncertaintyAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    present: bool
    verification_ids: list[UUID] = Field(default_factory=list)
    source_references: list[SourceSpanReference] = Field(default_factory=list)
    reasons: list[Annotated[str, Field(min_length=1, max_length=256)]] = Field(default_factory=list)


class EvidenceVerificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verification_id: UUID
    run_id: UUID
    assertion_id: UUID
    snapshot_revision: UUID
    document_id: UUID
    chunk_id: UUID
    evidence_id: UUID
    source_span_id: UUID
    start_char: int
    end_char: int
    original_start_offset: int
    original_end_offset: int
    exact_source_text: Annotated[str, Field(max_length=2_000_000)] | None = None
    surrounding_context: Annotated[str, Field(max_length=2_000_000)] | None = None
    source_status: SourceResolutionStatus
    subject: Annotated[str, Field(min_length=1, max_length=512)]
    predicate: Annotated[str, Field(min_length=1, max_length=128)]
    object: Annotated[str, Field(min_length=1, max_length=512)]
    assessment: EvidenceSupportAssessment
    method: VerificationMethodMetadata
    executed_at: datetime
    latency_ms: Annotated[int, Field(ge=0)]
    retryable: bool = False
    error_code: Annotated[str, Field(max_length=128)] | None = None
    error_message: Annotated[str, Field(max_length=1000)] | None = None


class RelationSupportAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assessment_id: UUID
    run_id: UUID
    assertion_id: UUID
    snapshot_revision: UUID
    classification: VerificationClassification
    verification_ids: list[UUID]
    contradiction: ContradictionAssessment
    uncertainty: EvidenceUncertaintyAssessment
    supporting_evidence_count: Annotated[int, Field(ge=0)]
    contradicting_evidence_count: Annotated[int, Field(ge=0)]
    insufficient_evidence_count: Annotated[int, Field(ge=0)]
    uncertain_evidence_count: Annotated[int, Field(ge=0)]
    unavailable_evidence_count: Annotated[int, Field(ge=0)]
    provenance_validity: Probability | None
    evidence_coverage: Probability | None
    evidence_diversity: Probability | None
    distinct_source_group_count: Annotated[int, Field(ge=0)]
    active_evidence_count: Annotated[int, Field(ge=0)]
    support_score: Probability | None
    contradiction_score: Probability | None
    uncertainty_score: Probability | None
    created_at: datetime
    component_features: dict[str, Any] = Field(default_factory=dict)


class VerificationItemError(BaseModel):
    model_config = ConfigDict(extra="forbid")

    index: Annotated[int, Field(ge=0)]
    assertion_id: UUID
    evidence_id: UUID
    error_code: Annotated[str, Field(min_length=1, max_length=128)]
    message: Annotated[str, Field(max_length=1000)]
    retryable: bool = False


class VerificationBatchResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    batch_id: UUID
    results: list[EvidenceVerificationResult]
    errors: list[VerificationItemError]


class VerificationHistoryPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[EvidenceVerificationResult]
    total: Annotated[int, Field(ge=0)]
    limit: Annotated[int, Field(ge=1, le=200)]
    offset: Annotated[int, Field(ge=0)]


class RelationVerificationHistory(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latest_assessment: RelationSupportAssessment | None
    history: VerificationHistoryPage


class VerificationHealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service: str = "verification"
    status: str


class VerificationConfigResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected_method: str
    method_version: str
    configuration_version: str
    configuration_digest: str
    available_methods: list[str]
    model_name: str | None
    model_version: str | None
    scores_calibrated: bool
    max_batch_size: int
    max_page_size: int
    max_relation_evidence: int
