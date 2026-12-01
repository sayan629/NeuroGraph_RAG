from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Self
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    FiniteFloat,
    StringConstraints,
    model_validator,
)

from app.schemas.agra import AGRAControllerMode, AGRAEvidenceReference
from app.schemas.verification import (
    SourceResolutionStatus,
    VerificationClassification,
    VerificationMethodMetadata,
)

NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
AnswerText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20_000)
]


class AnswerOutcome(StrEnum):
    ANSWER_RELEASED = "ANSWER_RELEASED"
    ABSTAINED = "ABSTAINED"
    GENERATION_FAILED = "GENERATION_FAILED"
    VERIFICATION_FAILED = "VERIFICATION_FAILED"
    INVALID_HANDOFF = "INVALID_HANDOFF"


class ClaimVerificationStatus(StrEnum):
    SUPPORTED = "SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    UNCERTAIN = "UNCERTAIN"
    INVALID_CITATION = "INVALID_CITATION"


class CitationStatus(StrEnum):
    VERIFIED = "VERIFIED"
    INVALID = "INVALID"
    IRRELEVANT = "IRRELEVANT"
    UNSUPPORTED = "UNSUPPORTED"
    CONTRADICTED = "CONTRADICTED"
    UNCERTAIN = "UNCERTAIN"


class EvidenceEligibility(StrEnum):
    ELIGIBLE = "ELIGIBLE"
    CONTRADICTORY = "CONTRADICTORY"
    UNCERTAIN = "UNCERTAIN"
    INSUFFICIENT = "INSUFFICIENT"
    SOURCE_UNAVAILABLE = "SOURCE_UNAVAILABLE"
    INVALID_PROVENANCE = "INVALID_PROVENANCE"


class AnswerClaimType(StrEnum):
    RELATION = "relation"


class AnswerProposition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    subject: Annotated[str, Field(min_length=1, max_length=512)]
    subject_aliases: Annotated[
        list[Annotated[str, Field(min_length=1, max_length=512)]], Field(max_length=20)
    ] = Field(default_factory=list)
    predicate: Annotated[str, Field(min_length=1, max_length=128)]
    object: Annotated[str, Field(min_length=1, max_length=512)]
    object_aliases: Annotated[
        list[Annotated[str, Field(min_length=1, max_length=512)]], Field(max_length=20)
    ] = Field(default_factory=list)
    qualifiers: dict[str, str] = Field(default_factory=dict, max_length=32)


class PlannedAnswerClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: UUID
    claim_key: Annotated[str, Field(pattern=r"^[A-Za-z0-9_.:-]{1,64}$")]
    plan_id: UUID
    relation_key: str
    proposition: AnswerProposition
    claim_type: AnswerClaimType = AnswerClaimType.RELATION
    required_evidence_count: Annotated[int, Field(ge=1, le=20)]
    required_source_groups: list[UUID] = Field(default_factory=list, max_length=20)
    minimum_distinct_source_groups: Annotated[int, Field(ge=1, le=20)]
    related_assertion_ids: list[UUID] = Field(default_factory=list, max_length=100)
    criticality: str = "critical"
    verification_required: bool = True


class QualifiedAnswerEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    evidence_id: UUID
    reference: AGRAEvidenceReference
    exact_source_text: Annotated[str, Field(min_length=1, max_length=32_768)]
    source_group: UUID
    retrieval_channel: str | None = None
    retrieval_score: FiniteFloat | None = None
    assertion_id: UUID | None = None
    phase7_verification: VerificationClassification | None = None
    source_status: SourceResolutionStatus = SourceResolutionStatus.ACTIVE
    verification_result_id: UUID | None = None
    contradiction_detected: bool = False
    uncertainty_present: bool = False
    eligibility: EvidenceEligibility
    exclusion_reason: Annotated[str, Field(max_length=1000)] | None = None


class PlannedClaimEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: UUID
    evidence_ids: Annotated[list[UUID], Field(max_length=200)] = Field(default_factory=list)


class GeneratedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_key: Annotated[str, Field(pattern=r"^[A-Za-z0-9_.:-]{1,64}$")]
    text: AnswerText
    evidence_ids: Annotated[list[UUID], Field(min_length=1, max_length=20)]


class GeneratedDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claims: Annotated[list[GeneratedClaim], Field(min_length=1, max_length=20)]


