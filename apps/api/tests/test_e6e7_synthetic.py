from __future__ import annotations

import hashlib
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import create_engine

from app.schemas.agra import (
    AGRAAnswerReadyHandoff,
    AGRABudgetLimits,
    AGRACompleteWitnessAssessment,
    AGRACompleteWitnessRelation,
    AGRAControllerMode,
    AGRAEntityRequirement,
    AGRAEvidenceReference,
    AGRAEvidenceSufficiency,
    AGRAEvidenceRequirement,
    AGRAExecutionRequest,
    AGRAPlanStatus,
    AGRAQueryPlan,
    AGRARelationRequirement,
    AGRASourceVerificationMode,
)
from app.schemas.answers import (
    AnswerClaim,
    AnswerClaimType,
    AnswerOutcome,
    AnswerProposition,
    AnswerResponse,
    CitationAssessment,
    CitationStatus,
    ClaimCitation,
    ClaimVerificationResult,
    ClaimVerificationStatus,
    ExcludedClaim,
    EvidenceEligibility,
    GroundingAssessment,
    PlannedAnswerClaim,
    QualifiedAnswerEvidence,
    StoredAnswerHandoff,
)
from app.schemas.verification import (
    EvidenceSupportAssessment,
    EvidenceVerificationResult,
    SourceResolutionStatus,
    SupportKind,
    VerificationClassification,
    VerificationMethodMetadata,
)
from app.services.answer_pipeline import AnswerSourceResolver, verifier_metadata
from app.services.documents import digest, stable_id
from experiments.e6e7_synthetic.contract import (
    Arm,
    ContractFailure,
    E6E7SyntheticAdapter,
    Gate,
    PairFixture,
    PairManifest,
    Phase7Attempt,
    PostControllerEvent,
    SyntheticResponseConformance,
    SyntheticAssertion,
    SyntheticClaimCandidate,
    SyntheticSettings,
    build_synthetic_event_chain,
    canonical_synthetic_json_bytes,
    compute_answer_release_eligibility,
    read_synthetic_event_chain,
    synthetic_json_digest,
    verify_synthetic_chain_anchor,
    verify_synthetic_event_chain,
    write_synthetic_chain_anchor,
    write_synthetic_event_chain,
)


SOURCE = "Ada Lovelace designed the Analytical Engine."


def _sha(label: str) -> str:
    return hashlib.sha256(label.encode("utf-8")).hexdigest()


def _sqlite_resolver(snapshot, document, chunk, source_span, evidence, assertion, group):
    """Use the actual Phase 8 source resolver against disposable synthetic SQLite tables."""
    engine = create_engine("sqlite:///:memory:")
    with engine.begin() as conn:
        conn.exec_driver_sql(
            "CREATE TABLE corpus_snapshots (snapshot_revision CHAR(32), corpus_id TEXT, "
            "manifest_sha256 TEXT, normalization_version TEXT, chunking_profile TEXT, published_at TEXT)"
        )
        conn.exec_driver_sql(
            "CREATE TABLE documents (document_id CHAR(32), corpus_id TEXT, source_key TEXT, withdrawn_at TEXT)"
        )
        conn.exec_driver_sql(
            "CREATE TABLE document_revisions (snapshot_revision CHAR(32), document_id CHAR(32), "
            "corpus_id TEXT, title TEXT, media_type TEXT, source_group CHAR(32), source_locator TEXT, "
            "text_sha256 TEXT, original_sha256 TEXT, original_file BLOB, original_text TEXT, normalized_text TEXT)"
        )
        conn.exec_driver_sql(
            "CREATE TABLE document_chunks (snapshot_revision CHAR(32), document_id CHAR(32), "
            "chunk_id CHAR(32), chunk_index INTEGER, text TEXT, text_sha256 TEXT, codepoint_length INTEGER, "
            "document_start INTEGER, document_end INTEGER, sources TEXT, created_at TEXT)"
        )
        conn.exec_driver_sql(
            "CREATE TABLE graph_relation_assertions (assertion_id CHAR(32), snapshot_revision CHAR(32))"
        )
        conn.exec_driver_sql(
            "CREATE TABLE graph_relation_evidence (evidence_id CHAR(32), assertion_id CHAR(32), "
            "snapshot_revision CHAR(32), document_id CHAR(32), chunk_id CHAR(32), source_span_id CHAR(32), "
            "start_char INTEGER, end_char INTEGER, original_start_offset INTEGER, original_end_offset INTEGER, "
            "exact_text TEXT, extraction_confidence FLOAT, extractor_metadata TEXT, created_at TEXT)"
        )
        conn.exec_driver_sql(
            "INSERT INTO corpus_snapshots VALUES (?, ?, ?, ?, ?, ?)",
            (snapshot.hex, "synthetic-corpus", _sha("manifest"), "lf-nfc-v1", "{}", "2026-12-03T00:00:00"),
        )
        conn.exec_driver_sql(
            "INSERT INTO documents VALUES (?, ?, ?, NULL)",
            (document.hex, "synthetic-corpus", "synthetic-doc"),
        )
        conn.exec_driver_sql(
            "INSERT INTO document_revisions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                snapshot.hex,
                document.hex,
                "synthetic-corpus",
                "Synthetic source",
                "text/plain",
                group.hex,
                None,
                digest(SOURCE),
                digest(SOURCE),
                SOURCE.encode("utf-8"),
                SOURCE,
                SOURCE,
            ),
        )
        conn.exec_driver_sql(
            "INSERT INTO document_chunks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                snapshot.hex,
                document.hex,
                chunk.hex,
                0,
                SOURCE,
                digest(SOURCE),
                len(SOURCE),
                0,
                len(SOURCE),
                "[]",
                "2026-12-03T00:00:00",
            ),
        )
        conn.exec_driver_sql(
            "INSERT INTO graph_relation_assertions VALUES (?, ?)",
            (assertion.hex, snapshot.hex),
        )
        conn.exec_driver_sql(
            "INSERT INTO graph_relation_evidence VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                evidence.hex,
                assertion.hex,
                snapshot.hex,
                document.hex,
                chunk.hex,
                source_span.hex,
                0,
                len(SOURCE),
                0,
                len(SOURCE),
                SOURCE,
                1.0,
                "{}",
                "2026-12-03T00:00:00",
            ),
        )
    return engine, AnswerSourceResolver(engine)


