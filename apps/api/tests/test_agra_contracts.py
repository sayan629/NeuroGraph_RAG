from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.schemas.agra import (
    AGRAActionType,
    AGRAAnswerReadyHandoff,
    AGRABudgetLimits,
    AGRACompleteWitnessAssessment,
    AGRACompleteWitnessRelation,
    AGRAControllerMode,
    AGRADecision,
    AGRAEntityRequirement,
    AGRAEvidenceReference,
    AGRAEvidenceRequirement,
    AGRAEvidenceSufficiency,
    AGRAExecutionRequest,
    AGRAPlanStatus,
    AGRAQueryPlan,
    AGRARelationRequirement,
    AGRASourceVerificationMode,
)


def plan(snapshot):
    subject = AGRAEntityRequirement(
        entity_key="person",
        canonical_name="Ada Lovelace",
        aliases=["Augusta Ada King"],
        entity_id=uuid4(),
    )
    object_ = AGRAEntityRequirement(
        entity_key="institution", canonical_name="Analytical Engine", aliases=["engine"]
    )
    relation = AGRARelationRequirement(
        relation_key="authorship",
        subject_key="person",
        predicate="designed",
        object_key="institution",
        qualifiers={"time": "1843"},
        evidence=AGRAEvidenceRequirement(
            min_supporting_passages=2,
            min_distinct_source_groups=2,
            require_canonical_source_spans=True,
        ),
    )
    return AGRAQueryPlan(
        plan_id=uuid4(),
        snapshot_revision=snapshot,
        plan_version="dataset-plan-v1",
        validator_name="benchmark-adapter",
        validator_version="1.0",
        complete=True,
        entities=[subject, object_],
        relations=[relation],
        plan_metadata={"split": "development"},
    )


def test_external_plan_preserves_entities_relations_and_evidence_constraints():
    snapshot = uuid4()
    supplied = plan(snapshot)
    request = AGRAExecutionRequest(
        query="Who designed the Analytical Engine?",
        snapshot_revision=snapshot,
        mode=AGRAControllerMode.WITH_SOURCE_VERIFICATION,
        plans=[supplied],
        budget=AGRABudgetLimits(max_iterations=5, max_verification_calls=4),
    )

    assert len(request.plans) == 1
    assert request.plans[0].relations[0].predicate == "designed"
    assert request.plans[0].entities[0].aliases == ["Augusta Ada King"]
    assert request.plans[0].relations[0].evidence.min_supporting_passages == 2
    assert request.plans[0].relations[0].evidence.min_distinct_source_groups == 2
    assert request.budget.max_verification_calls == 4


def test_plan_must_match_the_requested_snapshot():
    with pytest.raises(ValidationError, match="plan snapshot"):
        AGRAExecutionRequest(
            query="Who designed the Analytical Engine?",
            snapshot_revision=uuid4(),
            plans=[plan(uuid4())],
        )


def test_plan_requires_declared_endpoints_and_unique_keys():
    snapshot = uuid4()
    valid = plan(snapshot).model_dump()
    valid["relations"][0]["object_key"] = "missing-entity"
    with pytest.raises(ValidationError, match="declared entity keys"):
        AGRAQueryPlan.model_validate(valid)


def test_planless_request_is_allowed_but_does_not_create_a_plan():
    request = AGRAExecutionRequest(query="What happened next?", snapshot_revision=uuid4(), plans=[])

    assert request.plans == []
    assert request.seed_entity_ids == []
    assert AGRAActionType.ABSTAIN.value == "ABSTAIN"


def test_budget_rejects_unbounded_limits():
    with pytest.raises(ValidationError):
        AGRABudgetLimits(max_iterations=31)


def test_answer_ready_handoff_requires_complete_witness_and_real_citation_refs():
    witness = AGRACompleteWitnessAssessment(
        plan_id=uuid4(),
        plan_version="dataset-plan-v1",
        plan_complete=True,
        complete=True,
        source_verification_mode=AGRASourceVerificationMode.DISABLED_ABLATION,
        obligations=[
            AGRACompleteWitnessRelation(
                relation_key="authorship",
                relation_assertion_ids=[uuid4()],
                candidate_passage_count=1,
                supported_passage_count=None,
                distinct_source_group_count=1,
                evidence_requirements_met=True,
                source_verification_passed=None,
                complete=True,
            )
        ],
        binding_compatible=True,
        unresolved_material_contradiction=False,
    )
    sufficiency = AGRAEvidenceSufficiency(
        plan_status=AGRAPlanStatus.VALID,
        complete_witness_passed=True,
        gate_variant=AGRASourceVerificationMode.DISABLED_ABLATION,
        minimum_hop_support=1,
        hop_coverage=1,
        relevance=0.9,
        uncertainty=0,
        sufficiency_score=0.9,
        threshold_sufficiency=0.8,
        threshold_uncertainty=0.2,
        supporting_evidence_count=1,
        contradicting_evidence_count=0,
        uncertain_evidence_count=0,
        unavailable_evidence_count=0,
        provenance_validity=1,
        evidence_coverage=1,
        source_diversity=1,
        explanation="The supplied complete plan has one fully covered obligation.",
        configuration_version="agra-v1",
    )
    evidence = AGRAEvidenceReference(
        snapshot_revision=uuid4(),
        document_id=uuid4(),
        chunk_id=uuid4(),
        source_span_id=uuid4(),
        start_char=0,
        end_char=10,
        original_start_offset=0,
        original_end_offset=10,
    )
    handoff = AGRAAnswerReadyHandoff(
        mode=AGRAControllerMode.WITHOUT_SOURCE_VERIFICATION,
        source_verification_status=AGRASourceVerificationMode.DISABLED_ABLATION,
        witness=witness,
        sufficiency=sufficiency,
        qualifying_evidence=[evidence],
        citation_references=[evidence],
        decision_rationale="The matched evidence satisfies the configured baseline gate.",
    )

    assert handoff.decision == AGRADecision.ANSWER
    assert handoff.decision_stage.value == "answer_ready"
    assert handoff.generated_answer is None
    assert handoff.citation_references[0].chunk_id == evidence.chunk_id

    incomplete = handoff.model_dump()
    incomplete["witness"]["complete"] = False
    with pytest.raises(ValidationError, match="complete passing witness"):
        AGRAAnswerReadyHandoff.model_validate(incomplete)