class ClaimCitation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    citation_id: UUID
    answer_id: UUID
    claim_id: UUID
    citation_number: Annotated[int, Field(ge=1)] = 1
    evidence_id: UUID
    reference: AGRAEvidenceReference
    exact_quote: Annotated[str, Field(min_length=1, max_length=32_768)]
    source_status: SourceResolutionStatus
    verification_status: CitationStatus
    verification_result_id: UUID
    verifier: VerificationMethodMetadata


class ClaimVerificationResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verification_id: UUID
    answer_id: UUID
    claim_id: UUID
    claim_key: str
    evidence_id: UUID
    outcome: ClaimVerificationStatus
    citation_status: CitationStatus
    source_status: SourceResolutionStatus
    proposition_assessment: VerificationClassification
    rendered_claim_assessment: VerificationClassification
    explanation: Annotated[str, Field(min_length=1, max_length=2000)]
    verifier: VerificationMethodMetadata
    executed_at: datetime


class AnswerClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: UUID
    claim_key: str
    plan_id: UUID
    relation_key: str
    claim_type: AnswerClaimType
    proposition: AnswerProposition
    text: AnswerText
    critical: bool = True
    verification_status: ClaimVerificationStatus
    citation_ids: list[UUID] = Field(default_factory=list, max_length=100)
    verification_ids: list[UUID] = Field(default_factory=list, max_length=100)
    excluded_reason: Annotated[str, Field(max_length=1000)] | None = None


class ExcludedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: UUID
    claim_key: str
    text: Annotated[str, Field(max_length=4000)]
    reason: Annotated[str, Field(min_length=1, max_length=1000)]
    critical: bool


class GroundingAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    calibrated: bool = False
    required_claim_count: Annotated[int, Field(ge=0)]
    supported_claim_count: Annotated[int, Field(ge=0)]
    partially_supported_claim_count: Annotated[int, Field(ge=0)]
    unsupported_claim_count: Annotated[int, Field(ge=0)]
    contradicted_claim_count: Annotated[int, Field(ge=0)]
    uncertain_claim_count: Annotated[int, Field(ge=0)]
    missing_claim_keys: list[str] = Field(default_factory=list)
    explanation: Annotated[str, Field(max_length=4000)]
    configuration_version: Annotated[str, Field(min_length=1, max_length=64)]


class CitationAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    passed: bool
    citation_coverage: Annotated[float, Field(ge=0, le=1)]
    citation_count: Annotated[int, Field(ge=0)]
    verified_count: Annotated[int, Field(ge=0)]
    invalid_count: Annotated[int, Field(ge=0)]
    irrelevant_count: Annotated[int, Field(ge=0)]
    unsupported_count: Annotated[int, Field(ge=0)]
    contradicted_count: Annotated[int, Field(ge=0)]
    explanation: Annotated[str, Field(max_length=4000)]
    configuration_version: Annotated[str, Field(min_length=1, max_length=64)]


class GenerationMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: Annotated[str, Field(min_length=1, max_length=128)]
    model: Annotated[str, Field(min_length=1, max_length=256)] | None = None
    model_version: Annotated[str, Field(max_length=128)] | None = None
    temperature: Annotated[float, Field(ge=0, le=2)]
    max_output_tokens: Annotated[int, Field(ge=1, le=16_384)]
    timeout_seconds: Annotated[float, Field(gt=0, le=600)]
    retry_limit: Annotated[int, Field(ge=0, le=5)]
    prompt_version: Annotated[str, Field(min_length=1, max_length=64)]
    configuration_version: Annotated[str, Field(min_length=1, max_length=64)]
    configuration_digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    token_usage: Annotated[int, Field(ge=0)] | None = None
    measured_cost: Annotated[float, Field(ge=0)] | None = None
    generated_at: datetime
    duration_ms: Annotated[int, Field(ge=0)]


class AnswerTraceEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sequence: Annotated[int, Field(ge=0)]
    event_type: Annotated[str, Field(min_length=1, max_length=64)]
    status: Annotated[str, Field(min_length=1, max_length=32)]
    details: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class AnswerGenerationRequest(BaseModel):
    """The server loads a persisted Phase 7 handoff; clients cannot submit evidence text."""

    model_config = ConfigDict(extra="forbid")

    agra_run_id: UUID


class AnswerVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_id: UUID