def _make_pair(*, abstain_e6: bool = False):
    experiment_id, pair_id, query_id, snapshot = uuid4(), uuid4(), uuid4(), uuid4()
    plan_id, assertion_id, evidence_id = uuid4(), uuid4(), uuid4()
    document_id, chunk_id, group_id = uuid4(), uuid4(), uuid4()
    source_span_id = stable_id("span", snapshot, document_id, chunk_id, 0, len(SOURCE))
    e6_run, e7_run = uuid4(), uuid4()
    e6_verification_run, e7_verification_run = uuid4(), uuid4()
    now = datetime.now(UTC)
    controller_completed = now
    event_started = now + timedelta(seconds=1)
    event_completed = now + timedelta(seconds=2)
    result_time = now + timedelta(seconds=1, milliseconds=500)

    profile = SyntheticSettings(
        phase6_configuration_digest=_sha("phase6-fixture"),
        generation_configuration_digest=_sha("generation-fixture"),
        claim_verification_configuration_digest=_sha("claim-fixture"),
        citation_coverage_threshold=1.0,
        max_evidence_total=20,
        max_source_characters=32_768,
        max_total_source_characters=131_072,
        configuration_version="synthetic-settings-v1",
    )
    reference = AGRAEvidenceReference(
        snapshot_revision=snapshot,
        document_id=document_id,
        chunk_id=chunk_id,
        source_span_id=source_span_id,
        start_char=0,
        end_char=len(SOURCE),
        original_start_offset=0,
        original_end_offset=len(SOURCE),
        evidence_id=evidence_id,
        assertion_id=assertion_id,
        source_group=group_id,
    )
    plan = AGRAQueryPlan(
        plan_id=plan_id,
        snapshot_revision=snapshot,
        plan_version="synthetic-plan-v1",
        validator_name="synthetic-fixture",
        validator_version="1",
        entities=[
            AGRAEntityRequirement(entity_key="person", canonical_name="Ada Lovelace"),
            AGRAEntityRequirement(entity_key="work", canonical_name="Analytical Engine"),
        ],
        relations=[
            AGRARelationRequirement(
                relation_key="design_relation",
                subject_key="person",
                predicate="designed",
                object_key="work",
                assertion_id=assertion_id,
                evidence=AGRAEvidenceRequirement(
                    min_supporting_passages=1,
                    min_distinct_source_groups=1,
                    require_canonical_source_spans=True,
                ),
            )
        ],
    )
    query = "Who designed the Analytical Engine?"
    budget = AGRABudgetLimits(max_iterations=4, max_verification_calls=4)
    candidate_stream_digest = synthetic_json_digest([reference.model_dump(mode="json")])
    budget_digest = synthetic_json_digest(
        {"budget": budget.model_dump(mode="json"), "top_k": 10}
    )
    manifest = PairManifest(
        experiment_id=experiment_id,
        pair_id=pair_id,
        authorization_reference="synthetic-test-fixture-only",
        query_id=query_id,
        query_digest=synthetic_json_digest(query),
        snapshot_revision=snapshot,
        plan_id=plan_id,
        plan_version="synthetic-plan-v1",
        plan_digest=synthetic_json_digest(plan),
        phase7_run_ids={Arm.E6: e6_run, Arm.E7: e7_run},
        candidate_stream_digest=candidate_stream_digest,
        budget_digest=budget_digest,
        settings_digest=profile.digest,
    )

    attempts = {}
    events = {}
    candidates = {}
    for arm, run_id, mode, status, verification_run_id in (
        (
            Arm.E6,
            e6_run,
            AGRAControllerMode.WITHOUT_SOURCE_VERIFICATION,
            AGRASourceVerificationMode.DISABLED_ABLATION,
            e6_verification_run,
        ),
        (
            Arm.E7,
            e7_run,
            AGRAControllerMode.WITH_SOURCE_VERIFICATION,
            AGRASourceVerificationMode.ENABLED,
            e7_verification_run,
        ),
    ):
        request = AGRAExecutionRequest(
            query_id=query_id,
            query=query,
            snapshot_revision=snapshot,
            mode=mode,
            plans=[plan],
            budget=budget,
        )
        witness = AGRACompleteWitnessAssessment(
            plan_id=plan_id,
            plan_version=plan.plan_version,
            plan_complete=True,
            complete=True,
            source_verification_mode=status,
            obligations=[
                AGRACompleteWitnessRelation(
                    relation_key="design_relation",
                    relation_assertion_ids=[assertion_id],
                    candidate_passage_count=1,
                    supported_passage_count=None if arm == Arm.E6 else 1,
                    distinct_source_group_count=1,
                    evidence_requirements_met=True,
                    source_verification_passed=None if arm == Arm.E6 else True,
                    complete=True,
                    evidence_references=[reference],
                )
            ],
            binding_compatible=True,
            unresolved_material_contradiction=False,
        )
        sufficiency = AGRAEvidenceSufficiency(
            plan_status=AGRAPlanStatus.VALID,
            complete_witness_passed=True,
            gate_variant=status,
            minimum_hop_support=1,
            hop_coverage=1,
            relevance=1,
            uncertainty=0,
            sufficiency_score=1,
            threshold_sufficiency=0.8,
            threshold_uncertainty=0.2,
            supporting_evidence_count=None if arm == Arm.E6 else 1,
            contradicting_evidence_count=0,
            uncertain_evidence_count=0,
            unavailable_evidence_count=0,
            provenance_validity=1,
            evidence_coverage=1,
            source_diversity=1,
            explanation="Synthetic complete witness fixture.",
            configuration_version="synthetic-agra-v1",
        )
        handoff = AGRAAnswerReadyHandoff(
            mode=mode,
            source_verification_status=status,
            witness=witness,
            sufficiency=sufficiency,
            qualifying_evidence=[reference],
            citation_references=[reference],
            decision_rationale="Synthetic answer-ready fixture; not a generated answer.",
            verification_results=[],
        )
        abstains = arm == Arm.E6 and abstain_e6
        stored = None
        decision = "ABSTAIN" if abstains else "ANSWER"
        if not abstains:
            stored = StoredAnswerHandoff(
                run_id=run_id,
                query_id=query_id,
                query=request.query,
                snapshot_revision=snapshot,
                mode=mode,
                decision="ANSWER",
                decision_stage="answer_ready",
                handoff=handoff.model_dump(mode="json"),
                verification_result_ids=[],
            ).model_dump(mode="json")
        attempts[arm] = Phase7Attempt(
            arm=arm,
            run_id=run_id,
            query_id=query_id,
            snapshot_revision=snapshot,
            mode=mode,
            source_verification_status=status,
            decision=decision,
            completed_at=controller_completed,
            request=request.model_dump(mode="json"),
            stored_handoff=stored,
            candidate_stream=(reference,),
            candidate_stream_digest=manifest.candidate_stream_digest,
            budget_digest=manifest.budget_digest,
        )
        if abstains:
            events[arm] = None
            candidates[arm] = ()
            continue
        method = VerificationMethodMetadata(
            method_name="synthetic-fixture-verifier",
            method_version="1",
            configuration_version="synthetic-phase6-v1",
            configuration_digest=profile.phase6_configuration_digest,
        )
        result = EvidenceVerificationResult(
            verification_id=uuid4(),
            run_id=verification_run_id,
            assertion_id=assertion_id,
            snapshot_revision=snapshot,
            document_id=document_id,
            chunk_id=chunk_id,
            evidence_id=evidence_id,
            source_span_id=source_span_id,
            start_char=0,
            end_char=len(SOURCE),
            original_start_offset=0,
            original_end_offset=len(SOURCE),
            exact_source_text=SOURCE,
            source_status=SourceResolutionStatus.ACTIVE,
            subject="Ada Lovelace",
            predicate="designed",
            object="Analytical Engine",
            assessment=EvidenceSupportAssessment(
                classification=VerificationClassification.SUPPORTED,
                support_kind=SupportKind.DIRECT,
                explanation="Synthetic test sentinel only.",
            ),
            method=method,
            executed_at=result_time,
            latency_ms=0,
        )
        event = PostControllerEvent(
            event_id=uuid4(),
            experiment_id=experiment_id,
            pair_id=pair_id,
            arm=arm,
            phase7_run_id=run_id,
            verification_run_ids=(verification_run_id,),
            status="completed",
            verifier_configuration_digest=profile.phase6_configuration_digest,
            started_at=event_started,
            completed_at=event_completed,
            results=(result,),
        )
        events[arm] = event
        if arm == Arm.E7:
            phase7_result = result.model_copy(
                update={
                    "verification_id": uuid4(),
                    "run_id": uuid4(),
                    "executed_at": now - timedelta(seconds=1),
                }
            )
            stored_payload = dict(attempts[arm].stored_handoff)
            phase7_handoff = AGRAAnswerReadyHandoff.model_validate(stored_payload["handoff"])
            stored_payload["handoff"] = phase7_handoff.model_copy(
                update={"verification_results": [phase7_result]}
            ).model_dump(mode="json")
            stored_payload["verification_result_ids"] = [str(phase7_result.verification_id)]
            attempts[arm] = attempts[arm].model_copy(update={"stored_handoff": stored_payload})
        candidates[arm] = (
            SyntheticClaimCandidate(
                claim_key="design_relation",
                text="Ada Lovelace designed the Analytical Engine.",
                evidence_ids=(evidence_id,),
            ),
        )

    phase7_run_ids = {Arm.E6: e6_run, Arm.E7: e7_run}
    effective_settings_digests = {
        Arm.E6: profile.phase6_configuration_digest,
        Arm.E7: profile.phase6_configuration_digest,
    }
    event_chain = build_synthetic_event_chain(events, phase7_run_ids, effective_settings_digests)
    fixture = PairFixture(
        fixture_namespace="synthetic-e6e7-v1",
        storage_kind="disposable-test-only",
        manifest=manifest,
        manifest_digest_anchor=synthetic_json_digest(manifest),
        attempts=attempts,
        events=events,
        event_chain=event_chain,
        event_chain_anchor=event_chain[-1].record_digest,
        settings={Arm.E6: profile, Arm.E7: profile},
        assertion_bindings={
            assertion_id: SyntheticAssertion(
                assertion_id=assertion_id,
                snapshot_revision=snapshot,
                subject="Ada Lovelace",
                predicate="designed",
                object="Analytical Engine",
            )
        },
        claim_candidates=candidates,
    )
    engine, resolver = _sqlite_resolver(
        snapshot, document_id, chunk_id, source_span_id, evidence_id, assertion_id, group_id
    )
    return fixture, resolver, engine


