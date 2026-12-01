from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

from app.schemas.verification import (
    ContradictionAssessment,
    EvidenceUncertaintyAssessment,
    EvidenceVerificationResult,
    RelationSupportAssessment,
    SourceResolutionStatus,
    SourceSpanReference,
    VerificationClassification,
)
from app.services.documents import stable_id


def assess_relation(
    run_id: UUID,
    assertion_id: UUID,
    snapshot_revision: UUID,
    results: Sequence[EvidenceVerificationResult],
    source_groups: dict[UUID, UUID | None],
) -> RelationSupportAssessment:
    total = len(results)
    resolved = [
        item
        for item in results
        if item.source_status == SourceResolutionStatus.ACTIVE
        and item.exact_source_text is not None
    ]
    historically_valid = sum(
        item.source_status in {SourceResolutionStatus.ACTIVE, SourceResolutionStatus.WITHDRAWN}
        for item in results
    )
    supporting = [
        item
        for item in resolved
        if item.assessment.classification == VerificationClassification.SUPPORTED
    ]
    contradicting = [
        item
        for item in resolved
        if item.assessment.classification == VerificationClassification.CONTRADICTED
    ]
    insufficient = [
        item
        for item in resolved
        if item.assessment.classification == VerificationClassification.INSUFFICIENT
    ]
    uncertain = [
        item
        for item in resolved
        if item.assessment.classification == VerificationClassification.UNCERTAIN
    ]
    unavailable = total - len(resolved)

    if not resolved:
        classification = VerificationClassification.SOURCE_UNAVAILABLE
    elif supporting and contradicting:
        classification = VerificationClassification.MIXED
    elif supporting:
        classification = VerificationClassification.SUPPORTED
    elif contradicting:
        classification = VerificationClassification.CONTRADICTED
    elif insufficient and len(insufficient) == len(resolved):
        classification = VerificationClassification.INSUFFICIENT
    else:
        classification = VerificationClassification.UNCERTAIN

    active_groups = {
        source_groups[item.verification_id]
        for item in resolved
        if source_groups.get(item.verification_id) is not None
    }
    contradiction_ids = {item.verification_id for item in contradicting}
    if supporting and contradicting:
        contradiction_ids.update(item.verification_id for item in supporting)
    uncertain_ids = {item.verification_id for item in uncertain}
    references = {
        item.verification_id: SourceSpanReference(
            evidence_id=item.evidence_id,
            snapshot_revision=item.snapshot_revision,
            document_id=item.document_id,
            chunk_id=item.chunk_id,
            source_span_id=item.source_span_id,
            start_char=item.start_char,
            end_char=item.end_char,
            original_start_offset=item.original_start_offset,
            original_end_offset=item.original_end_offset,
        )
        for item in results
    }
    now = datetime.now(UTC)
    return RelationSupportAssessment(
        assessment_id=stable_id("relation-assessment", run_id, assertion_id),
        run_id=run_id,
        assertion_id=assertion_id,
        snapshot_revision=snapshot_revision,
        classification=classification,
        verification_ids=[item.verification_id for item in results],
        contradiction=ContradictionAssessment(
            detected=bool(contradicting),
            verification_ids=sorted(contradiction_ids, key=str),
            source_references=[references[item] for item in sorted(contradiction_ids, key=str)],
            explanation=(
                "Active source passages disagree: at least one supports and one contradicts "
                "the relation."
                if supporting and contradicting
                else "At least one active passage directly contradicts the relation."
                if contradicting
                else "No active support/contradiction conflict was found."
            ),
        ),
        uncertainty=EvidenceUncertaintyAssessment(
            present=bool(uncertain_ids),
            verification_ids=sorted(uncertain_ids, key=str),
            source_references=[references[item] for item in sorted(uncertain_ids, key=str)],
            reasons=sorted(
                {
                    item.error_code or item.assessment.support_kind.value
                    for item in results
                    if item.verification_id in uncertain_ids
                }
            ),
        ),
        supporting_evidence_count=len(supporting),
        contradicting_evidence_count=len(contradicting),
        insufficient_evidence_count=len(insufficient),
        uncertain_evidence_count=len(uncertain),
        unavailable_evidence_count=unavailable,
        provenance_validity=historically_valid / total if total else None,
        evidence_coverage=len(resolved) / total if total else None,
        evidence_diversity=len(active_groups) / len(resolved) if resolved else None,
        distinct_source_group_count=len(active_groups),
        active_evidence_count=len(resolved),
        support_score=len(supporting) / len(resolved) if resolved else None,
        contradiction_score=len(contradicting) / len(resolved) if resolved else None,
        uncertainty_score=len(uncertain) / len(resolved) if resolved else None,
        created_at=now,
        component_features={
            "evidence_reference_count": total,
            "provenance_valid_count": historically_valid,
            "active_resolved_count": len(resolved),
            "unavailable_active_count": unavailable,
            "insufficient_ratio": len(insufficient) / len(resolved) if resolved else None,
        },
    )
