from datetime import datetime
from enum import StrEnum
from typing import Annotated, Any, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, FiniteFloat, StringConstraints, model_validator

from app.schemas.verification import (
    EvidenceVerificationResult,
    RelationSupportAssessment,
    SourceSpanReference,
    VerificationClassification,
)

NonEmpty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
BoundedText = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4096)
]
Score = Annotated[FiniteFloat, Field(ge=0, le=1)]


class AGRAControllerMode(StrEnum):
    WITHOUT_SOURCE_VERIFICATION = "without_source_verification"
    WITH_SOURCE_VERIFICATION = "with_source_verification"


class AGRAActionType(StrEnum):
    DENSE_RETRIEVE = "DENSE_RETRIEVE"
    SPARSE_RETRIEVE = "SPARSE_RETRIEVE"
    HYBRID_RETRIEVE = "HYBRID_RETRIEVE"
    GRAPH_EXPAND = "GRAPH_EXPAND"
    VERIFY_EVIDENCE = "VERIFY_EVIDENCE"
    REASSESS_EVIDENCE = "REASSESS_EVIDENCE"
    ANSWER = "ANSWER"
    ABSTAIN = "ABSTAIN"


class AGRAActionStatus(StrEnum):
    SUCCEEDED = "succeeded"
    PARTIAL = "partial"
    FAILED = "failed"
    SKIPPED = "skipped"


class AGRADecision(StrEnum):
    ANSWER = "ANSWER"
    RETRIEVE = "RETRIEVE"
    ABSTAIN = "ABSTAIN"


class AGRADecisionStage(StrEnum):
    ANSWER_READY = "answer_ready"
    FINAL_RELEASE = "final_release"


class AGRAPlanStatus(StrEnum):
    VALID = "valid"
    UNAVAILABLE = "unavailable"
    INVALID = "invalid"