def _with_attempt(fixture, arm, attempt):
    attempts = dict(fixture.attempts)
    attempts[arm] = attempt
    return fixture.model_copy(update={"attempts": attempts})


def _rechain_events(fixture, events):
    phase7_run_ids = {arm: fixture.attempts[arm].run_id for arm in (Arm.E6, Arm.E7)}
    settings_digests = {
        arm: fixture.settings[arm].phase6_configuration_digest for arm in (Arm.E6, Arm.E7)
    }
    records = build_synthetic_event_chain(events, phase7_run_ids, settings_digests)
    return fixture.model_copy(
        update={
            "events": events,
            "event_chain": records,
            "event_chain_anchor": records[-1].record_digest,
        }
    )


def _verify_fixture_chain(fixture, records=None, trusted_terminal_digest=...):
    return verify_synthetic_event_chain(
        fixture.event_chain if records is None else records,
        fixture.events,
        {arm: fixture.attempts[arm].run_id for arm in (Arm.E6, Arm.E7)},
        {arm: fixture.settings[arm].phase6_configuration_digest for arm in (Arm.E6, Arm.E7)},
        expected_experiment_id=fixture.manifest.experiment_id,
        expected_pair_id=fixture.manifest.pair_id,
        trusted_terminal_digest=(
            fixture.event_chain_anchor if trusted_terminal_digest is ... else trusted_terminal_digest
        ),
    )


