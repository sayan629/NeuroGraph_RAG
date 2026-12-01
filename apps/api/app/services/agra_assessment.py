from dataclasses import dataclass
from uuid import UUID

from app.schemas.agra import (
    AGRACompleteWitnessAssessment,
    AGRACompleteWitnessRelation,
    AGRAControllerMode,
    AGRAEvidenceReference,
    AGRAEvidenceSufficiency,
    AGRAGraphEntityState,
    AGRAPlanStatus,
    AGRAQueryPlan,
    AGRARetrievalChannel,
    AGRASourceVerificationMode,
)
from app.schemas.graph import GraphEntity, GraphRelation
from app.schemas.verification import (
    EvidenceVerificationResult,
    RelationSupportAssessment,
    SourceResolutionStatus,
    VerificationClassification,
)


@dataclass(frozen=True)
class WitnessOutcome:
    witness: AGRACompleteWitnessAssessment
    sufficiency: AGRAEvidenceSufficiency
    qualifying_evidence: tuple[AGRAEvidenceReference, ...]
    relation_assessments: tuple[RelationSupportAssessment, ...]
    verification_results: tuple[EvidenceVerificationResult, ...]
    action_assertion_ids: tuple[UUID, ...]

    @property
    def complete_witness_passed(self) -> bool:
        return self.witness.complete and self.sufficiency.complete_witness_passed


def graph_entity_state(entity: GraphEntity) -> AGRAGraphEntityState:
    return AGRAGraphEntityState(
        entity_id=entity.entity_id,
        snapshot_revision=entity.snapshot_revision,
        canonical_name=entity.canonical_name,
        aliases=entity.aliases,
        entity_type=entity.entity_type,
        extraction_confidence=entity.extraction_confidence,
    )


def _normalized(value: str) -> str:
    return " ".join(value.casefold().split())


def _bind_entities(
    plan: AGRAQueryPlan, entities: list[GraphEntity]
) -> tuple[dict[str, UUID], bool]:
    available = {entity.entity_id: entity for entity in entities}
    bindings: dict[str, UUID] = {}
    compatible = True
    for requirement in plan.entities:
        if requirement.entity_id is not None:
            entity = available.get(requirement.entity_id)
            if entity is None or _normalized(requirement.canonical_name) not in {
                _normalized(entity.canonical_name),
                *(_normalized(alias) for alias in entity.aliases),
            }:
                compatible = False
                continue
            bindings[requirement.entity_key] = entity.entity_id
            continue
        names = {
            _normalized(requirement.canonical_name),
            *(_normalized(alias) for alias in requirement.aliases),
        }
        matches = [
            entity
            for entity in entities
            if names.intersection(
                {_normalized(entity.canonical_name), *(_normalized(x) for x in entity.aliases)}
            )
        ]
        if len(matches) != 1:
            compatible = False
            continue
        bindings[requirement.entity_key] = matches[0].entity_id
    return bindings, compatible


def _relation_matches(
    plan_relation,
    subject_id: UUID | None,
    object_id: UUID | None,
    relations: list[GraphRelation],
) -> list[GraphRelation]:
    if subject_id is None or object_id is None:
        return []
    predicate = _normalized(plan_relation.predicate)
    matches = []
    for relation in relations:
        if relation.subject_entity_id != subject_id or relation.object_entity_id != object_id:
            continue
        if _normalized(relation.predicate) != predicate:
            continue
        if (
            plan_relation.assertion_id is not None
            and relation.assertion_id != plan_relation.assertion_id
        ):
            continue
        if any(
            relation.qualifiers.get(key) != value for key, value in plan_relation.qualifiers.items()
        ):
            continue
        matches.append(relation)
    return sorted(matches, key=lambda item: str(item.assertion_id))


def pending_source_verifications(
    *,
    plans: list[AGRAQueryPlan],
    entities: list[GraphEntity],
    relations: list[GraphRelation],
    assessed_assertion_ids: set[UUID],
) -> tuple[UUID, ...]:
    pending: set[UUID] = set()
    for plan in plans:
        bindings, compatible = _bind_entities(plan, entities)
        if not compatible:
            continue
        for requirement in plan.relations:
            matches = _relation_matches(
                requirement,
                bindings.get(requirement.subject_key),
                bindings.get(requirement.object_key),
                relations,
            )
            pending.update(
                relation.assertion_id
                for relation in matches
                if relation.assertion_id not in assessed_assertion_ids
            )
    return tuple(sorted(pending, key=str))