class StoredAnswerHandoff(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: str = "phase7-answer-ready-v1"
    run_id: UUID
    query_id: UUID | None
    query: Annotated[str, Field(min_length=1, max_length=4096)]
    snapshot_revision: UUID
    mode: AGRAControllerMode
    decision: str
    decision_stage: str
    handoff: dict[str, Any]
    verification_result_ids: Annotated[list[UUID], Field(max_length=500)] = Field(
        default_factory=list
    )


class AnswerResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_id: UUID
    agra_run_id: UUID
    outcome: AnswerOutcome
    schema_version: str = "phase8-answer-v1"
    query: Annotated[str, Field(min_length=1, max_length=4096)]
    snapshot_revision: UUID
    answer_text: Annotated[str, Field(max_length=20_000)] | None = None
    claims: Annotated[list[AnswerClaim], Field(max_length=20)] = Field(default_factory=list)
    citations: Annotated[list[ClaimCitation], Field(max_length=200)] = Field(default_factory=list)
    evidence_references: Annotated[list[AGRAEvidenceReference], Field(max_length=200)] = Field(
        default_factory=list
    )
    evidence_qualifications: Annotated[list[QualifiedAnswerEvidence], Field(max_length=200)] = (
        Field(default_factory=list)
    )
    claim_verifications: Annotated[list[ClaimVerificationResult], Field(max_length=500)] = Field(
        default_factory=list
    )
    uncertainty_disclosures: list[str] = Field(default_factory=list, max_length=100)
    contradiction_disclosures: list[str] = Field(default_factory=list, max_length=100)
    excluded_claims: Annotated[list[ExcludedClaim], Field(max_length=20)] = Field(
        default_factory=list
    )
    grounding: GroundingAssessment
    citation_assessment: CitationAssessment
    generation: GenerationMetadata | None = None
    verifier: VerificationMethodMetadata
    generation_configuration_version: str
    verification_configuration_version: str
    agra_mode: AGRAControllerMode
    phase7_handoff_schema_version: str
    created_at: datetime
    reason_code: str | None = None
    rationale: Annotated[str, Field(min_length=1, max_length=4000)]

    @model_validator(mode="after")
    def validate_release(self) -> Self:
        if self.outcome == AnswerOutcome.ANSWER_RELEASED:
            if self.answer_text is None or not self.grounding.passed:
                raise ValueError("Released answers require passing grounding and answer text")
            if not self.citation_assessment.passed:
                raise ValueError("Released answers require passing citations")
            if not self.claims or not self.citations:
                raise ValueError("Released answers require factual claims and citation records")
            if any(
                claim.critical
                and (
                    claim.verification_status != ClaimVerificationStatus.SUPPORTED
                    or not claim.citation_ids
                )
                for claim in self.claims
            ):
                raise ValueError("Every released critical claim needs verified citation support")
            citations_by_id = {item.citation_id: item for item in self.citations}
            if any(
                citation_id not in citations_by_id
                or citations_by_id[citation_id].claim_id != claim.claim_id
                or citations_by_id[citation_id].verification_status != CitationStatus.VERIFIED
                for claim in self.claims
                if claim.critical
                for citation_id in claim.citation_ids
            ):
                raise ValueError("Released claims may reference only their verified citations")
        elif self.answer_text is not None:
            raise ValueError("Only released answers can expose answer text")
        return self


class AnswerSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_id: UUID
    agra_run_id: UUID
    outcome: AnswerOutcome
    query: Annotated[str, Field(min_length=1, max_length=4096)]
    snapshot_revision: UUID
    claim_count: Annotated[int, Field(ge=0)]
    citation_count: Annotated[int, Field(ge=0)]
    created_at: datetime


class AnswerPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[AnswerSummary]
    total: Annotated[int, Field(ge=0)]
    limit: Annotated[int, Field(ge=1, le=100)]
    offset: Annotated[int, Field(ge=0)]


class AnswerClaimPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_id: UUID
    items: list[AnswerClaim]


class AnswerCitationPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_id: UUID
    items: list[ClaimCitation]


class AnswerTraceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_id: UUID
    events: Annotated[list[AnswerTraceEvent], Field(max_length=200)]


class AnswerVerifyResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_id: UUID
    outcome: AnswerOutcome
    grounding: GroundingAssessment
    citation_assessment: CitationAssessment
    claim_verifications: Annotated[list[ClaimVerificationResult], Field(max_length=500)]
    verified_at: datetime


class AnswerConfigResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    model: str | None
    temperature: float
    max_output_tokens: int
    timeout_seconds: float
    retry_limit: int
    prompt_version: str
    generation_configuration_version: str
    verification_configuration_version: str
    verifier_name: str
    verifier_version: str
    provider_available: bool
    paid_provider_assumed: bool = False


class AnswerHealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service: str = "answers"
    status: str
    provider_available: bool