def _response_case(fixture, arm, scenario):
    """Create an ephemeral static response fixture; no generation service is called."""
    attempt = fixture.attempts[arm]
    settings = fixture.settings[arm]
    answer_id = uuid4()
    planned_claims = []
    if attempt.decision == "ABSTAIN":
        return (
            {
                "answer_id": answer_id,
                "agra_run_id": attempt.run_id,
                "outcome": AnswerOutcome.ABSTAINED,
                "query": "Who designed the Analytical Engine?",
                "snapshot_revision": fixture.manifest.snapshot_revision,
                "grounding": GroundingAssessment(
                    passed=False,
                    required_claim_count=0,
                    supported_claim_count=0,
                    partially_supported_claim_count=0,
                    unsupported_claim_count=0,
                    contradicted_claim_count=0,
                    uncertain_claim_count=0,
                    missing_claim_keys=[],
                    explanation="Synthetic abstention fixture.",
                    configuration_version=settings.configuration_version,
                ).model_dump(mode="json"),
                "citation_assessment": CitationAssessment(
                    passed=False,
                    citation_coverage=0,
                    citation_count=0,
                    verified_count=0,
                    invalid_count=0,
                    irrelevant_count=0,
                    unsupported_count=0,
                    contradicted_count=0,
                    explanation="No citation was generated after abstention.",
                    configuration_version=settings.configuration_version,
                ).model_dump(mode="json"),
                "verifier": _synthetic_claim_verifier(settings).model_dump(mode="json"),
                "generation_configuration_version": settings.configuration_version,
                "verification_configuration_version": settings.configuration_version,
                "agra_mode": attempt.mode.value,
                "phase7_handoff_schema_version": "phase7-answer-ready-v1",
                "created_at": datetime.now(UTC).isoformat(),
                "reason_code": "PHASE7_ABSTAIN",
                "rationale": "Synthetic abstention test; not a user-facing response.",
            },
            planned_claims,
        )

    plan = next(item for item in AGRAExecutionRequest.model_validate(attempt.request).plans if item.plan_id == fixture.manifest.plan_id)
    relation = plan.relations[0]
    entity_map = {item.entity_key: item for item in plan.entities}
    assertion_id = relation.assertion_id
    event = fixture.events[arm]
    result = event.results[0]
    if scenario == "insufficient":
        result = result.model_copy(
            update={
                "assessment": result.assessment.model_copy(
                    update={"classification": VerificationClassification.INSUFFICIENT}
                )
            }
        )
        events = dict(fixture.events)
        events[arm] = event.model_copy(update={"results": (result,)})
        fixture = _rechain_events(fixture, events)
        event = fixture.events[arm]
    eligibility = (
        EvidenceEligibility.INSUFFICIENT
        if scenario == "insufficient"
        else EvidenceEligibility.ELIGIBLE
    )
    reference = attempt.candidate_stream[0]
    phase7_result = None
    if arm == Arm.E7:
        phase7_handoff = AGRAAnswerReadyHandoff.model_validate(
            StoredAnswerHandoff.model_validate(attempt.stored_handoff).handoff
        )
        phase7_result = next(item for item in phase7_handoff.verification_results if item.evidence_id == reference.evidence_id)
    qualification = QualifiedAnswerEvidence(
        evidence_id=reference.evidence_id,
        reference=reference,
        exact_source_text=SOURCE,
        source_group=reference.source_group,
        assertion_id=assertion_id,
        phase7_verification=phase7_result.assessment.classification if phase7_result else None,
        source_status=SourceResolutionStatus.ACTIVE,
        verification_result_id=phase7_result.verification_id if phase7_result else None,
        eligibility=eligibility,
    )
    required_count = 2 if scenario == "partial" else 1
    planned = PlannedAnswerClaim(
        claim_id=uuid4(),
        claim_key="design_relation",
        plan_id=plan.plan_id,
        relation_key=relation.relation_key,
        proposition=AnswerProposition(
            subject=entity_map[relation.subject_key].canonical_name,
            subject_aliases=entity_map[relation.subject_key].aliases,
            predicate=relation.predicate,
            object=entity_map[relation.object_key].canonical_name,
            object_aliases=entity_map[relation.object_key].aliases,
            qualifiers=relation.qualifiers,
        ),
        claim_type=AnswerClaimType.RELATION,
        required_evidence_count=required_count,
        required_source_groups=relation.evidence.required_source_groups,
        minimum_distinct_source_groups=relation.evidence.min_distinct_source_groups,
        related_assertion_ids=[assertion_id],
    )
    planned_claims.append(planned)
    answer_text = "Ada Lovelace designed the Analytical Engine."
    claim_status = {
        "supported": ClaimVerificationStatus.SUPPORTED,
        "unsupported": ClaimVerificationStatus.UNSUPPORTED,
        "partial": ClaimVerificationStatus.PARTIALLY_SUPPORTED,
        "insufficient": ClaimVerificationStatus.UNSUPPORTED,
    }[scenario]
    if scenario == "unsupported":
        answer_text = "Ada Lovelace acquired the Analytical Engine."
    claim_id = planned.claim_id
    citation_ids = []
    verification_ids = []
    citations = []
    claim_verifications = []
    citations_for_claim = []
    if scenario != "insufficient":
        citation_id, claim_verification_id = uuid4(), uuid4()
        citation_ids.append(citation_id)
        verification_ids.append(claim_verification_id)
        citation_outcome = (
            ClaimVerificationStatus.UNSUPPORTED if scenario == "unsupported" else ClaimVerificationStatus.SUPPORTED
        )
        citation_status = CitationStatus.IRRELEVANT if scenario == "unsupported" else CitationStatus.VERIFIED
        citations_for_claim.append(
            ClaimCitation(
                citation_id=citation_id,
                answer_id=answer_id,
                claim_id=claim_id,
                citation_number=1,
                evidence_id=reference.evidence_id,
                reference=reference,
                exact_quote=SOURCE,
                source_status=SourceResolutionStatus.ACTIVE,
                verification_status=citation_status,
                verification_result_id=claim_verification_id,
                verifier=_synthetic_claim_verifier(settings),
            )
        )
        claim_verifications.append(
            ClaimVerificationResult(
                verification_id=claim_verification_id,
                answer_id=answer_id,
                claim_id=claim_id,
                claim_key=planned.claim_key,
                evidence_id=reference.evidence_id,
                outcome=citation_outcome,
                citation_status=citation_status,
                source_status=SourceResolutionStatus.ACTIVE,
                proposition_assessment=(phase7_result.assessment.classification if phase7_result else VerificationClassification.INSUFFICIENT),
                rendered_claim_assessment=(
                    VerificationClassification.SUPPORTED
                    if citation_outcome == ClaimVerificationStatus.SUPPORTED
                    else VerificationClassification.INSUFFICIENT
                ),
                explanation="Synthetic deterministic lexical result.",
                verifier=_synthetic_claim_verifier(settings),
                executed_at=datetime.now(UTC),
            )
        )
        citations = citations_for_claim
    verified_count = sum(item.verification_status == CitationStatus.VERIFIED for item in citations)
    citation_count = len(citations)
    coverage = verified_count / citation_count if citation_count else 0.0
    supported_count = int(claim_status == ClaimVerificationStatus.SUPPORTED)
    partial_count = int(claim_status == ClaimVerificationStatus.PARTIALLY_SUPPORTED)
    unsupported_count = int(claim_status == ClaimVerificationStatus.UNSUPPORTED)
    claim = AnswerClaim(
        claim_id=claim_id,
        claim_key=planned.claim_key,
        plan_id=planned.plan_id,
        relation_key=planned.relation_key,
        claim_type=planned.claim_type,
        proposition=planned.proposition,
        text=answer_text,
        critical=True,
        verification_status=claim_status,
        citation_ids=citation_ids,
        verification_ids=verification_ids,
        excluded_reason=None if claim_status == ClaimVerificationStatus.SUPPORTED else "Synthetic claim withheld by the evidence gate.",
    )
    excluded = [] if claim_status == ClaimVerificationStatus.SUPPORTED else [
        ExcludedClaim(
            claim_id=claim_id,
            claim_key=planned.claim_key,
            text=answer_text,
            reason="Synthetic claim did not satisfy all support requirements.",
            critical=True,
        )
    ]
    response = AnswerResponse(
        answer_id=answer_id,
        agra_run_id=attempt.run_id,
        outcome=AnswerOutcome.ANSWER_RELEASED if scenario == "supported" else AnswerOutcome.ABSTAINED,
        query="Who designed the Analytical Engine?",
        snapshot_revision=fixture.manifest.snapshot_revision,
        answer_text=("SYNTHETIC TEST FIXTURE ONLY: Ada Lovelace designed the Analytical Engine." if scenario == "supported" else None),
        claims=[claim],
        citations=citations,
        evidence_references=[reference],
        evidence_qualifications=[qualification],
        claim_verifications=claim_verifications,
        excluded_claims=excluded,
        grounding=GroundingAssessment(
            passed=supported_count == 1,
            required_claim_count=1,
            supported_claim_count=supported_count,
            partially_supported_claim_count=partial_count,
            unsupported_claim_count=unsupported_count,
            contradicted_claim_count=0,
            uncertain_claim_count=0,
            missing_claim_keys=[] if supported_count else [planned.claim_key],
            explanation="Synthetic response grounding fixture.",
            configuration_version=settings.configuration_version,
        ),
        citation_assessment=CitationAssessment(
            passed=coverage >= settings.citation_coverage_threshold and verified_count > 0,
            citation_coverage=coverage,
            citation_count=citation_count,
            verified_count=verified_count,
            invalid_count=0,
            irrelevant_count=sum(item.verification_status == CitationStatus.IRRELEVANT for item in citations),
            unsupported_count=sum(item.verification_status == CitationStatus.UNSUPPORTED for item in citations),
            contradicted_count=0,
            explanation="Synthetic citation assessment fixture.",
            configuration_version=settings.configuration_version,
        ),
        verifier=_synthetic_claim_verifier(settings),
        generation_configuration_version=settings.configuration_version,
        verification_configuration_version=settings.configuration_version,
        agra_mode=attempt.mode,
        phase7_handoff_schema_version="phase7-answer-ready-v1",
        created_at=datetime.now(UTC),
        reason_code=None if scenario == "supported" else AnswerOutcome.ABSTAINED.value,
        rationale="Static synthetic fixture only; no generation or release occurred.",
    )
    return response.model_dump(mode="json"), planned_claims, fixture


