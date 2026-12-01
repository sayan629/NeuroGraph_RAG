from datetime import UTC, datetime
from threading import Event
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.core.verification_config import VerificationSettings
from app.schemas.verification import (
    EvidenceSupportAssessment,
    EvidenceVerificationRequest,
    EvidenceVerificationResult,
    SourceResolutionStatus,
    SourceSpanReference,
    SupportKind,
    VerificationClassification,
    VerificationMethodMetadata,
)
from app.schemas.verification_evaluation import VerificationEvaluationExample
from app.services.evidence_assessment import assess_relation
from app.services.evidence_verification import DeterministicLexicalVerifier, RelationClaim
from app.services.source_resolution import ResolvedSource
from app.services.verification import VerificationService, VerificationUnavailable
from app.services.verification_evaluation import (
    evaluate_annotations,
    evaluate_calibration,
    evaluate_classification,
    evaluate_operational,
    load_annotations_jsonl,
)


def claim(**overrides):
    values = {
        "assertion_id": uuid4(),
        "snapshot_revision": uuid4(),
        "subject": "Alice Smith",
        "subject_aliases": ("Alice",),
        "predicate": "founded",
        "object": "Acme Labs",
        "object_aliases": ("Acme",),
        "qualifiers": {},
    }
    return RelationClaim(**(values | overrides))


def test_source_span_reference_requires_exact_nonempty_intervals():
    values = {
        "evidence_id": uuid4(),
        "snapshot_revision": uuid4(),
        "document_id": uuid4(),
        "chunk_id": uuid4(),
        "source_span_id": uuid4(),
        "start_char": 1,
        "end_char": 5,
        "original_start_offset": 2,
        "original_end_offset": 6,
        "expected_exact_text": "text",
    }
    assert SourceSpanReference(**values).end_char == 5
    with pytest.raises(ValidationError):
        SourceSpanReference(**(values | {"end_char": 1}))
    with pytest.raises(ValidationError):
        SourceSpanReference(**(values | {"expected_exact_text": "x"}))


def test_lexical_verifier_distinguishes_support_contradiction_and_cooccurrence():
    verifier = DeterministicLexicalVerifier()
    supported = verifier.verify(claim(), "Alice Smith founded Acme Labs in 1999.")
    assert supported.classification == VerificationClassification.SUPPORTED
    assert supported.support_kind == SupportKind.DIRECT
    contradicted = verifier.verify(claim(predicate="support"), "Alice does not support Acme Labs.")
    assert contradicted.classification == VerificationClassification.CONTRADICTED
    assert contradicted.support_kind == SupportKind.CONTRADICTORY
    cooccurrence = verifier.verify(claim(), "Alice Smith and Acme Labs appeared together.")
    assert cooccurrence.classification == VerificationClassification.INSUFFICIENT
    assert cooccurrence.support_kind == SupportKind.CO_OCCURRENCE
    past_tense = verifier.verify(claim(), "Alice Smith did not found Acme Labs.")
    assert past_tense.classification == VerificationClassification.CONTRADICTED


def test_lexical_verifier_handles_polarity_qualifiers_and_temporal_disagreement():
    verifier = DeterministicLexicalVerifier()
    negative = verifier.verify(
        claim(predicate="support", qualifiers={"polarity": "negative"}),
        "Alice does not support Acme Labs.",
    )
    assert negative.classification == VerificationClassification.SUPPORTED
    changed_date = verifier.verify(
        claim(qualifiers={"year": "2001"}), "Alice founded Acme Labs in 1999."
    )
    assert changed_date.classification == VerificationClassification.CONTRADICTED


def result(
    run_id,
    assertion_id,
    classification,
    *,
    source_status=SourceResolutionStatus.ACTIVE,
    exact_text="passage",
    evidence_id=None,
):
    evidence_id = evidence_id or uuid4()
    source_group = uuid4()
    exact_text = exact_text or ""
    return EvidenceVerificationResult(
        verification_id=uuid4(),
        run_id=run_id,
        assertion_id=assertion_id,
        snapshot_revision=uuid4(),
        document_id=uuid4(),
        chunk_id=uuid4(),
        evidence_id=evidence_id,
        source_span_id=uuid4(),
        start_char=0,
        end_char=len(exact_text),
        original_start_offset=0,
        original_end_offset=len(exact_text),
        exact_source_text=exact_text,
        source_status=source_status,
        subject="Alice",
        predicate="founded",
        object="Acme",
        assessment=EvidenceSupportAssessment(
            classification=classification,
            support_kind=SupportKind.DIRECT,
            explanation="unit test",
        ),
        method=VerificationMethodMetadata(
            method_name="deterministic-lexical",
            method_version="1",
            configuration_version="lexical-v1",
            configuration_digest="0" * 64,
        ),
        executed_at=datetime.now(UTC),
        latency_ms=0,
    ), source_group


