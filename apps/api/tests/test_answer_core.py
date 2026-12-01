from datetime import UTC, datetime
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.answer_config import AnswerSettings
from app.schemas.agra import AGRAControllerMode, AGRAEvidenceReference
from app.schemas.answers import (
    AnswerClaim,
    AnswerClaimType,
    AnswerOutcome,
    AnswerProposition,
    AnswerResponse,
    CitationAssessment,
    CitationStatus,
    ClaimCitation,
    ClaimVerificationStatus,
    EvidenceEligibility,
    GeneratedClaim,
    GeneratedDraft,
    GroundingAssessment,
    PlannedAnswerClaim,
    QualifiedAnswerEvidence,
)
from app.schemas.verification import (
    SourceResolutionStatus,
    VerificationMethodMetadata,
)
from app.services.answer_generation import (
    GenerationProviderError,
    MockGenerationProvider,
    execute_generation,
)
from app.services.answer_pipeline import lexical_verify_claim
from app.services.evidence_verification import DeterministicLexicalVerifier


def _planned() -> PlannedAnswerClaim:
    return PlannedAnswerClaim(
        claim_id=uuid4(),
        claim_key="acquisition",
        plan_id=uuid4(),
        relation_key="acquisition",
        proposition=AnswerProposition(subject="Acme", predicate="acquired", object="Beta"),
        required_evidence_count=1,
        minimum_distinct_source_groups=1,
        related_assertion_ids=[uuid4()],
    )


def _evidence(claim: PlannedAnswerClaim) -> QualifiedAnswerEvidence:
    ref = AGRAEvidenceReference(
        snapshot_revision=uuid4(),
        document_id=uuid4(),
        chunk_id=uuid4(),
        source_span_id=uuid4(),
        start_char=0,
        end_char=20,
        original_start_offset=0,
        original_end_offset=20,
        evidence_id=uuid4(),
        assertion_id=claim.related_assertion_ids[0],
        source_group=uuid4(),
    )
    return QualifiedAnswerEvidence(
        evidence_id=ref.evidence_id,
        reference=ref,
        exact_source_text="Acme acquired Beta.",
        source_group=ref.source_group,
        assertion_id=ref.assertion_id,
        source_status=SourceResolutionStatus.ACTIVE,
        eligibility=EvidenceEligibility.ELIGIBLE,
    )


def test_mock_provider_emits_only_plan_claim_keys_and_matching_evidence():
    claim = _planned()
    evidence = _evidence(claim)
    draft, usage = MockGenerationProvider().generate([claim], [evidence], AnswerSettings())
    assert usage is None
    assert [item.claim_key for item in draft.claims] == [claim.claim_key]
    assert draft.claims[0].evidence_ids == [evidence.evidence_id]


def test_lexical_baseline_supports_direct_relation_but_not_unrelated_span():
    claim = _planned()
    evidence = _evidence(claim)
    supported, citation, _ = lexical_verify_claim(
        claim,
        "Acme acquired Beta.",
        evidence,
        DeterministicLexicalVerifier(),
    )
    assert supported == ClaimVerificationStatus.SUPPORTED
    assert citation == CitationStatus.VERIFIED

    unrelated = evidence.model_copy(update={"exact_source_text": "Acme discussed Beta."})
    unsupported, citation, _ = lexical_verify_claim(
        claim,
        "Acme acquired Beta.",
        unrelated,
        DeterministicLexicalVerifier(),
    )
    assert unsupported == ClaimVerificationStatus.PARTIALLY_SUPPORTED
    assert citation == CitationStatus.UNSUPPORTED


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("Acme did not acquire Beta.", ClaimVerificationStatus.CONTRADICTED),
        ("Beta was acquired by Acme.", ClaimVerificationStatus.SUPPORTED),
        ("Acme acquired Gamma.", ClaimVerificationStatus.PARTIALLY_SUPPORTED),
    ],
)
def test_lexical_baseline_preserves_polarity_and_direction(source, expected):
    claim = _planned()
    evidence = _evidence(claim).model_copy(update={"exact_source_text": source})
    status, _, _ = lexical_verify_claim(
        claim, "Acme acquired Beta.", evidence, DeterministicLexicalVerifier()
    )
    assert status == expected