def _synthetic_claim_verifier(settings):
    return VerificationMethodMetadata(
        method_name="synthetic-deterministic-lexical",
        method_version="1",
        configuration_version=settings.configuration_version,
        configuration_digest=settings.claim_verification_configuration_digest,
        score_is_calibrated=False,
    )


def _with_handoff(fixture, arm, mutate):
    attempt = fixture.attempts[arm]
    payload = dict(attempt.stored_handoff)
    handoff = dict(payload["handoff"])
    mutate(handoff)
    payload["handoff"] = handoff
    return _with_attempt(fixture, arm, attempt.model_copy(update={"stored_handoff": payload}))


def _fail(fixture, resolver, gate):
    with pytest.raises(ContractFailure) as exc:
        E6E7SyntheticAdapter(resolver).validate_pair(fixture)
    assert exc.value.gate == gate


def test_all_ten_gates_pass_on_isolated_synthetic_pair():
    fixture, resolver, engine = _make_pair()
    try:
        report = E6E7SyntheticAdapter(resolver).validate_pair(fixture)
    finally:
        engine.dispose()

    assert set(report.gates) == set(Gate)
    assert all(item.status == "passed" for item in report.gates.values())
    assert report.arms[Arm.E6].phase7_source_verification_status == AGRASourceVerificationMode.DISABLED_ABLATION
    assert report.arms[Arm.E7].phase7_source_verification_status == AGRASourceVerificationMode.ENABLED
    assert report.arms[Arm.E6].answer_release_eligibility == "eligible"
    assert report.arms[Arm.E6].answer_response is None
    assert report.arms[Arm.E6].answer_text is None
    assert report.answer_release_path_used is False
    assert report.overall_gate_equivalence == "not_demonstrated"