def test_relation_assessment_preserves_conflicting_passages_without_majority_vote():
    run_id, assertion_id, snapshot = uuid4(), uuid4(), uuid4()
    first, first_group = result(run_id, assertion_id, VerificationClassification.SUPPORTED)
    second, second_group = result(run_id, assertion_id, VerificationClassification.CONTRADICTED)
    assessment = assess_relation(
        run_id,
        assertion_id,
        snapshot,
        [first, second],
        {first.verification_id: first_group, second.verification_id: second_group},
    )
    assert assessment.classification == VerificationClassification.MIXED
    assert assessment.contradiction.detected
    assert set(assessment.verification_ids) == {first.verification_id, second.verification_id}
    assert assessment.supporting_evidence_count == assessment.contradicting_evidence_count == 1
    assert assessment.support_score == assessment.contradiction_score == 0.5
    assert assessment.evidence_diversity == 1.0

    only_negative, only_group = result(
        run_id, assertion_id, VerificationClassification.CONTRADICTED
    )
    contradicted = assess_relation(
        run_id,
        assertion_id,
        snapshot,
        [only_negative],
        {only_negative.verification_id: only_group},
    )
    assert contradicted.classification == VerificationClassification.CONTRADICTED
    assert contradicted.contradiction.detected


def test_withdrawn_source_is_unavailable_and_not_counted_as_uncertainty():
    run_id, assertion_id, snapshot = uuid4(), uuid4(), uuid4()
    withdrawn, group = result(
        run_id,
        assertion_id,
        VerificationClassification.SOURCE_UNAVAILABLE,
        source_status=SourceResolutionStatus.WITHDRAWN,
        exact_text="historical",
    )
    assessment = assess_relation(
        run_id, assertion_id, snapshot, [withdrawn], {withdrawn.verification_id: group}
    )
    assert assessment.classification == VerificationClassification.SOURCE_UNAVAILABLE
    assert assessment.provenance_validity == 1.0
    assert assessment.evidence_coverage == 0.0
    assert assessment.unavailable_evidence_count == 1
    assert assessment.uncertain_evidence_count == 0
    assert not assessment.uncertainty.present
    assert assessment.support_score is None


def test_verification_evaluation_separates_classes_validity_and_calibration():
    scores = evaluate_classification(
        ["SUPPORTED", "CONTRADICTED", "UNCERTAIN"],
        ["SUPPORTED", "SUPPORTED", "UNCERTAIN"],
    )
    assert scores.accuracy == pytest.approx(2 / 3)
    assert scores.contradiction_recall == 0
    assert scores.f1["CONTRADICTED"] == 0
    assert scores.uncertainty_precision == 1
    assert scores.confusion_matrix["CONTRADICTED"]["SUPPORTED"] == 1

    uncalibrated = evaluate_calibration([None, None], [1, 0])
    assert uncalibrated.brier_score is None
    calibrated = evaluate_calibration([0.9, 0.2], [1, 0])
    assert calibrated.brier_score == pytest.approx(0.025)
    assert calibrated.expected_calibration_error is not None

    operational = evaluate_operational(
        source_span_valid=[True, False], latency_ms=[10, 30], measured_costs=[0.1, 0.2]
    )
    assert operational.source_span_validity_rate == 0.5
    assert operational.mean_latency_ms == 20
    assert operational.p95_latency_ms == 30
    assert operational.measured_cost == pytest.approx(0.3)


