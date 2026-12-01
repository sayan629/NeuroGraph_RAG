import hashlib
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.core.answer_config import AnswerSettings
from app.db.agra_store import AGRARunNotFound, AGRAStore
from app.db.answer_store import AnswerStore
from app.db.verification_store import VerificationStore
from app.schemas.agra import AGRADecision
from app.schemas.answers import (
    AnswerClaim,
    AnswerOutcome,
    AnswerResponse,
    AnswerVerifyResponse,
    CitationAssessment,
    CitationStatus,
    ClaimCitation,
    ClaimVerificationResult,
    ClaimVerificationStatus,
    EvidenceEligibility,
    ExcludedClaim,
    GeneratedDraft,
    GroundingAssessment,
    PlannedAnswerClaim,
    QualifiedAnswerEvidence,
)
from app.services.answer_generation import (
    GenerationProvider,
    GenerationProviderError,
    GenerationUnavailable,
    execute_generation,
)
from app.services.answer_pipeline import (
    AnswerHandoffValidator,
    AnswerSourceResolver,
    InvalidAnswerHandoff,
    lexical_verify_claim,
    verifier_metadata,
)
from app.services.documents import stable_id
from app.services.evidence_verification import DeterministicLexicalVerifier
from app.services.source_resolution import SourceResolutionError