def test_gate_1_rejects_incomplete_phase7_witness_and_plan():
    fixture, resolver, engine = _make_pair()
    try:
        corrupted = _with_handoff(
            fixture,
            Arm.E6,
            lambda handoff: handoff["witness"].update(complete=False),
        )
        _fail(corrupted, resolver, Gate.HANDOFF_PLAN)
    finally:
        engine.dispose()


def test_gate_2_rejects_canonical_source_alias_mismatch():
    fixture, resolver, engine = _make_pair()
    try:
        def corrupt(handoff):
            bad_span_id = str(uuid4())
            for collection in ("qualifying_evidence", "citation_references"):
                handoff[collection][0]["source_span_id"] = bad_span_id

        _fail(_with_handoff(fixture, Arm.E6, corrupt), resolver, Gate.SOURCE)
    finally:
        engine.dispose()


def test_gate_3_rejects_unbound_relation_evidence():
    fixture, resolver, engine = _make_pair()
    try:
        def corrupt(handoff):
            for collection in ("qualifying_evidence", "citation_references"):
                handoff[collection][0]["evidence_id"] = None

        _fail(_with_handoff(fixture, Arm.E6, corrupt), resolver, Gate.EVIDENCE)
    finally:
        engine.dispose()


def test_gate_4_rejects_insufficient_post_controller_verification():
    fixture, resolver, engine = _make_pair()
    try:
        event = fixture.events[Arm.E6]
        result = event.results[0].model_copy(
            update={
                "assessment": event.results[0].assessment.model_copy(
                    update={"classification": VerificationClassification.INSUFFICIENT}
                )
            }
        )
        changed_event = event.model_copy(update={"results": (result,)})
        events = dict(fixture.events)
        events[Arm.E6] = changed_event
        _fail(_rechain_events(fixture, events), resolver, Gate.PHASE6)
    finally:
        engine.dispose()


def test_gate_5_rejects_claim_with_unverified_citation_text():
    fixture, resolver, engine = _make_pair()
    try:
        candidates = dict(fixture.claim_candidates)
        candidates[Arm.E6] = (
            SyntheticClaimCandidate(
                claim_key="design_relation",
                text="Ada Lovelace employed at the Analytical Engine.",
                evidence_ids=fixture.claim_candidates[Arm.E6][0].evidence_ids,
            ),
        )
        _fail(fixture.model_copy(update={"claim_candidates": candidates}), resolver, Gate.CLAIMS)
    finally:
        engine.dispose()


def test_gate_6_preserves_abstention_without_post_verification_or_answer():
    fixture, resolver, engine = _make_pair(abstain_e6=True)
    try:
        report = E6E7SyntheticAdapter(resolver).validate_pair(fixture)
    finally:
        engine.dispose()
    assert report.gates[Gate.ABSTENTION].status == "passed"
    assert report.arms[Arm.E6].abstained is True
    assert report.arms[Arm.E6].post_controller_event_id is None
    assert report.arms[Arm.E6].answer_release_eligibility == "abstained"
    assert report.arms[Arm.E6].answer_text is None


def test_gate_6_rejects_phase6_event_attached_to_abstention():
    fixture, resolver, engine = _make_pair(abstain_e6=True)
    try:
        e7_event = fixture.events[Arm.E7]
        verification_run_id = uuid4()
        result = e7_event.results[0].model_copy(
            update={"run_id": verification_run_id, "verification_id": uuid4()}
        )
        e6_event = e7_event.model_copy(
            update={
                "event_id": uuid4(),
                "arm": Arm.E6,
                "phase7_run_id": fixture.attempts[Arm.E6].run_id,
                "verification_run_ids": (verification_run_id,),
                "results": (result,),
            }
        )
        events = dict(fixture.events)
        events[Arm.E6] = e6_event
        changed_fixture = _rechain_events(fixture, events)
        assert _verify_fixture_chain(changed_fixture)
        _fail(changed_fixture, resolver, Gate.PHASE6)
    finally:
        engine.dispose()


def test_gate_7_release_eligibility_fails_closed_but_never_emits_response():
    assert compute_answer_release_eligibility(
        phase7_decision="ANSWER",
        handoff_valid=True,
        post_controller_verification_complete=True,
        canonical_sources_valid=True,
        claims_and_citations_valid=True,
        settings_match=True,
    ) == "eligible"
    assert compute_answer_release_eligibility(
        phase7_decision="ANSWER",
        handoff_valid=True,
        post_controller_verification_complete=True,
        canonical_sources_valid=True,
        claims_and_citations_valid=False,
        settings_match=True,
    ) == "ineligible"


def test_gate_8_rejects_cross_arm_run_binding():
    fixture, resolver, engine = _make_pair()
    try:
        e6 = fixture.attempts[Arm.E6]
        e7 = fixture.attempts[Arm.E7]
        _fail(_with_attempt(fixture, Arm.E6, e6.model_copy(update={"run_id": e7.run_id})), resolver, Gate.IDENTITY)
    finally:
        engine.dispose()


def test_gate_9_canonical_json_profile_is_stable_and_unicode_safe():
    left = {"z": "café—東京", "a": 1}
    right = {"a": 1, "z": "café—東京"}
    encoded = canonical_synthetic_json_bytes(left)
    assert encoded == canonical_synthetic_json_bytes(right)
    assert encoded == '{"a":1,"z":"café—東京"}'.encode("utf-8")
    assert not encoded.startswith(b"\xef\xbb\xbf")


