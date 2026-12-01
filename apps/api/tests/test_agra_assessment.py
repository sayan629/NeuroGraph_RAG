from datetime import UTC, datetime
from uuid import uuid4

from app.schemas.agra import (
    AGRAControllerMode,
    AGRAEntityRequirement,
    AGRAEvidenceRequirement,
    AGRAPlanStatus,
    AGRAQueryPlan,
    AGRARelationRequirement,
    AGRASourceVerificationMode,
)
from app.schemas.graph import GraphEntity, GraphRelation, RelationEvidence
from app.schemas.verification import (
    EvidenceSupportAssessment,
    EvidenceVerificationResult,
    SourceResolutionStatus,
    SupportKind,
    VerificationClassification,
    VerificationMethodMetadata,
)
from app.services.agra_assessment import assess_witnesses
from app.services.documents import stable_id
from app.services.evidence_assessment import assess_relation


def fixture(*, min_passages=1, min_groups=1):
    snapshot, subject_id, object_id, assertion_id, evidence_id, group_id = [
        uuid4() for _ in range(6)
    ]
    plan_id = uuid4()
    entities = [
        GraphEntity(
            entity_id=subject_id,
            corpus_id="fixture",
            snapshot_revision=snapshot,
            canonical_name="Ada Lovelace",
            normalized_name="ada lovelace",
            entity_type="PERSON",
        ),
        GraphEntity(
            entity_id=object_id,
            corpus_id="fixture",
            snapshot_revision=snapshot,
            canonical_name="Analytical Engine",
            normalized_name="analytical engine",
            entity_type="CONCEPT",
        ),
    ]
    source = RelationEvidence(
        evidence_id=evidence_id,
        assertion_id=assertion_id,
        snapshot_revision=snapshot,
        document_id=uuid4(),
        chunk_id=uuid4(),
        source_span_id=uuid4(),
        start_char=0,
        end_char=19,
        original_start_offset=0,
        original_end_offset=19,
        exact_text="Ada designed Engine",
        extractor_metadata={},
    )
    relation = GraphRelation(
        assertion_id=assertion_id,
        snapshot_revision=snapshot,
        subject_entity_id=subject_id,
        predicate="designed",
        object_entity_id=object_id,
        relation_type="DESIGN",
        qualifiers={"year": "1843"},
        evidence=[source],
    )
    plan = AGRAQueryPlan(
        plan_id=plan_id,
        snapshot_revision=snapshot,
        plan_version="test-v1",
        validator_name="test-fixture",
        validator_version="1",
        entities=[
            AGRAEntityRequirement(
                entity_key="author", canonical_name="Ada Lovelace", entity_id=subject_id
            ),
            AGRAEntityRequirement(
                entity_key="work", canonical_name="Analytical Engine", entity_id=object_id
            ),
        ],
        relations=[
            AGRARelationRequirement(
                relation_key="design",
                subject_key="author",
                predicate="designed",
                object_key="work",
                qualifiers={"year": "1843"},
                evidence=AGRAEvidenceRequirement(
                    min_supporting_passages=min_passages,
                    min_distinct_source_groups=min_groups,
                ),
            )
        ],
    )
    source_groups = {(assertion_id, evidence_id): group_id}
    return snapshot, plan, entities, relation, source_groups, assertion_id, evidence_id, group_id


def verification_result(
    assertion_id, evidence_id, group_id, classification, snapshot=None, source=None
):
    del group_id
    if source is None:
        source = RelationEvidence(
            evidence_id=evidence_id,
            assertion_id=assertion_id,
            snapshot_revision=snapshot,
            document_id=uuid4(),
            chunk_id=uuid4(),
            source_span_id=uuid4(),
            start_char=0,
            end_char=19,
            original_start_offset=0,
            original_end_offset=19,
            exact_text="Ada designed Engine",
            extractor_metadata={},
        )
    return EvidenceVerificationResult(
        verification_id=stable_id("test-verification", assertion_id, evidence_id, classification),
        run_id=uuid4(),
        assertion_id=assertion_id,
        snapshot_revision=source.snapshot_revision,
        document_id=source.document_id,
        chunk_id=source.chunk_id,
        evidence_id=evidence_id,
        source_span_id=source.source_span_id,
        start_char=source.start_char,
        end_char=source.end_char,
        original_start_offset=source.original_start_offset,
        original_end_offset=source.original_end_offset,
        exact_source_text=source.exact_text,
        surrounding_context=source.exact_text,
        source_status=SourceResolutionStatus.ACTIVE,
        subject="Ada Lovelace",
        predicate="designed",
        object="Analytical Engine",
        assessment=EvidenceSupportAssessment(
            classification=classification,
            support_kind=(
                SupportKind.DIRECT
                if classification == VerificationClassification.SUPPORTED
                else SupportKind.CONTRADICTORY
            ),
            explanation="fixture",
        ),
        method=VerificationMethodMetadata(
            method_name="deterministic-lexical",
            method_version="1",
            configuration_version="lexical-v1",
            configuration_digest="0" * 64,
            score_is_calibrated=False,
        ),
        executed_at=datetime.now(UTC),
        latency_ms=2,
    )


