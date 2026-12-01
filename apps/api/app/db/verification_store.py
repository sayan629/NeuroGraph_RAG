from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import Engine, and_, func, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.models.documents import (
    graph_entities,
    graph_relation_assertions,
    graph_relation_evidence,
    relation_verification_assessments,
    revisions,
    verification_results,
    verification_run_events,
    verification_runs,
)
from app.schemas.verification import (
    EvidenceVerificationResult,
    RelationSupportAssessment,
    SourceSpanReference,
    VerificationMethodMetadata,
    VerificationRunStatus,
)
from app.services.documents import stable_id


class VerificationNotFound(LookupError):
    pass


class VerificationConflict(ValueError):
    pass


class VerificationStore:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def assertion(self, assertion_id: UUID) -> dict | None:
        subject = graph_entities.alias("subject_entity")
        object_entity = graph_entities.alias("object_entity")
        stmt = (
            select(
                graph_relation_assertions,
                subject.c.canonical_name.label("subject"),
                subject.c.aliases.label("subject_aliases"),
                object_entity.c.canonical_name.label("object_name"),
                object_entity.c.aliases.label("object_aliases"),
            )
            .join(
                subject,
                and_(
                    subject.c.entity_id == graph_relation_assertions.c.subject_entity_id,
                    subject.c.snapshot_revision == graph_relation_assertions.c.snapshot_revision,
                ),
            )
            .join(
                object_entity,
                and_(
                    object_entity.c.entity_id == graph_relation_assertions.c.object_entity_id,
                    object_entity.c.snapshot_revision
                    == graph_relation_assertions.c.snapshot_revision,
                ),
            )
            .where(graph_relation_assertions.c.assertion_id == assertion_id)
        )
        with self.engine.connect() as conn:
            row = conn.execute(stmt).mappings().one_or_none()
            return dict(row) if row is not None else None

    def evidence_references(
        self, assertion_id: UUID, *, limit: int | None = None
    ) -> list[tuple[SourceSpanReference, UUID | None]]:
        stmt = (
            select(graph_relation_evidence, revisions.c.source_group)
            .join(
                revisions,
                and_(
                    revisions.c.snapshot_revision == graph_relation_evidence.c.snapshot_revision,
                    revisions.c.document_id == graph_relation_evidence.c.document_id,
                ),
            )
            .where(graph_relation_evidence.c.assertion_id == assertion_id)
            .order_by(
                graph_relation_evidence.c.snapshot_revision,
                graph_relation_evidence.c.document_id,
                graph_relation_evidence.c.original_start_offset,
                graph_relation_evidence.c.evidence_id,
            )
        )
        if limit is not None:
            stmt = stmt.limit(limit)
        with self.engine.connect() as conn:
            rows = conn.execute(stmt).mappings()
            return [
                (
                    SourceSpanReference(
                        evidence_id=row["evidence_id"],
                        snapshot_revision=row["snapshot_revision"],
                        document_id=row["document_id"],
                        chunk_id=row["chunk_id"],
                        source_span_id=row["source_span_id"],
                        start_char=row["start_char"],
                        end_char=row["end_char"],
                        original_start_offset=row["original_start_offset"],
                        original_end_offset=row["original_end_offset"],
                    ),
                    row["source_group"],
                )
                for row in rows
            ]

    def reference(
        self, assertion_id: UUID, evidence_id: UUID
    ) -> tuple[SourceSpanReference, UUID | None] | None:
        evidence = graph_relation_evidence.alias("selected_evidence")
        stmt = (
            select(evidence, revisions.c.source_group)
            .join(
                revisions,
                and_(
                    revisions.c.snapshot_revision == evidence.c.snapshot_revision,
                    revisions.c.document_id == evidence.c.document_id,
                ),
            )
            .where(
                evidence.c.assertion_id == assertion_id,
                evidence.c.evidence_id == evidence_id,
            )
        )
        with self.engine.connect() as conn:
            row = conn.execute(stmt).mappings().one_or_none()
        if row is None:
            return None
        return (
            SourceSpanReference(
                evidence_id=row["evidence_id"],
                snapshot_revision=row["snapshot_revision"],
                document_id=row["document_id"],
                chunk_id=row["chunk_id"],
                source_span_id=row["source_span_id"],
                start_char=row["start_char"],
                end_char=row["end_char"],
                original_start_offset=row["original_start_offset"],
                original_end_offset=row["original_end_offset"],
            ),
            row["source_group"],
        )

    def start_run(
        self,
        *,
        assertion_id: UUID,
        snapshot_revision: UUID,
        scope: str,
        request_digest: str,
        idempotency_key: str | None,
        batch_id: UUID | None,
        method: VerificationMethodMetadata,
        configuration: dict,
    ) -> tuple[UUID, bool]:
        now = datetime.now(UTC)
        run_id = uuid4()
        values = {
            "run_id": run_id,
            "batch_id": batch_id,
            "assertion_id": assertion_id,
            "snapshot_revision": snapshot_revision,
            "idempotency_key": idempotency_key,
            "request_digest": request_digest,
            "scope": scope,
            "status": VerificationRunStatus.RUNNING.value,
            "verifier_name": method.method_name,
            "verifier_version": method.method_version,
            "model_name": method.model_name,
            "model_version": method.model_version,
            "configuration_version": method.configuration_version,
            "configuration_digest": method.configuration_digest,
            "configuration": configuration,
            "created_at": now,
            "started_at": now,
        }
        try:
            with self.engine.begin() as conn:
                if idempotency_key is not None:
                    existing = (
                        conn.execute(
                            select(verification_runs).where(
                                verification_runs.c.idempotency_key == idempotency_key
                            )
                        )
                        .mappings()
                        .one_or_none()
                    )
                    if existing is not None:
                        if existing["request_digest"] != request_digest:
                            raise VerificationConflict(
                                "Idempotency key was already used with a different request"
                            )
                        return existing["run_id"], True
                conn.execute(insert(verification_runs).values(**values))
                conn.execute(
                    insert(verification_run_events),
                    [
                        {
                            "event_id": stable_id("verification-event", run_id, "accepted"),
                            "run_id": run_id,
                            "event_type": "accepted",
                            "payload": {"scope": scope},
                            "created_at": now,
                        },
                        {
                            "event_id": stable_id("verification-event", run_id, "running"),
                            "run_id": run_id,
                            "event_type": "running",
                            "payload": {},
                            "created_at": now,
                        },
                    ],
                )
            return run_id, False
        except IntegrityError:
            if idempotency_key is None:
                raise
            with self.engine.connect() as conn:
                existing = (
                    conn.execute(
                        select(verification_runs).where(
                            verification_runs.c.idempotency_key == idempotency_key
                        )
                    )
                    .mappings()
                    .one_or_none()
                )
            if existing is None:
                raise
            if existing["request_digest"] != request_digest:
                raise VerificationConflict(
                    "Idempotency key was already used with a different request"
                ) from None
            return existing["run_id"], True

    def finish_run(
        self,
        run_id: UUID,
        results: list[EvidenceVerificationResult],
        assessment: RelationSupportAssessment | None,
    ) -> None:
        retryable = any(item.retryable for item in results)
        status = (
            VerificationRunStatus.FAILED
            if results and all(item.retryable for item in results)
            else VerificationRunStatus.PARTIAL
            if retryable
            else VerificationRunStatus.COMPLETED
        )
        now = datetime.now(UTC)
        with self.engine.begin() as conn:
            for result in results:
                method = result.method
                conn.execute(
                    insert(verification_results).values(
                        verification_id=result.verification_id,
                        run_id=run_id,
                        assertion_id=result.assertion_id,
                        evidence_id=result.evidence_id,
                        snapshot_revision=result.snapshot_revision,
                        document_id=result.document_id,
                        chunk_id=result.chunk_id,
                        source_span_id=result.source_span_id,
                        start_char=result.start_char,
                        end_char=result.end_char,
                        original_start_offset=result.original_start_offset,
                        original_end_offset=result.original_end_offset,
                        exact_source_text=result.exact_source_text,
                        surrounding_context=result.surrounding_context,
                        source_status=result.source_status.value,
                        subject=result.subject,
                        predicate=result.predicate,
                        object_name=result.object,
                        classification=result.assessment.classification.value,
                        support_kind=result.assessment.support_kind.value,
                        explanation=result.assessment.explanation,
                        method_name=method.method_name,
                        method_version=method.method_version,
                        model_name=method.model_name,
                        model_version=method.model_version,
                        configuration_version=method.configuration_version,
                        configuration_digest=method.configuration_digest,
                        score=result.assessment.score,
                        score_is_calibrated=result.assessment.score_is_calibrated,
                        executed_at=result.executed_at,
                        latency_ms=result.latency_ms,
                        retryable=result.retryable,
                        error_code=result.error_code,
                        error_message=result.error_message,
                    )
                )
            if assessment is not None:
                conn.execute(
                    insert(relation_verification_assessments).values(
                        assessment_id=assessment.assessment_id,
                        run_id=run_id,
                        assertion_id=assessment.assertion_id,
                        snapshot_revision=assessment.snapshot_revision,
                        classification=assessment.classification.value,
                        verification_ids=[str(value) for value in assessment.verification_ids],
                        assessment=assessment.model_dump(mode="json"),
                        component_features=assessment.component_features,
                        created_at=assessment.created_at,
                    )
                )
            conn.execute(
                update(verification_runs)
                .where(verification_runs.c.run_id == run_id)
                .values(status=status.value, completed_at=now)
            )
            conn.execute(
                insert(verification_run_events).values(
                    event_id=stable_id("verification-event", run_id, status.value),
                    run_id=run_id,
                    event_type=status.value,
                    payload={
                        "result_count": len(results),
                        "assessment_id": str(assessment.assessment_id) if assessment else None,
                    },
                    created_at=now,
                )
            )

    @staticmethod
    def _result(row: dict) -> EvidenceVerificationResult:
        value = dict(row)
        value["object"] = value.pop("object_name")
        value["assessment"] = {
            "classification": value.pop("classification"),
            "support_kind": value.pop("support_kind"),
            "explanation": value.pop("explanation"),
            "score": value.pop("score"),
            "score_is_calibrated": value.pop("score_is_calibrated"),
        }
        value["method"] = {
            "method_name": value.pop("method_name"),
            "method_version": value.pop("method_version"),
            "model_name": value.pop("model_name"),
            "model_version": value.pop("model_version"),
            "configuration_version": value.pop("configuration_version"),
            "configuration_digest": value.pop("configuration_digest"),
            "score_is_calibrated": value["assessment"]["score_is_calibrated"],
        }
        for field in ("created_at",):
            value.pop(field, None)
        return EvidenceVerificationResult.model_validate(value)

    def result(self, verification_id: UUID) -> EvidenceVerificationResult | None:
        with self.engine.connect() as conn:
            row = (
                conn.execute(
                    select(verification_results).where(
                        verification_results.c.verification_id == verification_id
                    )
                )
                .mappings()
                .one_or_none()
            )
        return self._result(dict(row)) if row is not None else None

    def results_for_run(self, run_id: UUID) -> list[EvidenceVerificationResult]:
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(verification_results)
                .where(verification_results.c.run_id == run_id)
                .order_by(verification_results.c.executed_at, verification_results.c.evidence_id)
            ).mappings()
            return [self._result(dict(row)) for row in rows]

    def assessment_for_run(self, run_id: UUID) -> RelationSupportAssessment | None:
        with self.engine.connect() as conn:
            payload = conn.scalar(
                select(relation_verification_assessments.c.assessment).where(
                    relation_verification_assessments.c.run_id == run_id
                )
            )
        return RelationSupportAssessment.model_validate(payload) if payload else None

    def get_result_page(
        self, assertion_id: UUID, *, limit: int, offset: int
    ) -> tuple[list[EvidenceVerificationResult], int]:
        with self.engine.connect() as conn:
            total = (
                conn.scalar(
                    select(func.count())
                    .select_from(verification_results)
                    .where(verification_results.c.assertion_id == assertion_id)
                )
                or 0
            )
            rows = conn.execute(
                select(verification_results)
                .where(verification_results.c.assertion_id == assertion_id)
                .order_by(
                    verification_results.c.executed_at.desc(),
                    verification_results.c.verification_id,
                )
                .limit(limit)
                .offset(offset)
            ).mappings()
            return [self._result(dict(row)) for row in rows], int(total)

    def latest_assessment(self, assertion_id: UUID) -> RelationSupportAssessment | None:
        with self.engine.connect() as conn:
            payload = conn.scalar(
                select(relation_verification_assessments.c.assessment)
                .where(relation_verification_assessments.c.assertion_id == assertion_id)
                .order_by(
                    relation_verification_assessments.c.created_at.desc(),
                    relation_verification_assessments.c.assessment_id,
                )
                .limit(1)
            )
        return RelationSupportAssessment.model_validate(payload) if payload else None