def test_gate_9_canonical_jsonl_round_trip_and_separate_test_checkpoint(tmp_path):
    fixture, resolver, engine = _make_pair()
    try:
        chain_path = tmp_path / "events.jsonl"
        anchor_path = tmp_path / "terminal.sha256"
        terminal = write_synthetic_event_chain(chain_path, fixture.event_chain)
        write_synthetic_chain_anchor(anchor_path, terminal)
        loaded = read_synthetic_event_chain(chain_path)
        assert loaded == fixture.event_chain
        assert verify_synthetic_chain_anchor(anchor_path, terminal)
        assert _verify_fixture_chain(fixture, loaded, terminal)
    finally:
        engine.dispose()


def test_gate_9_detects_record_modification(tmp_path):
    fixture, resolver, engine = _make_pair()
    try:
        record = fixture.event_chain[0]
        altered_result = record.verification_result.model_copy(
            update={"exact_source_text": "Modified synthetic text."}
        )
        altered = record.model_copy(update={"verification_result": altered_result})
        changed = (altered, *fixture.event_chain[1:])
        assert not _verify_fixture_chain(fixture, changed)
        path = tmp_path / "events.jsonl"
        write_synthetic_event_chain(path, changed)
        assert read_synthetic_event_chain(path) == changed
        assert not _verify_fixture_chain(fixture, read_synthetic_event_chain(path))
    finally:
        engine.dispose()


def test_gate_9_detects_deletion(tmp_path):
    fixture, resolver, engine = _make_pair()
    try:
        path = tmp_path / "events.jsonl"
        write_synthetic_event_chain(path, fixture.event_chain)
        lines = path.read_bytes().splitlines()
        path.write_bytes(b"\n".join(lines[:-1]) + b"\n")
        truncated = read_synthetic_event_chain(path)
        assert truncated is not None
        assert not _verify_fixture_chain(fixture, truncated)
    finally:
        engine.dispose()


def test_gate_9_detects_reordering(tmp_path):
    fixture, resolver, engine = _make_pair()
    try:
        assert len(fixture.event_chain) == 2
        path = tmp_path / "events.jsonl"
        write_synthetic_event_chain(path, fixture.event_chain)
        path.write_bytes(b"\n".join(reversed(path.read_bytes().splitlines())) + b"\n")
        reordered = read_synthetic_event_chain(path)
        assert reordered is not None
        assert not _verify_fixture_chain(fixture, reordered)
    finally:
        engine.dispose()


def test_gate_9_detects_duplication(tmp_path):
    fixture, resolver, engine = _make_pair()
    try:
        path = tmp_path / "events.jsonl"
        write_synthetic_event_chain(path, fixture.event_chain)
        lines = path.read_bytes().splitlines()
        path.write_bytes(b"\n".join((lines[0], *lines)) + b"\n")
        duplicated = read_synthetic_event_chain(path)
        assert duplicated is not None
        assert not _verify_fixture_chain(fixture, duplicated)
    finally:
        engine.dispose()


def test_gate_9_detects_cross_arm_substitution():
    fixture, resolver, engine = _make_pair()
    try:
        first, second = fixture.event_chain
        substituted = first.model_copy(update={"arm": Arm.E7})
        assert not _verify_fixture_chain(fixture, (substituted, second))
    finally:
        engine.dispose()


def test_gate_9_hash_chain_detects_event_edit_without_resealing_next_link():
    fixture, resolver, engine = _make_pair()
    try:
        first, second = fixture.event_chain
        altered_result = first.verification_result.model_copy(
            update={"exact_source_text": "Rewritten event result."}
        )
        altered_first = first.model_copy(update={"verification_result": altered_result})
        assert not _verify_fixture_chain(fixture, (altered_first, second), None)
    finally:
        engine.dispose()


def test_gate_9_rewriting_event_and_adjacent_digest_requires_trusted_anchor():
    """Rehashing the event and next link defeats an unanchored chain, not the old checkpoint."""
    fixture, resolver, engine = _make_pair()
    try:
        original_anchor = fixture.event_chain_anchor
        event = fixture.events[Arm.E6]
        original_result = event.results[0]
        altered_result = original_result.model_copy(
            update={"exact_source_text": "Actor rewrote event and adjacent chain digest."}
        )
        altered_event = event.model_copy(update={"results": (altered_result,)})
        changed_events = dict(fixture.events)
        changed_events[Arm.E6] = altered_event
        rewritten_chain = build_synthetic_event_chain(
            changed_events,
            {arm: fixture.attempts[arm].run_id for arm in (Arm.E6, Arm.E7)},
            {arm: fixture.settings[arm].phase6_configuration_digest for arm in (Arm.E6, Arm.E7)},
        )
        assert rewritten_chain[0].record_digest != fixture.event_chain[0].record_digest
        assert rewritten_chain[1].previous_event_digest == rewritten_chain[0].record_digest
        assert rewritten_chain[1].record_digest != fixture.event_chain[1].record_digest
        assert verify_synthetic_event_chain(
            rewritten_chain,
            changed_events,
            {arm: fixture.attempts[arm].run_id for arm in (Arm.E6, Arm.E7)},
            {arm: fixture.settings[arm].phase6_configuration_digest for arm in (Arm.E6, Arm.E7)},
            expected_experiment_id=fixture.manifest.experiment_id,
            expected_pair_id=fixture.manifest.pair_id,
        )
        assert not verify_synthetic_event_chain(
            rewritten_chain,
            changed_events,
            {arm: fixture.attempts[arm].run_id for arm in (Arm.E6, Arm.E7)},
            {arm: fixture.settings[arm].phase6_configuration_digest for arm in (Arm.E6, Arm.E7)},
            expected_experiment_id=fixture.manifest.experiment_id,
            expected_pair_id=fixture.manifest.pair_id,
            trusted_terminal_digest=original_anchor,
        )
        # If the same actor can replace both data and checkpoint, the check no longer protects it.
        assert verify_synthetic_event_chain(
            rewritten_chain,
            changed_events,
            {arm: fixture.attempts[arm].run_id for arm in (Arm.E6, Arm.E7)},
            {arm: fixture.settings[arm].phase6_configuration_digest for arm in (Arm.E6, Arm.E7)},
            expected_experiment_id=fixture.manifest.experiment_id,
            expected_pair_id=fixture.manifest.pair_id,
            trusted_terminal_digest=rewritten_chain[-1].record_digest,
        )
    finally:
        engine.dispose()


