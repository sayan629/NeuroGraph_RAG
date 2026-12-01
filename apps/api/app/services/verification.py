import json
import time
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as FutureTimeoutError
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.core.verification_config import VerificationSettings
from app.db.verification_store import (
    VerificationConflict,
    VerificationNotFound,
    VerificationStore,
)
from app.schemas.verification import (
    EvidenceSupportAssessment,
    EvidenceVerificationRequest,
    EvidenceVerificationResult,
    RelationSupportAssessment,
    SourceResolutionStatus,
    SourceSpanReference,
    SupportKind,
    VerificationBatchRequest,
    VerificationBatchResult,
    VerificationClassification,
    VerificationItemError,
    VerificationMethodMetadata,
)
from app.services.documents import digest, stable_id
from app.services.evidence_assessment import assess_relation
from app.services.evidence_verification import (
    DeterministicLexicalVerifier,
    EvidenceVerifier,
    RelationClaim,
)
from app.services.source_resolution import CanonicalSourceResolver, SourceResolutionError


class VerificationUnavailable(RuntimeError):
    pass


class VerificationLimitExceeded(ValueError):
    pass


class VerificationService:
    def __init__(
        self,
        store: VerificationStore,
        resolver: CanonicalSourceResolver,
        settings: VerificationSettings | None = None,
        verifier: EvidenceVerifier | None = None,
    ) -> None:
        self.store = store
        self.resolver = resolver
        self.settings = settings or VerificationSettings()
        if verifier is not None:
            self.verifier = verifier
        elif self.settings.verifier_name == DeterministicLexicalVerifier.name:
            self.verifier = DeterministicLexicalVerifier()
        else:
            raise VerificationUnavailable("Configured verification method is unavailable")
        if self.verifier.name != self.settings.verifier_name:
            raise VerificationUnavailable("Configured verification method does not match selection")
        self.configuration = {
            "version": self.settings.configuration_version,
            "max_source_characters": self.settings.max_source_characters,
            "timeout_seconds": self.settings.timeout_seconds,
            "max_workers": 4,
            "context_window_characters": self.settings.context_window_characters,
            "negation_window_characters": 48,
            "temporal_qualifier_keys": [
                "year",
                "date",
                "time",
                "temporal",
                "valid_from",
                "start_date",
            ],
        }
        self.configuration_digest = digest(
            json.dumps(self.configuration, sort_keys=True, separators=(",", ":"))
        )
        self._executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="evidence-verifier")

    def close(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)

    @property
    def method(self) -> VerificationMethodMetadata:
        return VerificationMethodMetadata(
            method_name=self.verifier.name,
            method_version=self.verifier.version,
            configuration_version=self.settings.configuration_version,
            configuration_digest=self.configuration_digest,
            score_is_calibrated=False,
        )

    def configuration_response(self) -> dict:
        return {
            "selected_method": self.verifier.name,
            "method_version": self.verifier.version,
            "configuration_version": self.configuration_version,
            "configuration_digest": self.configuration_digest,
            "available_methods": [DeterministicLexicalVerifier.name],
            "model_name": None,
            "model_version": None,
            "scores_calibrated": False,
            "max_batch_size": self.settings.max_batch_size,
            "max_page_size": self.settings.max_page_size,
            "max_relation_evidence": self.settings.max_relation_evidence,
        }

    @property
    def configuration_version(self) -> str:
        return self.settings.configuration_version

    @staticmethod
    def _claim(assertion: dict) -> RelationClaim:
        return RelationClaim(
            assertion_id=assertion["assertion_id"],
            snapshot_revision=assertion["snapshot_revision"],
            subject=assertion["subject"],
            subject_aliases=tuple(assertion.get("subject_aliases") or []),
            predicate=assertion["predicate"],
            object=assertion["object_name"],
            object_aliases=tuple(assertion.get("object_aliases") or []),
            qualifiers=dict(assertion.get("qualifiers") or {}),
        )

    @staticmethod
    def _request_digest(
        scope: str, assertion_id: UUID, references: list[SourceSpanReference]
    ) -> str:
        payload = {
            "scope": scope,
            "assertion_id": str(assertion_id),
            "references": [item.model_dump(mode="json") for item in references],
        }
        return digest(json.dumps(payload, sort_keys=True, separators=(",", ":")))

    @staticmethod
    def _same_reference(supplied: SourceSpanReference, canonical: SourceSpanReference) -> bool:
        fields = (
            "evidence_id",
            "snapshot_revision",
            "document_id",
            "chunk_id",
            "source_span_id",
            "start_char",
            "end_char",
            "original_start_offset",
            "original_end_offset",
        )
        return all(getattr(supplied, field) == getattr(canonical, field) for field in fields)

    def _result(
        self,
        run_id: UUID,
        assertion: dict,
        reference: SourceSpanReference,
        *,
        batch_id: UUID | None = None,
        request_error: SourceResolutionError | None = None,
        expected_exact_text: str | None = None,
    ) -> tuple[EvidenceVerificationResult, UUID | None]:
        started = time.perf_counter()
        executed_at = datetime.now(UTC)
        resolved = None
        error = request_error
        if error is None:
            try:
                resolved = self.resolver.resolve(
                    assertion["assertion_id"],
                    reference,
                    expected_exact_text=expected_exact_text,
                    context_window_characters=self.settings.context_window_characters,
                )
            except SourceResolutionError as exc:
                error = exc

        claim = self._claim(assertion)
        exact_text = resolved.exact_source_text if resolved is not None else None
        source_status = (
            resolved.source_status if resolved is not None else SourceResolutionStatus.UNAVAILABLE
        )
        source_group = resolved.source_group if resolved is not None else None
        assessment: EvidenceSupportAssessment
        retryable = False
        error_code = error.code if error else None
        error_message = str(error) if error else None
        if error is not None:
            assessment = EvidenceSupportAssessment(
                classification=VerificationClassification.SOURCE_UNAVAILABLE,
                support_kind=SupportKind.UNAVAILABLE,
                explanation="Canonical source resolution failed; no substitute text was used.",
            )
            retryable = error.retryable
        elif source_status == SourceResolutionStatus.WITHDRAWN:
            assessment = EvidenceSupportAssessment(
                classification=VerificationClassification.SOURCE_UNAVAILABLE,
                support_kind=SupportKind.UNAVAILABLE,
                explanation=(
                    "The source is historically resolvable but withdrawn from active evidence."
                ),
            )
            error_code = "source_withdrawn"
            error_message = (
                "Withdrawn source evidence cannot support an active relation assessment."
            )
        elif exact_text is None:
            assessment = EvidenceSupportAssessment(
                classification=VerificationClassification.SOURCE_UNAVAILABLE,
                support_kind=SupportKind.UNAVAILABLE,
                explanation="Authoritative source text is unavailable.",
            )
            error_code = "source_text_unavailable"
            error_message = "Authoritative source text is unavailable."
        elif len(exact_text) > self.settings.max_source_characters:
            assessment = EvidenceSupportAssessment(
                classification=VerificationClassification.UNCERTAIN,
                support_kind=SupportKind.AMBIGUOUS,
                explanation="Source span exceeds the configured verifier input limit.",
            )
            error_code = "source_span_too_long"
            error_message = "Source span exceeds the configured verifier input limit."
        else:
            try:
                future = self._executor.submit(
                    self.verifier.verify,
                    claim,
                    exact_text,
                    resolved.surrounding_context if resolved is not None else None,
                )
                try:
                    assessment = future.result(timeout=self.settings.timeout_seconds)
                except FutureTimeoutError:
                    future.cancel()
                    assessment = EvidenceSupportAssessment(
                        classification=VerificationClassification.UNCERTAIN,
                        support_kind=SupportKind.AMBIGUOUS,
                        explanation="Verifier exceeded its configured execution time.",
                    )
                    error_code = "verifier_timeout"
                    error_message = "Verifier exceeded its configured execution time."
                    retryable = True
            except FutureTimeoutError:
                assessment = EvidenceSupportAssessment(
                    classification=VerificationClassification.UNCERTAIN,
                    support_kind=SupportKind.AMBIGUOUS,
                    explanation="Verifier exceeded its configured execution time.",
                )
                error_code = "verifier_timeout"
                error_message = "Verifier exceeded its configured execution time."
                retryable = True
            except Exception as exc:
                assessment = EvidenceSupportAssessment(
                    classification=VerificationClassification.UNCERTAIN,
                    support_kind=SupportKind.AMBIGUOUS,
                    explanation="Verifier execution failed; the source remains available.",
                )
                error_code = "verifier_failed"
                error_message = f"Verifier execution failed ({type(exc).__name__})."
                retryable = True

        result = EvidenceVerificationResult(
            verification_id=stable_id("evidence-verification", run_id, reference.evidence_id),
            run_id=run_id,
            assertion_id=assertion["assertion_id"],
            snapshot_revision=reference.snapshot_revision,
            document_id=reference.document_id,
            chunk_id=reference.chunk_id,
            evidence_id=reference.evidence_id,
            source_span_id=reference.source_span_id,
            start_char=reference.start_char,
            end_char=reference.end_char,
            original_start_offset=reference.original_start_offset,
            original_end_offset=reference.original_end_offset,
            exact_source_text=exact_text,
            surrounding_context=(resolved.surrounding_context if resolved is not None else None),
            source_status=source_status,
            subject=claim.subject,
            predicate=claim.predicate,
            object=claim.object,
            assessment=assessment,
            method=self.method,
            executed_at=executed_at,
            latency_ms=max(0, int((time.perf_counter() - started) * 1000)),
            retryable=retryable,
            error_code=error_code,
            error_message=error_message,
        )
        return result, source_group

    def verify_evidence(
        self,
        request: EvidenceVerificationRequest,
        *,
        batch_id: UUID | None = None,
    ) -> EvidenceVerificationResult:
        assertion = self.store.assertion(request.assertion_id)
        if assertion is None:
            raise VerificationNotFound("Relation assertion was not found")
        canonical = self.store.reference(request.assertion_id, request.source.evidence_id)
        if canonical is None:
            raise VerificationNotFound("Evidence does not belong to the requested relation")
        reference, _ = canonical
        mismatch = (
            None
            if self._same_reference(request.source, reference)
            else SourceResolutionError(
                "evidence_reference_mismatch",
                "The supplied source span does not match the selected graph evidence.",
            )
        )
        request_digest = self._request_digest("evidence", request.assertion_id, [request.source])
        run_id, reused = self.store.start_run(
            assertion_id=request.assertion_id,
            snapshot_revision=assertion["snapshot_revision"],
            scope="evidence",
            request_digest=request_digest,
            idempotency_key=request.idempotency_key,
            batch_id=batch_id,
            method=self.method,
            configuration=self.configuration,
        )
        if reused:
            results = self.store.results_for_run(run_id)
            if results:
                return results[0]
            raise VerificationUnavailable("The idempotent verification run has no stored result")
        result, _ = self._result(
            run_id,
            assertion,
            reference,
            request_error=mismatch,
            expected_exact_text=request.source.expected_exact_text,
        )
        self.store.finish_run(run_id, [result], None)
        return result

    def verify_relation(
        self,
        assertion_id: UUID,
        *,
        idempotency_key: str | None = None,
        batch_id: UUID | None = None,
    ) -> RelationSupportAssessment:
        assertion = self.store.assertion(assertion_id)
        if assertion is None:
            raise VerificationNotFound("Relation assertion was not found")
        references = self.store.evidence_references(
            assertion_id, limit=self.settings.max_relation_evidence + 1
        )
        if len(references) > self.settings.max_relation_evidence:
            raise VerificationLimitExceeded("Relation evidence exceeds the configured maximum")
        canonical_references = [item[0] for item in references]
        request_digest = self._request_digest("relation", assertion_id, canonical_references)
        run_id, reused = self.store.start_run(
            assertion_id=assertion_id,
            snapshot_revision=assertion["snapshot_revision"],
            scope="relation",
            request_digest=request_digest,
            idempotency_key=idempotency_key,
            batch_id=batch_id,
            method=self.method,
            configuration=self.configuration,
        )
        if reused:
            assessment = self.store.assessment_for_run(run_id)
            if assessment is not None:
                return assessment
            raise VerificationUnavailable("The idempotent relation run has no stored assessment")
        results: list[EvidenceVerificationResult] = []
        source_groups: dict[UUID, UUID | None] = {}
        for reference, _stored_group in references:
            result, group = self._result(run_id, assertion, reference)
            results.append(result)
            source_groups[result.verification_id] = group
        assessment = assess_relation(
            run_id,
            assertion_id,
            assertion["snapshot_revision"],
            results,
            source_groups,
        )
        self.store.finish_run(run_id, results, assessment)
        return assessment

    def verify_batch(self, request: VerificationBatchRequest) -> VerificationBatchResult:
        if len(request.requests) > self.settings.max_batch_size:
            raise ValueError("Batch size exceeds the configured maximum")
        batch_id = uuid4()
        results: list[EvidenceVerificationResult] = []
        errors: list[VerificationItemError] = []
        for index, item in enumerate(request.requests):
            try:
                results.append(self.verify_evidence(item, batch_id=batch_id))
            except VerificationNotFound as exc:
                errors.append(
                    VerificationItemError(
                        index=index,
                        assertion_id=item.assertion_id,
                        evidence_id=item.source.evidence_id,
                        error_code="evidence_not_found",
                        message=str(exc),
                    )
                )
            except VerificationConflict as exc:
                errors.append(
                    VerificationItemError(
                        index=index,
                        assertion_id=item.assertion_id,
                        evidence_id=item.source.evidence_id,
                        error_code="idempotency_conflict",
                        message=str(exc),
                    )
                )
        return VerificationBatchResult(batch_id=batch_id, results=results, errors=errors)