def _graph_reference(
    relation_id: UUID,
    evidence,
    source_groups: dict[tuple[UUID, UUID], UUID | None],
) -> AGRAEvidenceReference:
    return AGRAEvidenceReference(
        snapshot_revision=evidence.snapshot_revision,
        document_id=evidence.document_id,
        chunk_id=evidence.chunk_id,
        source_span_id=evidence.source_span_id,
        start_char=evidence.start_char,
        end_char=evidence.end_char,
        original_start_offset=evidence.original_start_offset,
        original_end_offset=evidence.original_end_offset,
        evidence_id=evidence.evidence_id,
        assertion_id=relation_id,
        source_group=source_groups.get((relation_id, evidence.evidence_id)),
        retrieval_channel=AGRARetrievalChannel.GRAPH,
    )


def _verified_reference(
    result: EvidenceVerificationResult,
    source_groups: dict[tuple[UUID, UUID], UUID | None],
) -> AGRAEvidenceReference:
    return AGRAEvidenceReference(
        snapshot_revision=result.snapshot_revision,
        document_id=result.document_id,
        chunk_id=result.chunk_id,
        source_span_id=result.source_span_id,
        start_char=result.start_char,
        end_char=result.end_char,
        original_start_offset=result.original_start_offset,
        original_end_offset=result.original_end_offset,
        evidence_id=result.evidence_id,
        assertion_id=result.assertion_id,
        source_group=source_groups.get((result.assertion_id, result.evidence_id)),
        retrieval_channel=AGRARetrievalChannel.GRAPH,
    )