class AGRARunStatus(StrEnum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class AGRARetrievalChannel(StrEnum):
    DENSE = "dense"
    SPARSE = "sparse"
    HYBRID = "hybrid"
    GRAPH = "graph"


class AGRASourceVerificationMode(StrEnum):
    ENABLED = "enabled"
    DISABLED_ABLATION = "disabled_ablation"
    UNAVAILABLE = "unavailable"


class AGRAEvidenceReference(BaseModel):
    """A canonical passage/span pointer. IDs are copied from existing Phase 4/5 records."""

    model_config = ConfigDict(extra="forbid")

    snapshot_revision: UUID
    document_id: UUID
    chunk_id: UUID
    source_span_id: UUID
    start_char: Annotated[int, Field(ge=0)]
    end_char: Annotated[int, Field(gt=0)]
    original_start_offset: Annotated[int, Field(ge=0)]
    original_end_offset: Annotated[int, Field(gt=0)]
    evidence_id: UUID | None = None
    assertion_id: UUID | None = None
    source_group: UUID | None = None
    retrieval_channel: AGRARetrievalChannel | None = None
    retrieval_rank: Annotated[int, Field(ge=1)] | None = None
    retrieval_score: FiniteFloat | None = None

    @model_validator(mode="after")
    def valid_intervals(self) -> Self:
        if self.start_char >= self.end_char:
            raise ValueError("Normalized source interval must be non-empty")
        if self.original_start_offset >= self.original_end_offset:
            raise ValueError("Original source interval must be non-empty")
        if self.assertion_id is None and self.evidence_id is not None:
            raise ValueError("Graph evidence requires its relation assertion ID")
        return self


class AGRAEntityRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_key: Annotated[str, Field(pattern=r"^[A-Za-z0-9_.:-]{1,64}$")]
    canonical_name: Annotated[str, Field(min_length=1, max_length=512)]
    aliases: Annotated[
        list[Annotated[str, Field(min_length=1, max_length=512)]], Field(max_length=20)
    ] = Field(default_factory=list)
    entity_id: UUID | None = None


class AGRAEvidenceRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    min_supporting_passages: Annotated[int, Field(ge=1, le=20)] = 1
    min_distinct_source_groups: Annotated[int, Field(ge=1, le=20)] = 1
    required_source_groups: Annotated[list[UUID], Field(max_length=20)] = Field(
        default_factory=list
    )
    require_canonical_source_spans: bool = True

    @model_validator(mode="after")
    def valid_source_requirements(self) -> Self:
        if len(set(self.required_source_groups)) != len(self.required_source_groups):
            raise ValueError("Required source groups must be unique")
        if self.required_source_groups and self.min_distinct_source_groups < len(
            self.required_source_groups
        ):
            raise ValueError("Minimum distinct sources cannot be below required source groups")
        return self


class AGRARelationRequirement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relation_key: Annotated[str, Field(pattern=r"^[A-Za-z0-9_.:-]{1,64}$")]
    subject_key: Annotated[str, Field(pattern=r"^[A-Za-z0-9_.:-]{1,64}$")]
    predicate: Annotated[str, Field(min_length=1, max_length=128)]
    object_key: Annotated[str, Field(pattern=r"^[A-Za-z0-9_.:-]{1,64}$")]
    qualifiers: dict[
        Annotated[str, Field(min_length=1, max_length=64)], Annotated[str, Field(max_length=512)]
    ] = Field(default_factory=dict, max_length=32)
    assertion_id: UUID | None = None
    evidence: AGRAEvidenceRequirement = Field(default_factory=AGRAEvidenceRequirement)


class AGRAQueryPlan(BaseModel):
    """Externally prepared query plan; its obligations are preserved verbatim."""

    model_config = ConfigDict(extra="forbid")

    plan_id: UUID
    snapshot_revision: UUID
    plan_version: Annotated[str, Field(min_length=1, max_length=64)]
    validator_name: Annotated[str, Field(min_length=1, max_length=128)]
    validator_version: Annotated[str, Field(min_length=1, max_length=64)]
    complete: bool = True
    entities: Annotated[list[AGRAEntityRequirement], Field(min_length=2, max_length=40)]
    relations: Annotated[list[AGRARelationRequirement], Field(min_length=1, max_length=20)]
    plan_metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_relation_bindings(self) -> Self:
        entity_keys = [entity.entity_key for entity in self.entities]
        relation_keys = [relation.relation_key for relation in self.relations]
        if len(entity_keys) != len(set(entity_keys)):
            raise ValueError("Entity requirement keys must be unique")
        if len(relation_keys) != len(set(relation_keys)):
            raise ValueError("Relation requirement keys must be unique")
        known = set(entity_keys)
        if any(
            relation.subject_key not in known or relation.object_key not in known
            for relation in self.relations
        ):
            raise ValueError("Each required relation must reference declared entity keys")
        if self.plan_id in {entity.entity_id for entity in self.entities if entity.entity_id}:
            raise ValueError("Plan and entity identifiers must not be conflated")
        return self


class AGRABudgetLimits(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_iterations: Annotated[int, Field(ge=1, le=30)] = 8
    max_dense_calls: Annotated[int, Field(ge=0, le=10)] = 2
    max_sparse_calls: Annotated[int, Field(ge=0, le=10)] = 2
    max_hybrid_calls: Annotated[int, Field(ge=0, le=10)] = 2
    max_graph_expansions: Annotated[int, Field(ge=0, le=10)] = 3
    max_verification_calls: Annotated[int, Field(ge=0, le=20)] = 10
    max_graph_depth: Annotated[int, Field(ge=1, le=5)] = 2
    max_results_per_action: Annotated[int, Field(ge=1, le=100)] = 20
    max_elapsed_seconds: Annotated[float, Field(gt=0, le=600)] | None = None


class AGRAExecutionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query_id: UUID | None = None
    query: BoundedText
    snapshot_revision: UUID
    mode: AGRAControllerMode = AGRAControllerMode.WITH_SOURCE_VERIFICATION
    plans: Annotated[list[AGRAQueryPlan], Field(max_length=5)] = Field(default_factory=list)
    seed_entity_ids: Annotated[list[UUID], Field(max_length=16)] = Field(default_factory=list)
    budget: AGRABudgetLimits | None = None
    top_k: Annotated[int, Field(ge=1, le=100)] = 10

    @model_validator(mode="after")
    def plan_matches_snapshot(self) -> Self:
        if any(plan.snapshot_revision != self.snapshot_revision for plan in self.plans):
            raise ValueError("Every query plan snapshot must match the requested snapshot")
        if len({plan.plan_id for plan in self.plans}) != len(self.plans):
            raise ValueError("Query plan IDs must be unique")
        if len(set(self.seed_entity_ids)) != len(self.seed_entity_ids):
            raise ValueError("Seed entity IDs must be unique")
        return self


class AGRAReplayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_run_id: UUID
    mode: AGRAControllerMode | None = None
    paired_ablation: bool = False


class AGRAQueryState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query_id: UUID | None
    query: BoundedText
    snapshot_revision: UUID
    plan_status: AGRAPlanStatus
    plan_ids: Annotated[list[UUID], Field(max_length=5)] = Field(default_factory=list)
    plan_versions: Annotated[list[str], Field(max_length=5)] = Field(default_factory=list)
    entity_count: Annotated[int, Field(ge=0)] | None = None
    required_relation_count: Annotated[int, Field(ge=0)] | None = None
    complexity_features: dict[str, int | bool | str | None] = Field(default_factory=dict)


class AGRAEvidenceItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    reference: AGRAEvidenceReference
    text_digest: Annotated[str, Field(pattern=r"^[a-f0-9]{64}$")]
    text_length: Annotated[int, Field(ge=1)]
    normalized_relevance: Score | None = None


class AGRAEvidenceState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: Annotated[list[AGRAEvidenceItem], Field(max_length=500)] = Field(default_factory=list)
    source_group_count: Annotated[int, Field(ge=0)] | None = None
    chunk_count: Annotated[int, Field(ge=0)] | None = None
    duplicate_ratio: Score | None = None
    coverage: Score | None = None


class AGRAGraphRelationState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    assertion_id: UUID
    snapshot_revision: UUID
    subject_entity_id: UUID
    predicate: Annotated[str, Field(min_length=1, max_length=128)]
    object_entity_id: UUID
    qualifiers: dict[str, str] = Field(default_factory=dict)
    evidence_references: Annotated[list[SourceSpanReference], Field(max_length=1000)] = Field(
        default_factory=list
    )
    extraction_confidence: Score | None = None
    verification_classification: VerificationClassification | None = None
    verification_run_id: UUID | None = None
    verification_ids: Annotated[list[UUID], Field(max_length=1000)] = Field(default_factory=list)


class AGRAGraphEntityState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_id: UUID
    snapshot_revision: UUID
    canonical_name: Annotated[str, Field(min_length=1, max_length=512)]
    aliases: Annotated[
        list[Annotated[str, Field(min_length=1, max_length=512)]], Field(max_length=20)
    ] = Field(default_factory=list)
    entity_type: Annotated[str, Field(min_length=1, max_length=128)]
    extraction_confidence: Score | None = None


class AGRAGraphState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_ids: Annotated[list[UUID], Field(max_length=500)] = Field(default_factory=list)
    entities: Annotated[list[AGRAGraphEntityState], Field(max_length=500)] = Field(
        default_factory=list
    )
    relations: Annotated[list[AGRAGraphRelationState], Field(max_length=1000)] = Field(
        default_factory=list
    )
    expansion_depth: Annotated[int, Field(ge=0)] = 0
    frontier_entity_ids: Annotated[list[UUID], Field(max_length=500)] = Field(default_factory=list)
    visited_assertion_ids: Annotated[list[UUID], Field(max_length=5000)] = Field(
        default_factory=list
    )


class AGRAVerificationState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    mode: AGRASourceVerificationMode
    completed: bool | None = None
    assessed_assertion_ids: Annotated[list[UUID], Field(max_length=1000)] = Field(
        default_factory=list
    )
    supporting_count: Annotated[int, Field(ge=0)] | None = None
    contradicting_count: Annotated[int, Field(ge=0)] | None = None
    uncertain_count: Annotated[int, Field(ge=0)] | None = None
    unavailable_count: Annotated[int, Field(ge=0)] | None = None
    relation_assessments: Annotated[list[RelationSupportAssessment], Field(max_length=1000)] = (
        Field(default_factory=list)
    )
    verification_result_ids: Annotated[list[UUID], Field(max_length=5000)] = Field(
        default_factory=list
    )


class AGRAResourceUse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dense_calls: Annotated[int, Field(ge=0)] = 0
    sparse_calls: Annotated[int, Field(ge=0)] = 0
    hybrid_calls: Annotated[int, Field(ge=0)] = 0
    graph_expansions: Annotated[int, Field(ge=0)] = 0
    verification_calls: Annotated[int, Field(ge=0)] = 0
    iterations: Annotated[int, Field(ge=0)] = 0
    elapsed_ms: Annotated[int, Field(ge=0)] = 0
    tokens: Annotated[int, Field(ge=0)] | None = None
    measured_cost: Annotated[float, Field(ge=0)] | None = None


class AGRABudgetState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limits: AGRABudgetLimits
    consumed: AGRAResourceUse = Field(default_factory=AGRAResourceUse)
    remaining_iterations: Annotated[int, Field(ge=0)]
    remaining_dense_calls: Annotated[int, Field(ge=0)]
    remaining_sparse_calls: Annotated[int, Field(ge=0)]
    remaining_hybrid_calls: Annotated[int, Field(ge=0)]
    remaining_graph_expansions: Annotated[int, Field(ge=0)]
    remaining_verification_calls: Annotated[int, Field(ge=0)]


class AGRACompleteWitnessRelation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    relation_key: str
    relation_assertion_ids: list[UUID] = Field(default_factory=list)
    candidate_passage_count: Annotated[int, Field(ge=0)]
    supported_passage_count: Annotated[int, Field(ge=0)] | None = None
    distinct_source_group_count: Annotated[int, Field(ge=0)]
    evidence_requirements_met: bool
    source_verification_passed: bool | None = None
    complete: bool
    missing_requirements: list[str] = Field(default_factory=list)
    evidence_references: list[AGRAEvidenceReference] = Field(default_factory=list)
    verification_ids: list[UUID] = Field(default_factory=list)


class AGRACompleteWitnessAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_id: UUID | None
    plan_version: str | None
    plan_complete: bool
    complete: bool
    source_verification_mode: AGRASourceVerificationMode
    obligations: list[AGRACompleteWitnessRelation] = Field(default_factory=list)
    missing_obligation_keys: list[str] = Field(default_factory=list)
    binding_compatible: bool | None = None
    unsupported_reliant_relation_ids: list[UUID] = Field(default_factory=list)
    unresolved_material_contradiction: bool | None = None
    reason_codes: list[str] = Field(default_factory=list)


class AGRAEvidenceSufficiency(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan_status: AGRAPlanStatus
    complete_witness_passed: bool
    gate_variant: AGRASourceVerificationMode
    minimum_hop_support: Score | None = None
    hop_coverage: Score | None = None
    relevance: Score | None = None
    uncertainty: Score | None = None
    sufficiency_score: Score | None = None
    score_is_calibrated: bool = False
    threshold_sufficiency: Score
    threshold_uncertainty: Score
    supporting_evidence_count: Annotated[int, Field(ge=0)] | None
    contradicting_evidence_count: Annotated[int, Field(ge=0)] | None
    uncertain_evidence_count: Annotated[int, Field(ge=0)] | None
    unavailable_evidence_count: Annotated[int, Field(ge=0)] | None
    provenance_validity: Score | None = None
    evidence_coverage: Score | None = None
    source_diversity: Score | None = None
    missing_features: list[str] = Field(default_factory=list)
    contradiction_flags: list[str] = Field(default_factory=list)
    uncertainty_flags: list[str] = Field(default_factory=list)
    explanation: Annotated[str, Field(max_length=4000)]
    configuration_version: Annotated[str, Field(min_length=1, max_length=64)]


class AGRAStateSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")

    iteration: Annotated[int, Field(ge=0)]
    query: AGRAQueryState
    evidence: AGRAEvidenceState
    graph: AGRAGraphState
    verification: AGRAVerificationState
    sufficiency: AGRAEvidenceSufficiency
    budget: AGRABudgetState
    assessment_stale: bool = False
    attempted_action_keys: Annotated[list[str], Field(max_length=1000)] = Field(
        default_factory=list
    )
    failure_codes: Annotated[list[str], Field(max_length=200)] = Field(default_factory=list)


class AGRAControllerState(BaseModel):
    """Observable Phase 2 controller state, with bounded memory and explicit unknowns."""

    model_config = ConfigDict(extra="forbid")

    t: Annotated[int, Field(ge=0)]
    q: AGRAQueryState
    E: AGRAEvidenceState
    G: AGRAGraphState
    V: AGRAVerificationState
    C: AGRAEvidenceSufficiency
    B: AGRABudgetState
    attempted_action_keys: Annotated[list[str], Field(max_length=1000)] = Field(
        default_factory=list
    )
    failure_codes: Annotated[list[str], Field(max_length=200)] = Field(default_factory=list)


class AGRAIterationState(BaseModel):
    model_config = ConfigDict(extra="forbid")

    iteration: Annotated[int, Field(ge=1)]
    state_before: AGRAStateSnapshot
    selected_action: AGRAActionType
    state_after: AGRAStateSnapshot | None = None
    failure_code: Annotated[str, Field(max_length=128)] | None = None


class AGRAActionTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action_id: UUID
    iteration: Annotated[int, Field(ge=1)]
    action: AGRAActionType
    status: AGRAActionStatus
    parameters: dict[str, Any] = Field(default_factory=dict)
    rationale: Annotated[str, Field(max_length=4000)]
    output_evidence: list[AGRAEvidenceReference] = Field(default_factory=list)
    output_assertion_ids: list[UUID] = Field(default_factory=list)
    output_verification_ids: list[UUID] = Field(default_factory=list)
    reserved: AGRAResourceUse = Field(default_factory=AGRAResourceUse)
    consumed: AGRAResourceUse = Field(default_factory=AGRAResourceUse)
    started_at: datetime
    completed_at: datetime
    error_code: Annotated[str, Field(max_length=128)] | None = None


class AGRAExecutionTrace(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: UUID
    query_id: UUID | None
    snapshot_revision: UUID
    mode: AGRAControllerMode
    policy_name: Annotated[str, Field(min_length=1, max_length=128)]
    policy_version: Annotated[str, Field(min_length=1, max_length=64)]
    configuration_version: Annotated[str, Field(min_length=1, max_length=64)]
    initial_state: AGRAStateSnapshot
    final_state: AGRAStateSnapshot
    actions: Annotated[list[AGRAActionTrace], Field(max_length=30)] = Field(default_factory=list)
    iterations: Annotated[list[AGRAIterationState], Field(max_length=30)] = Field(
        default_factory=list
    )
    final_decision: AGRADecision
    final_reason_codes: list[str] = Field(default_factory=list)
    final_rationale: Annotated[str, Field(max_length=4000)]
    started_at: datetime
    completed_at: datetime
    elapsed_ms: Annotated[int, Field(ge=0)]


class AGRAAnswerReadyHandoff(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: AGRADecision = AGRADecision.ANSWER
    decision_stage: AGRADecisionStage = AGRADecisionStage.ANSWER_READY
    mode: AGRAControllerMode
    source_verification_status: AGRASourceVerificationMode
    generated_answer: None = None
    witness: AGRACompleteWitnessAssessment
    sufficiency: AGRAEvidenceSufficiency
    qualifying_evidence: Annotated[list[AGRAEvidenceReference], Field(min_length=1, max_length=200)]
    citation_references: Annotated[list[AGRAEvidenceReference], Field(min_length=1, max_length=200)]
    relation_assessments: Annotated[list[RelationSupportAssessment], Field(max_length=100)] = Field(
        default_factory=list
    )
    verification_results: Annotated[list[EvidenceVerificationResult], Field(max_length=500)] = (
        Field(default_factory=list)
    )
    contradiction_assessments: Annotated[list[RelationSupportAssessment], Field(max_length=100)] = (
        Field(default_factory=list)
    )
    uncertainty_assessments: Annotated[list[RelationSupportAssessment], Field(max_length=100)] = (
        Field(default_factory=list)
    )
    decision_rationale: Annotated[str, Field(min_length=1, max_length=4000)]
    phase8_required: bool = True

    @model_validator(mode="after")
    def handoff_requires_complete_witness(self) -> Self:
        if not self.witness.complete or not self.sufficiency.complete_witness_passed:
            raise ValueError("ANSWER handoff requires a complete passing witness")
        if not self.qualifying_evidence or not self.citation_references:
            raise ValueError("ANSWER handoff requires canonical evidence and citation references")
        return self


class AGRARunResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: UUID
    query_id: UUID | None
    snapshot_revision: UUID
    mode: AGRAControllerMode
    status: AGRARunStatus
    decision: AGRADecision
    decision_stage: AGRADecisionStage | None
    handoff: AGRAAnswerReadyHandoff | None = None
    final_state: AGRAStateSnapshot
    rationale: Annotated[str, Field(min_length=1, max_length=4000)]
    trace_available: bool = True
    started_at: datetime
    completed_at: datetime
    elapsed_ms: Annotated[int, Field(ge=0)]

    @model_validator(mode="after")
    def decision_contract(self) -> Self:
        if self.decision == AGRADecision.ANSWER:
            if self.decision_stage != AGRADecisionStage.ANSWER_READY or self.handoff is None:
                raise ValueError("Phase 7 ANSWER must include an answer-ready handoff")
        elif self.handoff is not None or self.decision_stage is not None:
            raise ValueError("Only an answer-ready decision can include a handoff")
        return self


class AGRARunSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: UUID
    query_id: UUID | None
    snapshot_revision: UUID
    mode: AGRAControllerMode
    status: AGRARunStatus
    decision: AGRADecision
    policy_version: str
    configuration_version: str
    created_at: datetime
    elapsed_ms: Annotated[int, Field(ge=0)]
    resource_use: AGRAResourceUse


class AGRARunPage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[AGRARunSummary]
    total: Annotated[int, Field(ge=0)]
    limit: Annotated[int, Field(ge=1, le=100)]
    offset: Annotated[int, Field(ge=0)]


class AGRATraceResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    run_id: UUID
    trace: AGRAExecutionTrace


class AGRAPairedReplayResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_run_id: UUID
    mode_a: AGRARunResponse
    mode_b: AGRARunResponse
    candidate_stream_matched: bool
    match_scope: Annotated[str, Field(min_length=1, max_length=1000)]
    action_sequences_differ: bool
    stop_decisions_differ: bool
    replay_exact: bool = False
    limitations: list[str] = Field(default_factory=list)


class AGRASingleReplayResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_run_id: UUID
    run: AGRARunResponse
    replay_exact: bool = False
    match_scope: Annotated[str, Field(min_length=1, max_length=1000)]
    limitations: list[str] = Field(default_factory=list)


class AGRAConfigResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    policy_name: str
    policy_version: str
    configuration_version: str
    controller_modes: list[AGRAControllerMode]
    default_budgets: AGRABudgetLimits
    hard_budgets: AGRABudgetLimits
    threshold_sufficiency: Score
    threshold_uncertainty: Score
    supports_replay: bool
    answer_semantics: str = "answer_ready_handoff"
    final_answer_generation: bool = False


class AGRAHealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str
    dependencies: dict[str, str]