class AnswerExecutionService:
    def __init__(
        self,
        *,
        agra_store: AGRAStore,
        answer_store: AnswerStore,
        verification_store: VerificationStore,
        source_resolver: AnswerSourceResolver,
        provider: GenerationProvider,
        settings: AnswerSettings,
    ) -> None:
        self.agra_store = agra_store
        self.answer_store = answer_store
        self.verification_store = verification_store
        self.validator = AnswerHandoffValidator(agra_store, verification_store, source_resolver)
        self.source_resolver = source_resolver
        self.provider = provider
        self.settings = settings
        self.lexical = DeterministicLexicalVerifier()

    def generate(self, run_id: UUID, idempotency_token: str | None = None) -> AnswerResponse:
        answer_id = uuid4()
        created = datetime.now(UTC)
        execution_key = (
            hashlib.sha256(
                f"{run_id}:{self.settings.configuration_digest}:{idempotency_token}".encode()
            ).hexdigest()
            if idempotency_token
            else None
        )
        if execution_key is not None:
            previous = self.answer_store.get_by_idempotency_key(execution_key)
            if previous is not None:
                return previous
        try:
            summary = self.agra_store.summary(run_id)
        except AGRARunNotFound:
            raise
        if summary.decision == AGRADecision.ABSTAIN:
            response = self._failure(
                answer_id,
                run_id,
                summary.snapshot_revision,
                self.agra_store.replay_request(run_id).query,
                summary.mode.value,
                AnswerOutcome.ABSTAINED,
                "Phase 7 abstained; Phase 8 did not generate an answer.",
                "PHASE7_ABSTAIN",
            )
            return self._persist(response, [], execution_key)
        try:
            validated = self.validator.validate(run_id, self.settings)
        except (InvalidAnswerHandoff, ValueError) as exc:
            response = self._failure(
                answer_id,
                run_id,
                summary.snapshot_revision,
                self.agra_store.replay_request(run_id).query,
                summary.mode.value,
                AnswerOutcome.INVALID_HANDOFF,
                str(exc),
                "INVALID_PHASE7_HANDOFF",
            )
            return self._persist(response, [], execution_key)
        except SourceResolutionError as exc:
            response = self._failure(
                answer_id,
                run_id,
                summary.snapshot_revision,
                self.agra_store.replay_request(run_id).query,
                summary.mode.value,
                AnswerOutcome.INVALID_HANDOFF,
                str(exc),
                exc.code,
            )
            return self._persist(response, [], execution_key)
        try:
            generated = execute_generation(
                self.provider, validated.claims, validated.evidence, self.settings
            )
        except GenerationUnavailable as exc:
            response = self._failure(
                answer_id,
                run_id,
                summary.snapshot_revision,
                validated.stored.query,
                summary.mode.value,
                AnswerOutcome.GENERATION_FAILED,
                str(exc),
                "GENERATION_PROVIDER_UNAVAILABLE",
            )
            return self._persist(response, [], execution_key)
        except GenerationProviderError as exc:
            response = self._failure(
                answer_id,
                run_id,
                summary.snapshot_revision,
                validated.stored.query,
                summary.mode.value,
                AnswerOutcome.GENERATION_FAILED,
                str(exc),
                "GENERATION_PROVIDER_ERROR",
            )
            return self._persist(response, [], execution_key)
        response = self._assess(
            answer_id=answer_id,
            run_id=run_id,
            snapshot_revision=summary.snapshot_revision,
            query=validated.stored.query,
            mode=summary.mode.value,
            phase7_version=validated.stored.schema_version,
            planned=validated.claims,
            evidence=validated.evidence,
            draft=generated.draft,
            generation=generated.metadata,
            created=created,
        )
        return self._persist(
            response,
            [item.model_dump(mode="python") for item in validated.evidence],
            execution_key,
        )

    def _persist(self, response, evidence, execution_key):
        return self.answer_store.save(response, evidence, idempotency_key=execution_key)

    def verify(self, answer_id: UUID) -> AnswerVerifyResponse:
        from app.schemas.verification import VerificationClassification

        saved = self.answer_store.get(answer_id)
        results = []
        claim_status: dict[UUID, list[ClaimVerificationStatus]] = {}
        for citation in saved.citations:
            claim = next(
                (item for item in saved.claims if item.claim_id == citation.claim_id), None
            )
            if claim is None:
                continue
            planned = PlannedAnswerClaim(
                claim_id=claim.claim_id,
                claim_key=claim.claim_key,
                plan_id=claim.plan_id,
                relation_key=claim.relation_key,
                proposition=claim.proposition,
                required_evidence_count=1,
                minimum_distinct_source_groups=1,
                related_assertion_ids=[citation.reference.assertion_id]
                if citation.reference.assertion_id
                else [],
            )
            try:
                source = self.source_resolver.resolve(citation.reference, citation.exact_quote)
                evidence = QualifiedAnswerEvidence(
                    evidence_id=citation.evidence_id,
                    reference=citation.reference,
                    exact_source_text=source.exact_text,
                    source_group=citation.reference.source_group or UUID(int=0),
                    assertion_id=citation.reference.assertion_id,
                    source_status=source.status,
                    eligibility=(
                        EvidenceEligibility.ELIGIBLE
                        if source.status.value == "active"
                        else EvidenceEligibility.SOURCE_UNAVAILABLE
                    ),
                )
                status, citation_status, explanation = lexical_verify_claim(
                    planned, claim.text, evidence, self.lexical
                )
                source_status = source.status
                proposition_status = VerificationClassification.SUPPORTED
            except (SourceResolutionError, InvalidAnswerHandoff, ValueError) as exc:
                status, citation_status = (
                    ClaimVerificationStatus.INVALID_CITATION,
                    CitationStatus.INVALID,
                )
                explanation = f"Canonical citation re-resolution failed: {type(exc).__name__}."
                source_status = citation.source_status
                proposition_status = VerificationClassification.SOURCE_UNAVAILABLE
            result = ClaimVerificationResult(
                verification_id=uuid4(),
                answer_id=answer_id,
                claim_id=claim.claim_id,
                claim_key=claim.claim_key,
                evidence_id=citation.evidence_id,
                outcome=status,
                citation_status=citation_status,
                source_status=source_status,
                proposition_assessment=proposition_status,
                rendered_claim_assessment=self._classification(status),
                explanation=explanation,
                verifier=verifier_metadata(self.settings.verification_configuration_version),
                executed_at=datetime.now(UTC),
            )
            results.append(result)
            claim_status.setdefault(claim.claim_id, []).append(status)
        supported = sum(
            bool(statuses) and all(item == ClaimVerificationStatus.SUPPORTED for item in statuses)
            for statuses in claim_status.values()
        )
        grounding = saved.grounding.model_copy(
            update={
                "passed": supported == len(saved.claims) and bool(saved.claims),
                "supported_claim_count": supported,
                "explanation": (
                    "Canonical sources were re-resolved at verification time using the "
                    "configured lexical baseline."
                ),
            }
        )
        verified = sum(item.citation_status == CitationStatus.VERIFIED for item in results)
        invalid = sum(item.citation_status == CitationStatus.INVALID for item in results)
        citation_assessment = saved.citation_assessment.model_copy(
            update={
                "passed": bool(results) and verified == len(results),
                "citation_count": len(results),
                "verified_count": verified,
                "invalid_count": invalid,
                "citation_coverage": verified / max(1, len(results)),
                "explanation": (
                    "Canonical source references and lexical relation support were rechecked."
                ),
            }
        )
        outcome = (
            AnswerOutcome.ANSWER_RELEASED
            if grounding.passed and citation_assessment.passed
            else AnswerOutcome.VERIFICATION_FAILED
        )
        verification_response = AnswerVerifyResponse(
            answer_id=answer_id,
            outcome=outcome,
            grounding=grounding,
            citation_assessment=citation_assessment,
            claim_verifications=results,
            verified_at=datetime.now(UTC),
        )
        self.answer_store.record_reverification(
            answer_id,
            results,
            verification_response.outcome.value,
            verification_response.verified_at,
        )
        return verification_response

    def _assess(
        self,
        *,
        answer_id,
        run_id,
        snapshot_revision,
        query,
        mode,
        phase7_version,
        planned,
        evidence,
        draft: GeneratedDraft,
        generation,
        created,
    ):
        expected = {item.claim_key: item for item in planned}
        received = [item.claim_key for item in draft.claims]
        if len(received) != len(set(received)) or set(received) != set(expected):
            failure = self._failure(
                answer_id,
                run_id,
                snapshot_revision,
                query,
                mode,
                AnswerOutcome.GENERATION_FAILED,
                "Provider output omitted, duplicated, or introduced a planned claim key.",
                "INVALID_GENERATED_CLAIM_SET",
                phase7_version=phase7_version,
                generation=generation,
            )
            rejected_generated_claims = [
                ExcludedClaim(
                    claim_id=stable_id("phase8-excluded-generated", answer_id, index),
                    claim_key=item.claim_key,
                    text=item.text,
                    reason=(
                        "Generated claim key was duplicated or was not present in "
                        "the validated plan."
                    ),
                    critical=True,
                )
                for index, item in enumerate(draft.claims)
                if item.claim_key not in expected or received.count(item.claim_key) > 1
            ]
            for key in sorted(set(expected) - set(received)):
                claim = expected[key]
                rejected_generated_claims.append(
                    ExcludedClaim(
                        claim_id=stable_id("phase8-excluded-missing", answer_id, key),
                        claim_key=key,
                        text="",
                        reason="The generation provider omitted a required planned claim.",
                        critical=claim.criticality == "critical",
                    )
                )
            return failure.model_copy(update={"excluded_claims": rejected_generated_claims})
        evidence_by_id = {item.evidence_id: item for item in evidence}
        claim_rows: list[AnswerClaim] = []
        citations: list[ClaimCitation] = []
        verifications: list[ClaimVerificationResult] = []
        excluded: list[ExcludedClaim] = []
        claim_statuses = []
        for generated_claim in draft.claims:
            plan = expected[generated_claim.claim_key]
            claim_id = stable_id("phase8-answer-claim", answer_id, plan.claim_key)
            allowed = {
                item.evidence_id
                for item in evidence
                if item.eligibility.value == "ELIGIBLE"
                and item.assertion_id in plan.related_assertion_ids
            }
            unknown = [item for item in generated_claim.evidence_ids if item not in allowed]
            selected = [
                evidence_by_id[item] for item in generated_claim.evidence_ids if item in allowed
            ]
            per_item = []
            for item in selected:
                result_id = uuid4()
                status, citation_status, explanation = lexical_verify_claim(
                    plan, generated_claim.text, item, self.lexical
                )
                citation_id = uuid4()
                citation = ClaimCitation(
                    citation_id=citation_id,
                    answer_id=answer_id,
                    claim_id=claim_id,
                    citation_number=len(citations) + 1,
                    evidence_id=item.evidence_id,
                    reference=item.reference,
                    exact_quote=item.exact_source_text,
                    source_status=item.source_status,
                    verification_status=citation_status,
                    verification_result_id=result_id,
                    verifier=verifier_metadata(self.settings.verification_configuration_version),
                )
                citations.append(citation)
                result = ClaimVerificationResult(
                    verification_id=result_id,
                    answer_id=answer_id,
                    claim_id=claim_id,
                    claim_key=plan.claim_key,
                    evidence_id=item.evidence_id,
                    outcome=status,
                    citation_status=citation_status,
                    source_status=citation.source_status,
                    proposition_assessment=item.phase7_verification
                    or self._insufficient_classification(),
                    rendered_claim_assessment=self._classification(status),
                    explanation=explanation,
                    verifier=verifier_metadata(self.settings.verification_configuration_version),
                    executed_at=datetime.now(UTC),
                )
                verifications.append(result)
                per_item.append(status)
            groups = {item.source_group for item in selected}
            related_evidence = [
                item for item in evidence if item.assertion_id in plan.related_assertion_ids
            ]
            material_conflict = any(item.contradiction_detected for item in related_evidence)
            material_uncertainty = any(item.uncertainty_present for item in related_evidence)
            enough = (
                len(selected) >= plan.required_evidence_count
                and len(groups) >= plan.minimum_distinct_source_groups
                and set(plan.required_source_groups).issubset(groups)
            )
            if unknown:
                status = ClaimVerificationStatus.INVALID_CITATION
                excluded.append(
                    ExcludedClaim(
                        claim_id=claim_id,
                        claim_key=plan.claim_key,
                        text=generated_claim.text,
                        reason=(
                            "The generated claim referenced evidence outside its validated plan."
                        ),
                        critical=True,
                    )
                )
            elif not enough:
                status = (
                    ClaimVerificationStatus.PARTIALLY_SUPPORTED
                    if per_item
                    else ClaimVerificationStatus.UNSUPPORTED
                )
            elif material_conflict or ClaimVerificationStatus.CONTRADICTED in per_item:
                status = ClaimVerificationStatus.CONTRADICTED
            elif ClaimVerificationStatus.INVALID_CITATION in per_item:
                status = ClaimVerificationStatus.INVALID_CITATION
            elif material_uncertainty or ClaimVerificationStatus.UNCERTAIN in per_item:
                status = ClaimVerificationStatus.UNCERTAIN
            elif per_item and all(item == ClaimVerificationStatus.SUPPORTED for item in per_item):
                status = ClaimVerificationStatus.SUPPORTED
            else:
                status = ClaimVerificationStatus.UNSUPPORTED
            claim_statuses.append(status)
            if status != ClaimVerificationStatus.SUPPORTED and not unknown:
                excluded.append(
                    ExcludedClaim(
                        claim_id=claim_id,
                        claim_key=plan.claim_key,
                        text=generated_claim.text,
                        reason=(
                            "Claim was withheld because it did not pass the configured "
                            "evidence and citation checks."
                        ),
                        critical=plan.criticality == "critical",
                    )
                )
            claim_rows.append(
                AnswerClaim(
                    claim_id=claim_id,
                    claim_key=plan.claim_key,
                    plan_id=plan.plan_id,
                    relation_key=plan.relation_key,
                    claim_type=plan.claim_type,
                    proposition=plan.proposition,
                    text=generated_claim.text,
                    critical=plan.criticality == "critical",
                    verification_status=status,
                    citation_ids=[
                        item.citation_id for item in citations if item.claim_id == claim_id
                    ],
                    verification_ids=[
                        item.verification_id for item in verifications if item.claim_id == claim_id
                    ],
                    excluded_reason=(
                        "Claim was not released because the evidence gate failed."
                        if status != ClaimVerificationStatus.SUPPORTED
                        else None
                    ),
                )
            )
        supported = sum(item == ClaimVerificationStatus.SUPPORTED for item in claim_statuses)
        partial = sum(
            item == ClaimVerificationStatus.PARTIALLY_SUPPORTED for item in claim_statuses
        )
        contradicted = sum(item == ClaimVerificationStatus.CONTRADICTED for item in claim_statuses)
        uncertain = sum(item == ClaimVerificationStatus.UNCERTAIN for item in claim_statuses)
        invalid = sum(item == ClaimVerificationStatus.INVALID_CITATION for item in claim_statuses)
        invalid_citations = sum(
            item.verification_status == CitationStatus.INVALID for item in citations
        )
        unsupported = sum(item == ClaimVerificationStatus.UNSUPPORTED for item in claim_statuses)
        grounding_passed = supported == len(planned)
        citation_verified = sum(
            item.verification_status == CitationStatus.VERIFIED for item in citations
        )
        coverage = citation_verified / max(1, len(citations))
        citation_passed = (
            coverage >= self.settings.citation_coverage_threshold and citation_verified > 0
        )
        if invalid or invalid_citations:
            outcome = AnswerOutcome.VERIFICATION_FAILED
        elif grounding_passed and citation_passed:
            outcome = AnswerOutcome.ANSWER_RELEASED
        else:
            outcome = AnswerOutcome.ABSTAINED
        final_text = None
        if outcome == AnswerOutcome.ANSWER_RELEASED:
            lines = []
            for claim in claim_rows:
                numbers = [
                    str(item.citation_number)
                    for item in citations
                    if item.claim_id == claim.claim_id
                    and item.verification_status == CitationStatus.VERIFIED
                ]
                lines.append(f"{claim.text} " + " ".join(f"[{number}]" for number in numbers))
            final_text = "\n".join(lines)
        grounding = GroundingAssessment(
            passed=grounding_passed,
            calibrated=False,
            required_claim_count=len(planned),
            supported_claim_count=supported,
            partially_supported_claim_count=partial,
            unsupported_claim_count=unsupported,
            contradicted_claim_count=contradicted,
            uncertain_claim_count=uncertain,
            missing_claim_keys=[
                claim_rows[i].claim_key
                for i, status in enumerate(claim_statuses)
                if status != ClaimVerificationStatus.SUPPORTED
            ],
            explanation=(
                "All required planned claims must pass deterministic lexical and evidence-count "
                "gates; this is not semantic entailment."
            ),
            configuration_version=self.settings.verification_configuration_version,
        )
        citation_assessment = CitationAssessment(
            passed=citation_passed,
            citation_coverage=coverage,
            citation_count=len(citations),
            verified_count=citation_verified,
            invalid_count=max(invalid, invalid_citations),
            irrelevant_count=sum(
                item.verification_status == CitationStatus.IRRELEVANT for item in citations
            ),
            unsupported_count=sum(
                item.verification_status == CitationStatus.UNSUPPORTED for item in citations
            ),
            contradicted_count=sum(
                item.verification_status == CitationStatus.CONTRADICTED for item in citations
            ),
            explanation=(
                "Citation coverage counts verified citations divided by generated citations; "
                "citation presence alone is not support."
            ),
            configuration_version=self.settings.verification_configuration_version,
        )
        return AnswerResponse(
            answer_id=answer_id,
            agra_run_id=run_id,
            outcome=outcome,
            query=query,
            snapshot_revision=snapshot_revision,
            answer_text=final_text,
            claims=claim_rows,
            citations=citations,
            evidence_references=[item.reference for item in evidence],
            evidence_qualifications=evidence,
            claim_verifications=verifications,
            uncertainty_disclosures=["Lexical verification is not calibrated semantic entailment."]
            if uncertain
            else [],
            contradiction_disclosures=[
                "At least one required claim has contradictory source evidence."
            ]
            if contradicted
            else [],
            excluded_claims=excluded,
            grounding=grounding,
            citation_assessment=citation_assessment,
            generation=generation,
            verifier=verifier_metadata(self.settings.verification_configuration_version),
            generation_configuration_version=self.settings.configuration_version,
            verification_configuration_version=self.settings.verification_configuration_version,
            agra_mode=mode,
            phase7_handoff_schema_version=phase7_version,
            created_at=created,
            reason_code=None if outcome == AnswerOutcome.ANSWER_RELEASED else outcome.value,
            rationale=(
                "Every planned factual claim passed configured release gates."
                if outcome == AnswerOutcome.ANSWER_RELEASED
                else (
                    "The answer was withheld because one or more grounding or citation "
                    "gates failed."
                )
            ),
        )

    @staticmethod
    def _source_status(item):
        return item.source_status

    @staticmethod
    def _classification(status):
        from app.schemas.verification import VerificationClassification

        return {
            ClaimVerificationStatus.SUPPORTED: VerificationClassification.SUPPORTED,
            ClaimVerificationStatus.PARTIALLY_SUPPORTED: VerificationClassification.INSUFFICIENT,
            ClaimVerificationStatus.UNSUPPORTED: VerificationClassification.INSUFFICIENT,
            ClaimVerificationStatus.CONTRADICTED: VerificationClassification.CONTRADICTED,
            ClaimVerificationStatus.UNCERTAIN: VerificationClassification.UNCERTAIN,
            ClaimVerificationStatus.INVALID_CITATION: VerificationClassification.SOURCE_UNAVAILABLE,
        }[status]

    @staticmethod
    def _insufficient_classification():
        from app.schemas.verification import VerificationClassification

        return VerificationClassification.INSUFFICIENT

    def _failure(
        self,
        answer_id,
        run_id,
        snapshot_revision,
        query,
        mode,
        outcome,
        rationale,
        reason_code,
        *,
        phase7_version="phase7-answer-ready-v1",
        generation=None,
    ):
        from app.schemas.agra import AGRAControllerMode

        empty_grounding = GroundingAssessment(
            passed=False,
            required_claim_count=0,
            supported_claim_count=0,
            partially_supported_claim_count=0,
            unsupported_claim_count=0,
            contradicted_claim_count=0,
            uncertain_claim_count=0,
            explanation=rationale,
            configuration_version=self.settings.verification_configuration_version,
        )
        empty_citations = CitationAssessment(
            passed=False,
            citation_coverage=0,
            citation_count=0,
            verified_count=0,
            invalid_count=0,
            irrelevant_count=0,
            unsupported_count=0,
            contradicted_count=0,
            explanation="No releasable claim citations were produced.",
            configuration_version=self.settings.verification_configuration_version,
        )
        return AnswerResponse(
            answer_id=answer_id,
            agra_run_id=run_id,
            outcome=outcome,
            query=query or "Unavailable query",
            snapshot_revision=snapshot_revision,
            grounding=empty_grounding,
            citation_assessment=empty_citations,
            generation=generation,
            verifier=verifier_metadata(self.settings.verification_configuration_version),
            generation_configuration_version=self.settings.configuration_version,
            verification_configuration_version=self.settings.verification_configuration_version,
            agra_mode=AGRAControllerMode(mode),
            phase7_handoff_schema_version=phase7_version,
            created_at=datetime.now(UTC),
            reason_code=reason_code,
            rationale=rationale,
        )