def test_gate_10_rejects_different_frozen_settings():
    fixture, resolver, engine = _make_pair()
    try:
        settings = dict(fixture.settings)
        settings[Arm.E7] = settings[Arm.E7].model_copy(
            update={"citation_coverage_threshold": 0.9}
        )
        _fail(fixture.model_copy(update={"settings": settings}), resolver, Gate.SETTINGS)
    finally:
        engine.dispose()


@pytest.mark.parametrize("arm", [Arm.E6, Arm.E7])
def test_response_conformance_supported_case_is_ephemeral_and_identity_bound(arm):
    fixture, resolver, engine = _make_pair()
    try:
        payload, planned, fixture = _response_case(fixture, arm, "supported")
        result = E6E7SyntheticAdapter(resolver).validate_response_fixture(payload, fixture, arm, planned)
        assert isinstance(result, SyntheticResponseConformance)
        assert result.response_schema_valid
        assert result.evidence_provenance_valid
        assert result.claim_set_complete
        assert result.citation_bindings_complete
        assert result.citation_threshold_valid
        assert result.grounding_counts_valid
        assert result.phase8_release_eligible
        assert result.answer_response is None
        assert result.answer_text is None
        assert result.answer_release_path_used is False
        if arm == Arm.E6:
            assert result.phase7_source_verification_status == AGRASourceVerificationMode.DISABLED_ABLATION
    finally:
        engine.dispose()


@pytest.mark.parametrize(
    ("scenario", "expected_status"),
    [
        ("unsupported", ClaimVerificationStatus.UNSUPPORTED),
        ("partial", ClaimVerificationStatus.PARTIALLY_SUPPORTED),
        ("insufficient", ClaimVerificationStatus.UNSUPPORTED),
    ],
)
def test_response_conformance_nonrelease_claim_cases(scenario, expected_status):
    fixture, resolver, engine = _make_pair()
    try:
        payload, planned, fixture = _response_case(fixture, Arm.E6, scenario)
        assessment = E6E7SyntheticAdapter(resolver).validate_response_fixture(
            payload, fixture, Arm.E6, planned
        )
        assert assessment.synthetic_outcome == AnswerOutcome.ABSTAINED.value
        assert assessment.phase8_release_eligible is False
        assert assessment.answer_response is None
        parsed = AnswerResponse.model_validate(payload)
        assert parsed.claims[0].verification_status == expected_status
        assert parsed.answer_text is None
    finally:
        engine.dispose()


def test_response_conformance_abstention_has_no_response_payload_or_generation():
    fixture, resolver, engine = _make_pair(abstain_e6=True)
    try:
        payload, planned = _response_case(fixture, Arm.E6, "abstention")
        assessment = E6E7SyntheticAdapter(resolver).validate_response_fixture(
            payload, fixture, Arm.E6, planned
        )
        assert assessment.synthetic_outcome == AnswerOutcome.ABSTAINED.value
        assert assessment.abstention_semantics_valid
        assert assessment.phase8_release_eligible is False
        assert assessment.post_controller_event_id is None
        assert assessment.answer_response is None
    finally:
        engine.dispose()


def test_response_conformance_fails_closed_when_post_verification_is_missing():
    fixture, resolver, engine = _make_pair()
    try:
        payload, planned, fixture = _response_case(fixture, Arm.E6, "supported")
        events = dict(fixture.events)
        events[Arm.E6] = None
        broken = fixture.model_copy(update={"events": events})
        with pytest.raises(ContractFailure) as exc:
            E6E7SyntheticAdapter(resolver).validate_response_fixture(payload, broken, Arm.E6, planned)
        assert exc.value.gate == Gate.PHASE6
    finally:
        engine.dispose()


def test_response_conformance_fails_closed_when_citation_is_missing():
    fixture, resolver, engine = _make_pair()
    try:
        payload, planned, fixture = _response_case(fixture, Arm.E6, "supported")
        payload["citations"] = []
        with pytest.raises(ContractFailure) as exc:
            E6E7SyntheticAdapter(resolver).validate_response_fixture(payload, fixture, Arm.E6, planned)
        assert exc.value.gate == Gate.RELEASE
    finally:
        engine.dispose()


def test_response_conformance_fails_closed_when_quote_does_not_resolve_exactly():
    fixture, resolver, engine = _make_pair()
    try:
        payload, planned, fixture = _response_case(fixture, Arm.E6, "supported")
        payload["evidence_qualifications"][0]["exact_source_text"] = "Altered synthetic quote."
        with pytest.raises(ContractFailure) as exc:
            E6E7SyntheticAdapter(resolver).validate_response_fixture(payload, fixture, Arm.E6, planned)
        assert exc.value.gate == Gate.SOURCE
    finally:
        engine.dispose()


def test_response_conformance_recomputes_citation_threshold_and_counts():
    fixture, resolver, engine = _make_pair()
    try:
        payload, planned, fixture = _response_case(fixture, Arm.E6, "supported")
        payload["citation_assessment"]["citation_coverage"] = 0.5
        with pytest.raises(ContractFailure) as exc:
            E6E7SyntheticAdapter(resolver).validate_response_fixture(payload, fixture, Arm.E6, planned)
        assert exc.value.gate == Gate.CLAIMS
    finally:
        engine.dispose()


def test_response_schema_rejects_non_supported_critical_release_fixture():
    fixture, resolver, engine = _make_pair()
    try:
        payload, planned, fixture = _response_case(fixture, Arm.E6, "unsupported")
        payload["outcome"] = AnswerOutcome.ANSWER_RELEASED.value
        payload["answer_text"] = "SYNTHETIC TEST FIXTURE ONLY: unsafe release candidate."
        with pytest.raises(ContractFailure) as exc:
            E6E7SyntheticAdapter(resolver).validate_response_fixture(payload, fixture, Arm.E6, planned)
        assert exc.value.gate == Gate.RELEASE
    finally:
        engine.dispose()
