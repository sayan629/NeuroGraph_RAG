import re
from dataclasses import dataclass, field
from uuid import UUID

from app.core.agra_config import AGRASettings
from app.schemas.agra import (
    AGRABudgetLimits,
    AGRABudgetState,
    AGRAControllerMode,
    AGRAControllerState,
    AGRAEvidenceItem,
    AGRAEvidenceReference,
    AGRAEvidenceState,
    AGRAEvidenceSufficiency,
    AGRAExecutionRequest,
    AGRAGraphEntityState,
    AGRAGraphRelationState,
    AGRAGraphState,
    AGRAPlanStatus,
    AGRAQueryState,
    AGRARetrievalChannel,
    AGRASourceVerificationMode,
    AGRAStateSnapshot,
    AGRAVerificationState,
)
from app.schemas.graph import GraphEntity, GraphRelation, GraphTraversalResult
from app.schemas.retrieval import RetrievalHit
from app.schemas.verification import (
    EvidenceVerificationResult,
    RelationSupportAssessment,
    SourceSpanReference,
)
from app.services.agra_assessment import WitnessOutcome, assess_witnesses
from app.services.agra_budget import BudgetLedger


def query_complexity(
    query: str, request: AGRAExecutionRequest
) -> dict[str, int | bool | str | None]:
    """Deterministic, query-only routing features; no label or generated hop inference."""
    words = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
    lower = query.casefold()
    comparison = any(
        cue in lower
        for cue in ("compare", "versus", "difference", "which came first", "earlier", "later")
    )
    temporal = any(
        cue in lower for cue in ("when", "before", "after", "during", "in what year", "how long")
    ) or bool(re.search(r"\b(?:18|19|20)\d{2}\b", query))
    plan_hops = max((len(plan.relations) for plan in request.plans), default=None)
    plan_entities = [entity.canonical_name for plan in request.plans for entity in plan.entities]
    tokens_with_case = re.findall(r"[^\W_]+", query, flags=re.UNICODE)
    proper_terms = [
        token for index, token in enumerate(tokens_with_case) if index > 0 and token[:1].isupper()
    ]
    precise_entity_signal = bool(
        plan_entities or proper_terms or re.search(r"\b[A-Z]{2,}\b", query)
    )
    return {
        "entity_signal_count": len(set(name.casefold() for name in plan_entities))
        if plan_entities
        else len(set(token.casefold() for token in proper_terms)),
        "plan_hops": plan_hops,
        "estimated_hops": plan_hops,
        "comparison": comparison,
        "temporal": temporal,
        "paraphrase_heavy": not precise_entity_signal
        and (
            query.strip().endswith("?")
            or any(lower.startswith(x) for x in ("how ", "why ", "what "))
        ),
        "precise_entity_signal": precise_entity_signal,
        "query_type": None,
        "query_token_count": len(words),
        "analysis_source": "external_plan_and_deterministic_query_features",
    }


