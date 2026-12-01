import logging
from datetime import UTC, datetime
from time import monotonic
from uuid import UUID, uuid4

from sqlalchemy import select

from app.core.agra_config import AGRASettings
from app.models.documents import revisions
from app.schemas.agra import (
    AGRAActionStatus,
    AGRAActionTrace,
    AGRAActionType,
    AGRAAnswerReadyHandoff,
    AGRADecision,
    AGRADecisionStage,
    AGRAExecutionRequest,
    AGRAExecutionTrace,
    AGRAIterationState,
    AGRAPlanStatus,
    AGRARunResponse,
    AGRARunStatus,
    AGRASourceVerificationMode,
)
from app.schemas.retrieval import RetrievalHit, SearchRequest
from app.services.agra_assessment import WitnessOutcome
from app.services.agra_budget import BudgetLedger
from app.services.agra_policy import AGRAActionPolicy, PolicyContext, RuleBasedAGRAPolicy
from app.services.agra_state import RuntimeState, query_complexity
from app.services.graph_queries import GraphEvidenceUnavailable, GraphQueryService
from app.services.retrieval import RetrievalService
from app.services.verification import VerificationService

logger = logging.getLogger(__name__)


class AGRAServiceUnavailable(RuntimeError):
    pass


class AGRAControllerService:
    """Bounded Phase 7 controller; creates handoffs, never generated answers."""

    def __init__(
        self,
        *,
        settings: AGRASettings,
        retrieval: RetrievalService,
        graph: GraphQueryService,
        verification: VerificationService | None,
        policy: AGRAActionPolicy | None = None,
    ) -> None:
        self.settings = settings
        self.retrieval = retrieval
        self.graph = graph
        self.verification = verification
        self.policy = policy or RuleBasedAGRAPolicy()

    def run(
        self,
        request: AGRAExecutionRequest,
        replay_trace: AGRAExecutionTrace | None = None,
    ) -> tuple[AGRARunResponse, AGRAExecutionTrace]:
        started = datetime.now(UTC)
        clock_start = monotonic()
        run_id = uuid4()
        limits = self.settings.effective_budget(request.budget)
        ledger = BudgetLedger(limits)
        state = RuntimeState(
            request=request,
            run_id=run_id,
            limits=limits,
            ledger=ledger,
            settings=self.settings,
            plans_status=AGRAPlanStatus.VALID if request.plans else AGRAPlanStatus.UNAVAILABLE,
            complexity=query_complexity(request.query, request),
        )
        initial = state.snapshot(0)
        traces: list[AGRAActionTrace] = []
        iterations: list[AGRAIterationState] = []
        replay_retrieval_actions = (
            [
                item
                for item in replay_trace.actions
                if item.action
                in {
                    AGRAActionType.DENSE_RETRIEVE,
                    AGRAActionType.SPARSE_RETRIEVE,
                    AGRAActionType.HYBRID_RETRIEVE,
                }
            ]
            if replay_trace
            else []
        )
        replay_graph_actions = (
            [item for item in replay_trace.actions if item.action == AGRAActionType.GRAPH_EXPAND]
            if replay_trace
            else []
        )
        replay_retrieval_index = 0
        replay_graph_index = 0
        replay_chunks = None
        final_choice = None

        while True:
            elapsed = ledger.elapsed_ms()
            context = PolicyContext(
                mode=request.mode,
                query=request.query,
                query_complexity=state.complexity,
                has_evidence=bool(state.evidence or state.relations),
                plan_available=bool(request.plans),
                complete_witness_passed=state.has_complete_witness(),
                assessment_stale=state.assessment_stale,
                pending_assertion_ids=state.pending_assertion_ids(),
                graph_seed_ids=state.graph_seed_ids(),
                graph_seed_scan_available=not state.graph_seed_scanned,
                graph_depth=state.graph_depth,
                tried_action_keys=frozenset(state.tried_action_keys),
                resource_use=ledger.consumed.model_copy(update={"elapsed_ms": elapsed}),
                limits=limits,
                dense_available=True,
                sparse_available=True,
                hybrid_available=True,
                graph_available=True,
                verification_available=self.verification is not None,
            )
            choice = self.policy.choose(context)
            if choice.decision in {AGRADecision.ANSWER, AGRADecision.ABSTAIN}:
                final_choice = choice
                break
            assert choice.action is not None
            before = state.snapshot(ledger.consumed.iterations)
            state.tried_action_keys.add(choice.action_key)
            reservation = ledger.reserve(choice.action)
            action_started = datetime.now(UTC)
            action_clock = monotonic()
            output_evidence = []
            output_assertions: list[UUID] = []
            output_verifications: list[UUID] = []
            failure = None
            action_status = AGRAActionStatus.SUCCEEDED
            actual = reservation.resources.model_copy(deep=True)
            try:
                if choice.action in {
                    AGRAActionType.DENSE_RETRIEVE,
                    AGRAActionType.SPARSE_RETRIEVE,
                    AGRAActionType.HYBRID_RETRIEVE,
                }:
                    method = str(choice.parameters["method"])
                    if replay_trace is not None:
                        observation = (
                            replay_retrieval_actions[replay_retrieval_index]
                            if replay_retrieval_index < len(replay_retrieval_actions)
                            else None
                        )
                        replay_retrieval_index += 1
                        if observation is None:
                            hits, warnings = [], ["replay_observation_exhausted"]
                            observation_method = method
                        else:
                            if replay_chunks is None:
                                replay_chunks = self.retrieval.documents.active_chunks(
                                    request.snapshot_revision
                                )
                            hits = self._rebuild_retrieval_hits(
                                replay_chunks, observation.output_evidence
                            )
                            warnings = (
                                []
                                if len(hits) == len(observation.output_evidence)
                                else ["replay_candidate_missing"]
                            )
                            observation_method = str(observation.parameters.get("method", method))
                    else:
                        hits, warnings = self.retrieval.search(
                            method,
                            SearchRequest(
                                query=request.query,
                                snapshot_revision=request.snapshot_revision,
                                top_k=min(request.top_k, limits.max_results_per_action),
                            ),
                        )
                        observation_method = method
                    output_evidence = state.add_retrieval_hits(hits, observation_method)
                    if warnings:
                        action_status = AGRAActionStatus.PARTIAL
                elif choice.action == AGRAActionType.GRAPH_EXPAND:
                    seed_ids = [UUID(value) for value in choice.parameters["seed_entity_ids"]]
                    if replay_trace is not None:
                        observation = (
                            replay_graph_actions[replay_graph_index]
                            if replay_graph_index < len(replay_graph_actions)
                            else None
                        )
                        replay_graph_index += 1
                        relations = self._rebuild_graph_relations(
                            observation, request.snapshot_revision
                        )
                        if relations:
                            output_assertions.extend(item.assertion_id for item in relations)
                            entities = {
                                item.entity_id: item
                                for relation in relations
                                for entity_id in (
                                    relation.subject_entity_id,
                                    relation.object_entity_id,
                                )
                                if (item := self.graph.get_entity(entity_id)) is not None
                            }
                            result = self._graph_traversal(
                                relations, list(entities.values()), request.snapshot_revision
                            )
                            state.add_graph_result(result)
                            self._hydrate_source_groups(state, result.relations)
                        else:
                            state.graph_seed_scanned = True
                            failure = "replay_graph_observation_unavailable"
                            action_status = AGRAActionStatus.PARTIAL
                    elif choice.parameters["scan_for_seeds"]:
                        candidates = self.graph.list_entities(
                            snapshot=request.snapshot_revision, limit=self.settings.max_entity_scan
                        )
                        seed_ids = self._matched_seed_ids(state, candidates)
                        state.graph_seed_scanned = True
                    if not seed_ids:
                        failure = "graph_seed_not_found"
                        action_status = AGRAActionStatus.PARTIAL
                    else:
                        for seed_id in seed_ids[:1]:
                            result = self.graph.traverse(
                                seed_id,
                                depth=min(
                                    limits.max_graph_depth, self.settings.hard_max_graph_depth
                                ),
                                limit=limits.max_results_per_action,
                                snapshot=request.snapshot_revision,
                            )
                            output_assertions.extend(
                                relation.assertion_id for relation in result.relations
                            )
                            state.add_graph_result(result)
                            self._hydrate_source_groups(state, result.relations)
                elif choice.action == AGRAActionType.VERIFY_EVIDENCE:
                    if self.verification is None:
                        raise AGRAServiceUnavailable("Source verification is unavailable")
                    assertion_id = UUID(str(choice.parameters["assertion_id"]))
                    assessment = self.verification.verify_relation(
                        assertion_id,
                        idempotency_key=f"agra:{run_id}:{assertion_id}"[:128],
                    )
                    results = self.verification.store.results_for_run(assessment.run_id)
                    source_groups = self._verification_source_groups(assertion_id)
                    state.add_relation_assessment(assessment, results, source_groups)
                    output_assertions.append(assertion_id)
                    output_verifications.extend(item.verification_id for item in results)
                elif choice.action == AGRAActionType.REASSESS_EVIDENCE:
                    state.reassess()
                else:
                    raise RuntimeError(f"Unsupported Phase 7 action {choice.action.value}")
            except Exception as exc:  # errors become trace data and the policy chooses a fallback
                failure = self._failure_code(exc)
                state.failures.append(failure)
                action_status = AGRAActionStatus.FAILED
            duration = max(0, int((monotonic() - action_clock) * 1000))
            actual = ledger.commit(reservation, duration_ms=duration, actual=actual)
            traces.append(
                AGRAActionTrace(
                    action_id=uuid4(),
                    iteration=ledger.consumed.iterations,
                    action=choice.action,
                    status=action_status,
                    parameters=choice.parameters,
                    rationale=choice.rationale,
                    output_evidence=output_evidence,
                    output_assertion_ids=output_assertions,
                    output_verification_ids=output_verifications,
                    reserved=reservation.resources,
                    consumed=actual,
                    started_at=action_started,
                    completed_at=datetime.now(UTC),
                    error_code=failure,
                )
            )
            iterations.append(
                AGRAIterationState(
                    iteration=ledger.consumed.iterations,
                    state_before=before,
                    selected_action=choice.action,
                    state_after=state.snapshot(ledger.consumed.iterations),
                    failure_code=failure,
                )
            )
            if failure:
                logger.warning(
                    "agra_action_failed",
                    extra={
                        "run_id": str(run_id),
                        "action": choice.action.value,
                        "error_code": failure,
                    },
                )
            if len(traces) >= limits.max_iterations:
                # Next policy evaluation records the budget-exhaustion decision.
                continue

        assert final_choice is not None
        completed = datetime.now(UTC)
        elapsed_ms = max(0, int((monotonic() - clock_start) * 1000))
        state.reassess() if state.assessment_stale else None
        final_state = state.snapshot(ledger.consumed.iterations)
        handoff = (
            self._handoff(state, final_choice.rationale)
            if final_choice.decision == AGRADecision.ANSWER
            else None
        )
        status = (
            AGRARunStatus.PARTIAL
            if state.failures or any(trace.status != AGRAActionStatus.SUCCEEDED for trace in traces)
            else AGRARunStatus.COMPLETED
        )
        response = AGRARunResponse(
            run_id=run_id,
            query_id=request.query_id,
            snapshot_revision=request.snapshot_revision,
            mode=request.mode,
            status=status,
            decision=final_choice.decision,
            decision_stage=(
                AGRADecisionStage.ANSWER_READY
                if final_choice.decision == AGRADecision.ANSWER
                else None
            ),
            handoff=handoff,
            final_state=final_state,
            rationale=final_choice.rationale,
            started_at=started,
            completed_at=completed,
            elapsed_ms=elapsed_ms,
        )
        trace = AGRAExecutionTrace(
            run_id=run_id,
            query_id=request.query_id,
            snapshot_revision=request.snapshot_revision,
            mode=request.mode,
            policy_name=self.settings.policy_name,
            policy_version=self.settings.policy_version,
            configuration_version=self.settings.configuration_version,
            initial_state=initial,
            final_state=final_state,
            actions=traces,
            iterations=iterations,
            final_decision=final_choice.decision,
            final_reason_codes=[final_choice.reason_code] if final_choice.reason_code else [],
            final_rationale=final_choice.rationale,
            started_at=started,
            completed_at=completed,
            elapsed_ms=elapsed_ms,
        )
        return response, trace

    def _matched_seed_ids(self, state: RuntimeState, candidates) -> list[UUID]:
        required_ids = {
            entity.entity_id
            for plan in state.request.plans
            for entity in plan.entities
            if entity.entity_id is not None
        }
        names = [
            name
            for plan in state.request.plans
            for entity in plan.entities
            for name in [entity.canonical_name, *entity.aliases]
        ]
        haystack = "\n".join([state.request.query, *state.evidence_text.values()]).casefold()
        matched = [
            entity.entity_id
            for entity in candidates
            if entity.entity_id in required_ids
            or any(self._contains_name(haystack, name) for name in names)
            and any(
                self._contains_name("\n".join([entity.canonical_name, *entity.aliases]), name)
                for name in names
            )
        ]
        if not names:
            matched = [
                entity.entity_id
                for entity in candidates
                if self._contains_name(haystack, entity.canonical_name)
            ]
        return sorted(set(matched), key=str)

    @staticmethod
    def _rebuild_retrieval_hits(chunks, references) -> list[RetrievalHit]:
        if chunks is None:
            raise AGRAServiceUnavailable("The replay snapshot is unavailable")
        by_chunk = {
            (item.snapshot_revision, item.document_id, item.chunk_id): item for item in chunks
        }
        hits: list[RetrievalHit] = []
        for rank, reference in enumerate(references, 1):
            chunk = by_chunk.get(
                (reference.snapshot_revision, reference.document_id, reference.chunk_id)
            )
            if chunk is None:
                continue
            source = next(
                (
                    item
                    for item in chunk.sources
                    if item.source_span_id == reference.source_span_id
                    and item.pointer.start_char == reference.start_char
                    and item.pointer.end_char == reference.end_char
                    and item.source_start_offset == reference.original_start_offset
                    and item.source_end_offset == reference.original_end_offset
                ),
                None,
            )
            if source is None or reference.retrieval_channel is None:
                continue
            hits.append(
                RetrievalHit(
                    **chunk.model_dump(),
                    source_span_id=source.source_span_id,
                    original_text=source.original_text,
                    page_number=source.page_number,
                    source_start_offset=source.source_start_offset,
                    source_end_offset=source.source_end_offset,
                    retrieval_score=reference.retrieval_score or 0.0,
                    retrieval_method=reference.retrieval_channel.value,
                    rank=reference.retrieval_rank or rank,
                    metadata={"heading": source.heading} if source.heading else {},
                )
            )
        return hits

    def _rebuild_graph_relations(self, observation, snapshot_revision: UUID):
        if observation is None:
            return []
        relations = []
        for assertion_id in observation.output_assertion_ids:
            relation = self.graph.get_relation(assertion_id)
            if relation is None or relation.snapshot_revision != snapshot_revision:
                raise AGRAServiceUnavailable("A recorded graph assertion is unavailable")
            relations.append(relation)
        return relations

    @staticmethod
    def _graph_traversal(relations, entities, snapshot_revision):
        from app.schemas.graph import GraphTraversalResult

        return GraphTraversalResult(
            entities=entities,
            relations=relations,
            depth=1 if relations else 0,
            snapshot_revision=snapshot_revision,
        )

    def _hydrate_source_groups(self, state: RuntimeState, relations) -> None:
        if not relations:
            return
        evidence_keys = {
            (relation.assertion_id, evidence.evidence_id)
            for relation in relations
            for evidence in relation.evidence
        }
        stmt = select(
            revisions.c.snapshot_revision,
            revisions.c.document_id,
            revisions.c.source_group,
        ).where(
            revisions.c.snapshot_revision == state.request.snapshot_revision,
            revisions.c.document_id.in_(
                {evidence.document_id for relation in relations for evidence in relation.evidence}
            ),
        )
        with self.graph.engine.connect() as connection:
            groups = {
                (row.snapshot_revision, row.document_id): row.source_group
                for row in connection.execute(stmt)
            }
        for relation in relations:
            for evidence in relation.evidence:
                if (relation.assertion_id, evidence.evidence_id) in evidence_keys:
                    state.source_groups[(relation.assertion_id, evidence.evidence_id)] = groups.get(
                        (evidence.snapshot_revision, evidence.document_id)
                    )

    def _verification_source_groups(
        self, assertion_id: UUID
    ) -> dict[tuple[UUID, UUID], UUID | None]:
        if self.verification is None:
            return {}
        return {
            (assertion_id, reference.evidence_id): source_group
            for reference, source_group in self.verification.store.evidence_references(
                assertion_id, limit=self.settings.max_relation_evidence
            )
        }

    @staticmethod
    def _contains_name(text: str, name: str) -> bool:
        import re

        phrase = " ".join(name.casefold().split())
        return bool(phrase and re.search(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", text))

    @staticmethod
    def _failure_code(exc: Exception) -> str:
        if isinstance(exc, GraphEvidenceUnavailable):
            return "graph_evidence_unavailable"
        if isinstance(exc, AGRAServiceUnavailable):
            return "verification_unavailable"
        return f"action_failed:{type(exc).__name__}"[:128]

    @staticmethod
    def _handoff(state: RuntimeState, rationale: str) -> AGRAAnswerReadyHandoff:
        outcome: WitnessOutcome | None = state.outcome
        if outcome is None or not state.has_complete_witness():
            raise RuntimeError("Policy selected ANSWER without a passing current witness")
        assessments = list(outcome.relation_assessments)
        return AGRAAnswerReadyHandoff(
            mode=state.mode,
            source_verification_status=(
                AGRASourceVerificationMode.ENABLED
                if state.mode.value == "with_source_verification"
                else AGRASourceVerificationMode.DISABLED_ABLATION
            ),
            witness=outcome.witness,
            sufficiency=outcome.sufficiency,
            qualifying_evidence=list(outcome.qualifying_evidence),
            citation_references=list(outcome.qualifying_evidence),
            relation_assessments=assessments,
            verification_results=list(outcome.verification_results),
            contradiction_assessments=[
                item
                for item in assessments
                if item.contradiction.detected
                or item.classification.value in {"CONTRADICTED", "MIXED"}
            ],
            uncertainty_assessments=[
                item
                for item in assessments
                if item.uncertainty.present or item.classification.value == "UNCERTAIN"
            ],
            decision_rationale=rationale,
        )