def assess_witnesses(
    *,
    plans: list[AGRAQueryPlan],
    entities: list[GraphEntity],
    relations: list[GraphRelation],
    relation_assessments: dict[UUID, RelationSupportAssessment],
    verification_results: list[EvidenceVerificationResult],
    source_groups: dict[tuple[UUID, UUID], UUID | None],
    mode: AGRAControllerMode,
    threshold_sufficiency: float,
    threshold_uncertainty: float,
    configuration_version: str,
    plan_status: AGRAPlanStatus,
) -> WitnessOutcome | None:
    if not plans:
        return None
    result_by_assertion: dict[UUID, list[EvidenceVerificationResult]] = {}
    for result in verification_results:
        result_by_assertion.setdefault(result.assertion_id, []).append(result)
    gate_mode = (
        AGRASourceVerificationMode.ENABLED
        if mode == AGRAControllerMode.WITH_SOURCE_VERIFICATION
        else AGRASourceVerificationMode.DISABLED_ABLATION
    )
    outcomes: list[WitnessOutcome] = []

    for plan in sorted(plans, key=lambda item: str(item.plan_id)):
        bindings, binding_compatible = _bind_entities(plan, entities)
        obligation_outcomes: list[AGRACompleteWitnessRelation] = []
        witness_evidence: list[AGRAEvidenceReference] = []
        witness_assessments: dict[UUID, RelationSupportAssessment] = {}
        witness_results: dict[UUID, EvidenceVerificationResult] = {}
        pending_assertions: set[UUID] = set()
        missing: list[str] = []
        contradiction = False
        uncertainty_values: list[float] = []
        per_hop_support: list[float] = []
        candidate_reference_count = 0
        verification_reference_count = 0
        active_reference_count = 0
        historically_valid_count = 0
        source_groups_used: set[UUID] = set()
        verified_support_count = 0
        verified_contradiction_count = 0
        verified_uncertain_count = 0
        verified_unavailable_count = 0
        relevance_values: list[float] = []

        for requirement in plan.relations:
            subject_id = bindings.get(requirement.subject_key)
            object_id = bindings.get(requirement.object_key)
            matches = _relation_matches(requirement, subject_id, object_id, relations)
            if not matches:
                missing.append(requirement.relation_key)
                per_hop_support.append(0.0)
                relevance_values.append(0.0)
                if gate_mode == AGRASourceVerificationMode.ENABLED:
                    uncertainty_values.append(1.0)
                obligation_outcomes.append(
                    AGRACompleteWitnessRelation(
                        relation_key=requirement.relation_key,
                        relation_assertion_ids=[],
                        candidate_passage_count=0,
                        supported_passage_count=0
                        if gate_mode == AGRASourceVerificationMode.ENABLED
                        else None,
                        distinct_source_group_count=0,
                        evidence_requirements_met=False,
                        source_verification_passed=(
                            False if gate_mode == AGRASourceVerificationMode.ENABLED else None
                        ),
                        complete=False,
                        missing_requirements=["matching_relation_not_found"],
                    )
                )
                continue

            relation_candidate_refs: list[AGRAEvidenceReference] = []
            relation_supported_refs: list[AGRAEvidenceReference] = []
            relation_ids = [item.assertion_id for item in matches]
            relation_has_contradiction = False
            relation_has_uncertainty = False
            relation_has_unavailable = False
            relation_verification_ids: list[UUID] = []
            for relation in matches:
                for evidence in relation.evidence:
                    relation_candidate_refs.append(
                        _graph_reference(relation.assertion_id, evidence, source_groups)
                    )
                assessment = relation_assessments.get(relation.assertion_id)
                if gate_mode == AGRASourceVerificationMode.ENABLED:
                    if assessment is None:
                        pending_assertions.add(relation.assertion_id)
                        relation_has_uncertainty = True
                        continue
                    witness_assessments[assessment.assessment_id] = assessment
                    relation_verification_ids.extend(assessment.verification_ids)
                    relation_has_contradiction |= assessment.contradiction.detected or (
                        assessment.classification
                        in {
                            VerificationClassification.CONTRADICTED,
                            VerificationClassification.MIXED,
                        }
                    )
                    relation_has_uncertainty |= assessment.uncertainty.present or (
                        assessment.classification == VerificationClassification.UNCERTAIN
                    )
                    relation_has_unavailable |= (
                        assessment.classification == VerificationClassification.SOURCE_UNAVAILABLE
                    )
                    for result in result_by_assertion.get(relation.assertion_id, []):
                        verification_reference_count += 1
                        witness_results[result.verification_id] = result
                        if result.source_status in {
                            SourceResolutionStatus.ACTIVE,
                            SourceResolutionStatus.WITHDRAWN,
                        }:
                            historically_valid_count += 1
                        if result.source_status == SourceResolutionStatus.ACTIVE:
                            active_reference_count += 1
                        if result.assessment.classification == VerificationClassification.SUPPORTED:
                            verified_support_count += 1
                            relation_supported_refs.append(
                                _verified_reference(result, source_groups)
                            )
                            source_group = source_groups.get(
                                (relation.assertion_id, result.evidence_id)
                            )
                            if source_group is not None:
                                source_groups_used.add(source_group)
                        elif (
                            result.assessment.classification
                            == VerificationClassification.CONTRADICTED
                        ):
                            verified_contradiction_count += 1
                        elif (
                            result.assessment.classification == VerificationClassification.UNCERTAIN
                        ):
                            verified_uncertain_count += 1
                        elif result.source_status != SourceResolutionStatus.ACTIVE:
                            verified_unavailable_count += 1
                        if result.retryable:
                            relation_has_uncertainty = True
            candidate_reference_count += len(relation_candidate_refs)
            contradiction |= relation_has_contradiction
            if relation_has_uncertainty or relation_has_unavailable:
                uncertainty_values.append(1.0)
            else:
                uncertainty_values.append(
                    0.0 if gate_mode == AGRASourceVerificationMode.ENABLED else 0.0
                )

            if gate_mode == AGRASourceVerificationMode.DISABLED_ABLATION:
                usable_refs = relation_candidate_refs
                passed_source_verification: bool | None = None
                supported_count = None
                candidate_count = len(relation_candidate_refs)
                evidence_requirements_met = (
                    candidate_count >= requirement.evidence.min_supporting_passages
                )
                relevance_values.append(1.0)
                per_hop_support.append(1.0 if evidence_requirements_met else 0.0)
            else:
                usable_refs = relation_supported_refs
                passed_source_verification = bool(
                    not pending_assertions.intersection(relation_ids)
                    and not relation_has_contradiction
                    and not relation_has_uncertainty
                    and not relation_has_unavailable
                    and len(relation_supported_refs) >= requirement.evidence.min_supporting_passages
                )
                supported_count = len(relation_supported_refs)
                candidate_count = len(relation_candidate_refs)
                evidence_requirements_met = (
                    passed_source_verification
                    and len(relation_supported_refs) >= requirement.evidence.min_supporting_passages
                )
                relevance_values.append(1.0)
                per_hop_support.append(1.0 if evidence_requirements_met else 0.0)

            distinct_source_groups = {
                ref.source_group for ref in usable_refs if ref.source_group is not None
            }
            source_groups_used.update(distinct_source_groups)
            required_sources_met = set(requirement.evidence.required_source_groups).issubset(
                distinct_source_groups
            )
            distinct_requirement_met = (
                len(distinct_source_groups) >= requirement.evidence.min_distinct_source_groups
            )
            evidence_requirements_met = bool(
                evidence_requirements_met and required_sources_met and distinct_requirement_met
            )
            if not evidence_requirements_met:
                missing.append(requirement.relation_key)
                if candidate_count < requirement.evidence.min_supporting_passages:
                    reason = "insufficient_passage_count"
                elif not required_sources_met or not distinct_requirement_met:
                    reason = "source_diversity_requirement_not_met"
                elif (
                    gate_mode == AGRASourceVerificationMode.ENABLED
                    and pending_assertions.intersection(relation_ids)
                ):
                    reason = "source_verification_pending"
                elif relation_has_contradiction:
                    reason = "unresolved_contradiction"
                elif relation_has_uncertainty or relation_has_unavailable:
                    reason = "uncertain_or_unavailable_source"
                else:
                    reason = "source_support_requirement_not_met"
            else:
                reason = None
            relation_complete = bool(
                plan.complete and binding_compatible and evidence_requirements_met
            )
            if relation_complete:
                witness_evidence.extend(usable_refs)
            obligation_outcomes.append(
                AGRACompleteWitnessRelation(
                    relation_key=requirement.relation_key,
                    relation_assertion_ids=relation_ids,
                    candidate_passage_count=candidate_count,
                    supported_passage_count=supported_count,
                    distinct_source_group_count=len(distinct_source_groups),
                    evidence_requirements_met=evidence_requirements_met,
                    source_verification_passed=passed_source_verification,
                    complete=relation_complete,
                    missing_requirements=[reason] if reason else [],
                    evidence_references=usable_refs,
                    verification_ids=sorted(set(relation_verification_ids), key=str),
                )
            )

        all_relations_complete = bool(obligation_outcomes) and all(
            item.complete for item in obligation_outcomes
        )
        coverage = (
            sum(1 for value in per_hop_support if value >= 1) / len(per_hop_support)
            if per_hop_support
            else 0.0
        )
        minimum_support = min(per_hop_support) if per_hop_support else 0.0
        relevance = sum(relevance_values) / len(relevance_values) if relevance_values else 0.0
        uncertainty = (
            max(uncertainty_values)
            if gate_mode == AGRASourceVerificationMode.ENABLED and uncertainty_values
            else None
        )
        sufficiency_score = (
            minimum_support * relevance * (1.0 - uncertainty) if uncertainty is not None else None
        )
        threshold_passed = gate_mode == AGRASourceVerificationMode.DISABLED_ABLATION or (
            sufficiency_score is not None
            and sufficiency_score >= threshold_sufficiency
            and uncertainty is not None
            and uncertainty <= threshold_uncertainty
        )
        binding_ok: bool | None = binding_compatible if plan.entities else None
        witness_complete = bool(
            plan.complete and binding_compatible and all_relations_complete and not contradiction
        )
        gate_passed = witness_complete and threshold_passed
        if not plan.complete:
            missing.append("plan_marked_incomplete")
        if not binding_compatible:
            missing.append("entity_binding_missing_or_ambiguous")
        if contradiction:
            missing.append("unresolved_material_contradiction")
        if not threshold_passed:
            missing.append("sufficiency_or_uncertainty_threshold_not_met")
        witness = AGRACompleteWitnessAssessment(
            plan_id=plan.plan_id,
            plan_version=plan.plan_version,
            plan_complete=plan.complete,
            complete=gate_passed,
            source_verification_mode=gate_mode,
            obligations=obligation_outcomes,
            missing_obligation_keys=sorted(set(missing)),
            binding_compatible=binding_ok,
            unsupported_reliant_relation_ids=sorted(
                {
                    assertion_id
                    for item in obligation_outcomes
                    if item.source_verification_passed is False
                    for assertion_id in item.relation_assertion_ids
                },
                key=str,
            ),
            unresolved_material_contradiction=(
                contradiction if gate_mode == AGRASourceVerificationMode.ENABLED else None
            ),
            reason_codes=sorted(
                set(
                    missing
                    + (
                        ["source_verification_disabled_for_ablation"]
                        if gate_mode == AGRASourceVerificationMode.DISABLED_ABLATION
                        else []
                    )
                )
            ),
        )
        sufficiency = AGRAEvidenceSufficiency(
            plan_status=plan_status,
            complete_witness_passed=gate_passed,
            gate_variant=gate_mode,
            minimum_hop_support=minimum_support,
            hop_coverage=coverage,
            relevance=relevance,
            uncertainty=uncertainty,
            sufficiency_score=sufficiency_score,
            threshold_sufficiency=threshold_sufficiency,
            threshold_uncertainty=threshold_uncertainty,
            supporting_evidence_count=(
                verified_support_count if gate_mode == AGRASourceVerificationMode.ENABLED else None
            ),
            contradicting_evidence_count=(
                verified_contradiction_count
                if gate_mode == AGRASourceVerificationMode.ENABLED
                else None
            ),
            uncertain_evidence_count=(
                verified_uncertain_count
                if gate_mode == AGRASourceVerificationMode.ENABLED
                else None
            ),
            unavailable_evidence_count=(
                verified_unavailable_count
                if gate_mode == AGRASourceVerificationMode.ENABLED
                else None
            ),
            provenance_validity=(
                historically_valid_count
                / max(candidate_reference_count, verification_reference_count)
                if max(candidate_reference_count, verification_reference_count)
                and gate_mode == AGRASourceVerificationMode.ENABLED
                else (1.0 if candidate_reference_count else None)
            ),
            evidence_coverage=(
                min(
                    1.0,
                    active_reference_count
                    / max(candidate_reference_count, verification_reference_count),
                )
                if max(candidate_reference_count, verification_reference_count)
                and gate_mode == AGRASourceVerificationMode.ENABLED
                else (1.0 if candidate_reference_count else 0.0)
            ),
            source_diversity=(
                len(source_groups_used) / len(witness_evidence) if witness_evidence else None
            ),
            missing_features=sorted(set(missing)),
            contradiction_flags=(
                ["matched_relation_has_contradictory_source"] if contradiction else []
            ),
            uncertainty_flags=(
                ["source_verification_uncertain_or_unavailable"]
                if uncertainty is not None and uncertainty > 0
                else []
            ),
            explanation=(
                "The ablation gate passed with source verification disabled."
                if gate_passed and gate_mode == AGRASourceVerificationMode.DISABLED_ABLATION
                else "The Phase 2 witness gate passed with verified source evidence."
                if gate_passed
                else "No complete witness currently satisfies all evidence constraints."
            ),
            configuration_version=configuration_version,
        )
        outcomes.append(
            WitnessOutcome(
                witness=witness,
                sufficiency=sufficiency,
                qualifying_evidence=tuple(witness_evidence),
                relation_assessments=tuple(
                    sorted(witness_assessments.values(), key=lambda item: str(item.assertion_id))
                ),
                verification_results=tuple(
                    sorted(witness_results.values(), key=lambda item: str(item.verification_id))
                ),
                action_assertion_ids=tuple(sorted(pending_assertions, key=str)),
            )
        )

    return max(
        outcomes,
        key=lambda outcome: (
            outcome.complete_witness_passed,
            outcome.sufficiency.hop_coverage or 0,
            outcome.sufficiency.sufficiency_score or 0,
            str(outcome.witness.plan_id),
        ),
    )