def test_annotation_jsonl_runs_separate_source_validity_and_classifier_tracks(tmp_path):
    common = {
        "split": "test",
        "source_group": uuid4(),
        "assertion_id": uuid4(),
        "snapshot_revision": uuid4(),
        "document_id": uuid4(),
        "chunk_id": uuid4(),
        "source_span_id": uuid4(),
        "start_char": 0,
        "end_char": 19,
        "original_start_offset": 0,
        "original_end_offset": 19,
        "subject": "Alice",
        "predicate": "founded",
        "object": "Acme",
        "exact_source_text": "Alice founded Acme.",
        "source_span_valid": True,
        "gold_class": "SUPPORTED",
        "support_kind": "direct",
        "annotator_ids": ["reviewer-1"],
        "adjudicated": True,
    }
    valid = VerificationEvaluationExample(example_id="valid-1", **common)
    invalid = VerificationEvaluationExample(
        example_id="invalid-1", **(common | {"source_span_valid": False})
    )
    path = tmp_path / "annotations.jsonl"
    path.write_text(
        "\n".join([valid.model_dump_json(), invalid.model_dump_json()]),
        encoding="utf-8",
    )
    loaded = load_annotations_jsonl(path)
    summary = evaluate_annotations(loaded, DeterministicLexicalVerifier(), split="test")
    assert summary.classification.count == 1
    assert summary.classification.accuracy == 1.0
    assert summary.operational.source_span_validity_rate == 0.5
    assert summary.operational.measured_cost is None


def test_verifier_timeout_is_retryable_and_a_new_run_gets_a_new_id():
    assertion_id, snapshot, document, chunk, evidence = (
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
    )
    reference = SourceSpanReference(
        evidence_id=evidence,
        snapshot_revision=snapshot,
        document_id=document,
        chunk_id=chunk,
        source_span_id=uuid4(),
        start_char=0,
        end_char=19,
        original_start_offset=0,
        original_end_offset=19,
    )
    assertion = {
        "assertion_id": assertion_id,
        "snapshot_revision": snapshot,
        "subject": "Alice",
        "subject_aliases": ["Alice"],
        "predicate": "founded",
        "object_name": "Acme",
        "object_aliases": ["Acme"],
        "qualifiers": {},
    }
    source_group = uuid4()

    class MemoryStore:
        results = {}

        def assertion(self, _: UUID):
            return assertion

        def reference(self, *args):
            return reference, source_group

        def start_run(self, **kwargs):
            return uuid4(), False

        def finish_run(self, run_id, results, _assessment):
            self.results[run_id] = results

        def results_for_run(self, run_id):
            return self.results.get(run_id, [])

    class MemoryResolver:
        def resolve(self, *_args, **_kwargs):
            return ResolvedSource(
                assertion_id=assertion_id,
                evidence_id=evidence,
                snapshot_revision=snapshot,
                document_id=document,
                chunk_id=chunk,
                source_span_id=reference.source_span_id,
                start_char=0,
                end_char=19,
                original_start_offset=0,
                original_end_offset=19,
                exact_source_text="Alice founded Acme.",
                surrounding_context="Alice founded Acme.",
                source_status=SourceResolutionStatus.ACTIVE,
                source_group=source_group,
            )

    release_verifier = Event()

    class SlowVerifier:
        name = "deterministic-lexical"
        version = "slow-fixture"
        configuration_version = "lexical-v1"

        def verify(self, *_args, **_kwargs):
            release_verifier.wait()
            return EvidenceSupportAssessment(
                classification=VerificationClassification.SUPPORTED,
                support_kind=SupportKind.DIRECT,
                explanation="slow fixture",
            )

    memory = MemoryStore()
    timed = VerificationService(
        memory,
        MemoryResolver(),
        VerificationSettings(_env_file=None, timeout_seconds=0.001),
        SlowVerifier(),
    )
    request = EvidenceVerificationRequest(assertion_id=assertion_id, source=reference)
    failed = timed.verify_evidence(request)
    release_verifier.set()
    assert failed.assessment.classification == VerificationClassification.UNCERTAIN
    assert failed.error_code == "verifier_timeout"
    assert failed.retryable

    retried = VerificationService(
        memory,
        MemoryResolver(),
        VerificationSettings(_env_file=None),
    ).verify_evidence(request)
    assert retried.assessment.classification == VerificationClassification.SUPPORTED
    assert retried.run_id != failed.run_id

    with pytest.raises(VerificationUnavailable):
        VerificationService(
            memory,
            MemoryResolver(),
            VerificationSettings(_env_file=None, verifier_name="missing-method"),
        )