def test_generated_sentence_must_express_planned_relation():
    claim = _planned()
    status, citation, _ = lexical_verify_claim(
        claim,
        "Acme and Beta are companies.",
        _evidence(claim),
        DeterministicLexicalVerifier(),
    )
    assert status == ClaimVerificationStatus.UNSUPPORTED
    assert citation == CitationStatus.IRRELEVANT


def test_generation_retries_bounded_provider_errors():
    claim = _planned()
    evidence = _evidence(claim)

    class FlakyProvider:
        name = "test-flaky"
        model = "test"
        calls = 0

        def generate(self, claims, evidence, settings):
            self.calls += 1
            if self.calls == 1:
                raise GenerationProviderError("temporary")
            return GeneratedDraft(
                claims=[
                    GeneratedClaim(
                        claim_key=claims[0].claim_key,
                        text="Acme acquired Beta.",
                        evidence_ids=[evidence[0].evidence_id],
                    )
                ]
            ), 3

    provider = FlakyProvider()
    result = execute_generation(
        provider,
        [claim],
        [evidence],
        AnswerSettings(retry_limit=1),
    )
    assert provider.calls == 2
    assert result.metadata.token_usage == 3
    assert result.metadata.retry_limit == 1


def test_released_answer_schema_rejects_unverified_claim_citations():
    answer_id = uuid4()
    plan = _planned()
    evidence = _evidence(plan)
    claim_id = uuid4()
    citation_id = uuid4()
    verification_id = uuid4()
    method = VerificationMethodMetadata(
        method_name="lexical",
        method_version="1",
        configuration_version="test",
        configuration_digest="0" * 64,
    )
    claim = AnswerClaim(
        claim_id=claim_id,
        claim_key=plan.claim_key,
        plan_id=plan.plan_id,
        relation_key=plan.relation_key,
        claim_type=AnswerClaimType.RELATION,
        proposition=plan.proposition,
        text="Acme acquired Beta.",
        verification_status=ClaimVerificationStatus.SUPPORTED,
        citation_ids=[citation_id],
    )
    citation = ClaimCitation(
        citation_id=citation_id,
        answer_id=answer_id,
        claim_id=claim_id,
        evidence_id=evidence.evidence_id,
        reference=evidence.reference,
        exact_quote=evidence.exact_source_text,
        source_status=SourceResolutionStatus.ACTIVE,
        verification_status=CitationStatus.UNSUPPORTED,
        verification_result_id=verification_id,
        verifier=method,
    )
    payload = {
        "answer_id": answer_id,
        "agra_run_id": uuid4(),
        "outcome": AnswerOutcome.ANSWER_RELEASED,
        "query": "What did Acme do?",
        "snapshot_revision": evidence.reference.snapshot_revision,
        "answer_text": "Acme acquired Beta. [1]",
        "claims": [claim],
        "citations": [citation],
        "grounding": GroundingAssessment(
            passed=True,
            required_claim_count=1,
            supported_claim_count=1,
            partially_supported_claim_count=0,
            unsupported_claim_count=0,
            contradicted_claim_count=0,
            uncertain_claim_count=0,
            explanation="pass",
            configuration_version="test",
        ),
        "citation_assessment": CitationAssessment(
            passed=True,
            citation_coverage=1,
            citation_count=1,
            verified_count=1,
            invalid_count=0,
            irrelevant_count=0,
            unsupported_count=0,
            contradicted_count=0,
            explanation="pass",
            configuration_version="test",
        ),
        "verifier": method,
        "generation_configuration_version": "test",
        "verification_configuration_version": "test",
        "agra_mode": AGRAControllerMode.WITH_SOURCE_VERIFICATION,
        "phase7_handoff_schema_version": "phase7-answer-ready-v1",
        "created_at": datetime.now(UTC),
        "rationale": "released",
    }
    with pytest.raises(ValidationError):
        AnswerResponse.model_validate(payload)


def test_retry_limit_zero_does_not_retry():
    class BrokenProvider:
        name = "broken"
        model = None
        calls = 0

        def generate(self, claims, evidence, settings):
            self.calls += 1
            raise GenerationProviderError("failed")

    provider = BrokenProvider()
    with pytest.raises(GenerationProviderError):
        execute_generation(provider, [_planned()], [], AnswerSettings(retry_limit=0))
    assert provider.calls == 1