def test_without_verification_mode_is_an_explicit_ablation():
    snapshot, plan, entities, relation, groups, _, _, _ = fixture()
    outcome = assess_witnesses(
        plans=[plan],
        entities=entities,
        relations=[relation],
        relation_assessments={},
        verification_results=[],
        source_groups=groups,
        mode=AGRAControllerMode.WITHOUT_SOURCE_VERIFICATION,
        threshold_sufficiency=0.8,
        threshold_uncertainty=0.2,
        configuration_version="test-v1",
        plan_status=AGRAPlanStatus.VALID,
    )

    assert outcome is not None and outcome.complete_witness_passed
    assert outcome.witness.source_verification_mode == AGRASourceVerificationMode.DISABLED_ABLATION
    assert outcome.witness.obligations[0].supported_passage_count is None
    assert outcome.witness.obligations[0].candidate_passage_count == 1
    assert outcome.sufficiency.supporting_evidence_count is None
    assert outcome.sufficiency.uncertainty is None
    assert outcome.qualifying_evidence[0].snapshot_revision == snapshot
    assert outcome.verification_results == ()


def test_enabled_mode_requires_stored_source_support_for_every_required_relation():
    _, plan, entities, relation, groups, assertion_id, evidence_id, group_id = fixture()
    result = verification_result(
        assertion_id,
        evidence_id,
        group_id,
        VerificationClassification.SUPPORTED,
        relation.snapshot_revision,
        relation.evidence[0],
    )
    aggregate = assess_relation(
        result.run_id,
        assertion_id,
        relation.snapshot_revision,
        [result],
        {result.verification_id: group_id},
    )
    outcome = assess_witnesses(
        plans=[plan],
        entities=entities,
        relations=[relation],
        relation_assessments={assertion_id: aggregate},
        verification_results=[result],
        source_groups=groups,
        mode=AGRAControllerMode.WITH_SOURCE_VERIFICATION,
        threshold_sufficiency=0.8,
        threshold_uncertainty=0.2,
        configuration_version="test-v1",
        plan_status=AGRAPlanStatus.VALID,
    )

    assert outcome is not None and outcome.complete_witness_passed
    assert outcome.witness.source_verification_mode == AGRASourceVerificationMode.ENABLED
    assert outcome.sufficiency.sufficiency_score == 1
    assert outcome.qualifying_evidence[0].evidence_id == evidence_id
    assert outcome.verification_results[0].verification_id == result.verification_id


def test_missing_or_mixed_verification_cannot_pass_the_enabled_gate():
    _, plan, entities, relation, groups, assertion_id, evidence_id, group_id = fixture()
    supported = verification_result(
        assertion_id,
        evidence_id,
        group_id,
        VerificationClassification.SUPPORTED,
        relation.snapshot_revision,
        relation.evidence[0],
    )
    contradicted = verification_result(
        assertion_id,
        uuid4(),
        uuid4(),
        VerificationClassification.CONTRADICTED,
        relation.snapshot_revision,
    )
    aggregate = assess_relation(
        uuid4(),
        assertion_id,
        relation.snapshot_revision,
        [supported, contradicted],
        {supported.verification_id: group_id, contradicted.verification_id: uuid4()},
    )
    mixed = assess_witnesses(
        plans=[plan],
        entities=entities,
        relations=[relation],
        relation_assessments={assertion_id: aggregate},
        verification_results=[supported, contradicted],
        source_groups=groups,
        mode=AGRAControllerMode.WITH_SOURCE_VERIFICATION,
        threshold_sufficiency=0.8,
        threshold_uncertainty=0.2,
        configuration_version="test-v1",
        plan_status=AGRAPlanStatus.VALID,
    )
    missing = assess_witnesses(
        plans=[plan],
        entities=entities,
        relations=[relation],
        relation_assessments={},
        verification_results=[],
        source_groups=groups,
        mode=AGRAControllerMode.WITH_SOURCE_VERIFICATION,
        threshold_sufficiency=0.8,
        threshold_uncertainty=0.2,
        configuration_version="test-v1",
        plan_status=AGRAPlanStatus.VALID,
    )

    assert mixed is not None and not mixed.complete_witness_passed
    assert mixed.witness.unresolved_material_contradiction is True
    assert missing is not None and not missing.complete_witness_passed
    assert missing.sufficiency.uncertainty == 1


def test_alternative_plan_witnesses_are_scored_independently():
    _, first, entities, relation, groups, _, _, _ = fixture(min_passages=2)
    second_data = first.model_dump()
    second_data["plan_id"] = uuid4()
    second_data["relations"][0]["evidence"]["min_supporting_passages"] = 1
    second = AGRAQueryPlan.model_validate(second_data)
    outcome = assess_witnesses(
        plans=[first, second],
        entities=entities,
        relations=[relation],
        relation_assessments={},
        verification_results=[],
        source_groups=groups,
        mode=AGRAControllerMode.WITHOUT_SOURCE_VERIFICATION,
        threshold_sufficiency=0.8,
        threshold_uncertainty=0.2,
        configuration_version="test-v1",
        plan_status=AGRAPlanStatus.VALID,
    )

    assert outcome is not None and outcome.witness.plan_id == second.plan_id
    assert outcome.complete_witness_passed