@dataclass
class RuntimeState:
    request: AGRAExecutionRequest
    run_id: UUID
    limits: AGRABudgetLimits
    ledger: BudgetLedger
    settings: AGRASettings
    plans_status: AGRAPlanStatus
    complexity: dict[str, int | bool | str | None]
    evidence: dict[tuple[UUID, UUID, UUID, int, int], AGRAEvidenceItem] = field(
        default_factory=dict
    )
    evidence_text: dict[tuple[UUID, UUID, UUID], str] = field(default_factory=dict)
    entities: dict[UUID, GraphEntity] = field(default_factory=dict)
    relations: dict[UUID, GraphRelation] = field(default_factory=dict)
    relation_assessments: dict[UUID, RelationSupportAssessment] = field(default_factory=dict)
    verification_results: dict[UUID, EvidenceVerificationResult] = field(default_factory=dict)
    source_groups: dict[tuple[UUID, UUID], UUID | None] = field(default_factory=dict)
    tried_action_keys: set[str] = field(default_factory=set)
    failures: list[str] = field(default_factory=list)
    graph_seed_scanned: bool = False
    graph_depth: int = 0
    assessment_stale: bool = False
    verification_attempted: bool = False
    outcome: WitnessOutcome | None = None

    @property
    def mode(self) -> AGRAControllerMode:
        return self.request.mode

    def add_retrieval_hits(
        self, hits: list[RetrievalHit], method: str
    ) -> list[AGRAEvidenceReference]:
        added: list[AGRAEvidenceReference] = []
        for hit in hits:
            chunk_key = (hit.snapshot_revision, hit.document_id, hit.chunk_id)
            if len(self.evidence_text) < self.settings.max_evidence_items:
                self.evidence_text[chunk_key] = hit.text
            for source in hit.sources:
                pointer = source.pointer
                if pointer.start_char is None or pointer.end_char is None:
                    continue
                reference = AGRAEvidenceReference(
                    snapshot_revision=hit.snapshot_revision,
                    document_id=hit.document_id,
                    chunk_id=hit.chunk_id,
                    source_span_id=source.source_span_id,
                    start_char=pointer.start_char,
                    end_char=pointer.end_char,
                    original_start_offset=source.source_start_offset,
                    original_end_offset=source.source_end_offset,
                    source_group=hit.source_group,
                    retrieval_channel=AGRARetrievalChannel(method),
                    retrieval_rank=hit.rank,
                    retrieval_score=hit.retrieval_score,
                )
                key = (
                    hit.snapshot_revision,
                    hit.document_id,
                    hit.chunk_id,
                    pointer.start_char,
                    pointer.end_char,
                )
                if (
                    key not in self.evidence
                    and len(self.evidence) >= self.settings.max_evidence_items
                ):
                    continue
                item = AGRAEvidenceItem(
                    reference=reference,
                    text_digest=hit.text_sha256,
                    text_length=len(hit.text),
                    normalized_relevance=1.0 / hit.rank,
                )
                previous = self.evidence.get(key)
                if previous is None or (item.normalized_relevance or 0) > (
                    previous.normalized_relevance or 0
                ):
                    self.evidence[key] = item
                added.append(reference)
        self.assessment_stale = True
        return added

    def add_graph_result(self, result: GraphTraversalResult) -> None:
        for entity in result.entities:
            self.entities[entity.entity_id] = entity
        for relation in result.relations:
            self.relations[relation.assertion_id] = relation
        self.graph_depth = max(self.graph_depth, result.depth)
        self.graph_seed_scanned = True
        self.assessment_stale = True

    def add_relation_assessment(
        self,
        assessment: RelationSupportAssessment,
        results: list[EvidenceVerificationResult],
        source_groups: dict[tuple[UUID, UUID], UUID | None],
    ) -> None:
        self.relation_assessments[assessment.assertion_id] = assessment
        for result in results:
            self.verification_results[result.verification_id] = result
        self.source_groups.update(source_groups)
        self.verification_attempted = True
        self.assessment_stale = True

    def reassess(self) -> None:
        if not self.request.plans:
            self.outcome = None
        else:
            self.outcome = assess_witnesses(
                plans=self.request.plans,
                entities=list(self.entities.values()),
                relations=list(self.relations.values()),
                relation_assessments=self.relation_assessments,
                verification_results=list(self.verification_results.values()),
                source_groups=self.source_groups,
                mode=self.mode,
                threshold_sufficiency=self.settings.threshold_sufficiency,
                threshold_uncertainty=self.settings.threshold_uncertainty,
                configuration_version=self.settings.configuration_version,
                plan_status=self.plans_status,
            )
        self.assessment_stale = False

    def pending_assertion_ids(self) -> tuple[UUID, ...]:
        if self.mode != AGRAControllerMode.WITH_SOURCE_VERIFICATION or not self.request.plans:
            return ()
        from app.services.agra_assessment import pending_source_verifications

        return pending_source_verifications(
            plans=self.request.plans,
            entities=list(self.entities.values()),
            relations=list(self.relations.values()),
            assessed_assertion_ids=set(self.relation_assessments),
        )

    def graph_seed_ids(self) -> tuple[UUID, ...]:
        candidates = set(self.request.seed_entity_ids)
        candidates.update(
            entity.entity_id
            for plan in self.request.plans
            for requirement in plan.entities
            if requirement.entity_id is not None
            and (entity := self.entities.get(requirement.entity_id)) is not None
        )
        text = "\n".join([self.request.query, *self.evidence_text.values()]).casefold()
        for entity in self.entities.values():
            names = [entity.canonical_name, *entity.aliases]
            if any(_contains_name(text, name) for name in names if name.strip()):
                candidates.add(entity.entity_id)
        return tuple(sorted(candidates, key=str))

    def has_complete_witness(self) -> bool:
        return bool(
            self.outcome is not None
            and not self.assessment_stale
            and self.outcome.complete_witness_passed
        )

    def current_sufficiency(self) -> AGRAEvidenceSufficiency:
        if self.outcome is not None:
            return self.outcome.sufficiency
        gate_mode = (
            AGRASourceVerificationMode.ENABLED
            if self.mode == AGRAControllerMode.WITH_SOURCE_VERIFICATION
            else AGRASourceVerificationMode.DISABLED_ABLATION
        )
        return AGRAEvidenceSufficiency(
            plan_status=self.plans_status,
            complete_witness_passed=False,
            gate_variant=gate_mode,
            minimum_hop_support=None,
            hop_coverage=None,
            relevance=None,
            uncertainty=None,
            sufficiency_score=None,
            score_is_calibrated=False,
            threshold_sufficiency=self.settings.threshold_sufficiency,
            threshold_uncertainty=self.settings.threshold_uncertainty,
            supporting_evidence_count=None,
            contradicting_evidence_count=None,
            uncertain_evidence_count=None,
            unavailable_evidence_count=None,
            provenance_validity=None,
            evidence_coverage=None,
            source_diversity=None,
            missing_features=["query_plan_unavailable"],
            explanation="No validated plan is available to construct a complete witness.",
            configuration_version=self.settings.configuration_version,
        )

    def evidence_state(self) -> AGRAEvidenceState:
        items = list(self.evidence.values())
        groups = {item.reference.source_group for item in items}
        known_groups = {group for group in groups if group is not None}
        chunks = {item.reference.chunk_id for item in items}
        return AGRAEvidenceState(
            items=items,
            source_group_count=(
                len(known_groups) if items and len(groups) == len(known_groups) else None
            ),
            chunk_count=len(chunks),
            duplicate_ratio=(1 - len(chunks) / len(items)) if items else 0.0,
            coverage=self.current_sufficiency().hop_coverage,
        )

    def graph_state(self) -> AGRAGraphState:
        relations = []
        for relation in self.relations.values():
            refs = [_source_reference(evidence) for evidence in relation.evidence]
            assessment = self.relation_assessments.get(relation.assertion_id)
            relations.append(
                AGRAGraphRelationState(
                    assertion_id=relation.assertion_id,
                    snapshot_revision=relation.snapshot_revision,
                    subject_entity_id=relation.subject_entity_id,
                    predicate=relation.predicate,
                    object_entity_id=relation.object_entity_id,
                    qualifiers=relation.qualifiers,
                    evidence_references=refs,
                    extraction_confidence=relation.extraction_confidence,
                    verification_classification=(assessment.classification if assessment else None),
                    verification_run_id=(assessment.run_id if assessment else None),
                    verification_ids=(assessment.verification_ids if assessment else []),
                )
            )
        entities = [
            AGRAGraphEntityState(
                entity_id=entity.entity_id,
                snapshot_revision=entity.snapshot_revision,
                canonical_name=entity.canonical_name,
                aliases=entity.aliases,
                entity_type=entity.entity_type,
                extraction_confidence=entity.extraction_confidence,
            )
            for entity in self.entities.values()
        ]
        return AGRAGraphState(
            entity_ids=[entity.entity_id for entity in entities],
            entities=entities,
            relations=relations,
            expansion_depth=self.graph_depth,
            frontier_entity_ids=list(self.graph_seed_ids()),
            visited_assertion_ids=sorted(self.relations, key=str),
        )

    def verification_state(self) -> AGRAVerificationState:
        assessments = list(self.relation_assessments.values())
        enabled = self.mode == AGRAControllerMode.WITH_SOURCE_VERIFICATION
        complete = (
            None
            if not self.verification_attempted or not self.relations
            else all(
                item.assertion_id in self.relation_assessments for item in self.relations.values()
            )
        )
        return AGRAVerificationState(
            mode=(
                AGRASourceVerificationMode.ENABLED
                if enabled
                else AGRASourceVerificationMode.DISABLED_ABLATION
            ),
            completed=complete,
            assessed_assertion_ids=sorted(self.relation_assessments, key=str),
            supporting_count=(
                sum(item.supporting_evidence_count for item in assessments) if enabled else None
            ),
            contradicting_count=(
                sum(item.contradicting_evidence_count for item in assessments) if enabled else None
            ),
            uncertain_count=(
                sum(item.uncertain_evidence_count for item in assessments) if enabled else None
            ),
            unavailable_count=(
                sum(item.unavailable_evidence_count for item in assessments) if enabled else None
            ),
            relation_assessments=assessments,
            verification_result_ids=sorted(self.verification_results, key=str),
        )

    def query_state(self) -> AGRAQueryState:
        plan_ids = [plan.plan_id for plan in self.request.plans]
        plan_versions = [plan.plan_version for plan in self.request.plans]
        entity_counts = [len(plan.entities) for plan in self.request.plans]
        relation_counts = [len(plan.relations) for plan in self.request.plans]
        return AGRAQueryState(
            query_id=self.request.query_id,
            query=self.request.query,
            snapshot_revision=self.request.snapshot_revision,
            plan_status=self.plans_status,
            plan_ids=plan_ids,
            plan_versions=plan_versions,
            entity_count=max(entity_counts) if entity_counts else None,
            required_relation_count=max(relation_counts) if relation_counts else None,
            complexity_features=self.complexity,
        )

    def budget_state(self) -> AGRABudgetState:
        return AGRABudgetState(
            limits=self.limits,
            consumed=self.ledger.consumed,
            **self.ledger.remaining(),
        )

    def snapshot(self, iteration: int) -> AGRAStateSnapshot:
        return AGRAStateSnapshot(
            iteration=iteration,
            query=self.query_state(),
            evidence=self.evidence_state(),
            graph=self.graph_state(),
            verification=self.verification_state(),
            sufficiency=self.current_sufficiency(),
            budget=self.budget_state(),
            assessment_stale=self.assessment_stale,
            attempted_action_keys=sorted(self.tried_action_keys),
            failure_codes=list(self.failures),
        )

    def controller_state(self, iteration: int) -> AGRAControllerState:
        snap = self.snapshot(iteration)
        return AGRAControllerState(
            t=iteration,
            q=snap.query,
            E=snap.evidence,
            G=snap.graph,
            V=snap.verification,
            C=snap.sufficiency,
            B=snap.budget,
            attempted_action_keys=snap.attempted_action_keys,
            failure_codes=snap.failure_codes,
        )


def _contains_name(text: str, name: str) -> bool:
    phrase = " ".join(name.casefold().split())
    if not phrase:
        return False
    return re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text, flags=re.UNICODE) is not None


def _source_reference(evidence) -> SourceSpanReference:
    return SourceSpanReference(
        evidence_id=evidence.evidence_id,
        snapshot_revision=evidence.snapshot_revision,
        document_id=evidence.document_id,
        chunk_id=evidence.chunk_id,
        source_span_id=evidence.source_span_id,
        start_char=evidence.start_char,
        end_char=evidence.end_char,
        original_start_offset=evidence.original_start_offset,
        original_end_offset=evidence.original_end_offset,
    )
