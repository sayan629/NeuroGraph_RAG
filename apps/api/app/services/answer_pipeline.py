"""Phase 8 handoff, evidence, claim, and citation gates."""

import hashlib
import unicodedata
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import Engine, and_, select

from app.core.answer_config import AnswerSettings
from app.db.agra_store import AGRAStore
from app.db.verification_store import VerificationStore
from app.models.documents import chunks, documents, revisions, snapshots
from app.schemas.agra import (
    AGRACompleteWitnessAssessment,
    AGRAControllerMode,
    AGRAEvidenceReference,
    AGRAQueryPlan,
)
from app.schemas.answers import (
    AnswerClaimType,
    AnswerProposition,
    CitationStatus,
    ClaimVerificationStatus,
    EvidenceEligibility,
    PlannedAnswerClaim,
    QualifiedAnswerEvidence,
    StoredAnswerHandoff,
)
from app.schemas.verification import (
    SourceResolutionStatus,
    SourceSpanReference,
    VerificationClassification,
    VerificationMethodMetadata,
)
from app.services.documents import digest, mapped_normalization, stable_id
from app.services.evidence_verification import DeterministicLexicalVerifier, RelationClaim
from app.services.source_resolution import CanonicalSourceResolver


class InvalidAnswerHandoff(ValueError):
    pass


@dataclass(frozen=True)
class CanonicalAnswerSource:
    exact_text: str
    source_group: UUID
    status: SourceResolutionStatus


@dataclass(frozen=True)
class ValidatedAnswerInput:
    stored: StoredAnswerHandoff
    plan: AGRAQueryPlan
    claims: list[PlannedAnswerClaim]
    evidence: list[QualifiedAnswerEvidence]
    witness: AGRACompleteWitnessAssessment


class AnswerSourceResolver:
    """Resolve both graph and generic Phase 4 spans against immutable source rows."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.graph = CanonicalSourceResolver(engine)

    def resolve(
        self, reference: AGRAEvidenceReference, expected_text: str | None = None
    ) -> CanonicalAnswerSource:
        if reference.evidence_id is not None:
            if reference.assertion_id is None:
                raise InvalidAnswerHandoff("Graph evidence is missing its assertion ID")
            source = self.graph.resolve(
                reference.assertion_id,
                SourceSpanReference(
                    evidence_id=reference.evidence_id,
                    snapshot_revision=reference.snapshot_revision,
                    document_id=reference.document_id,
                    chunk_id=reference.chunk_id,
                    source_span_id=reference.source_span_id,
                    start_char=reference.start_char,
                    end_char=reference.end_char,
                    original_start_offset=reference.original_start_offset,
                    original_end_offset=reference.original_end_offset,
                    expected_exact_text=expected_text,
                ),
            )
            return CanonicalAnswerSource(
                source.exact_source_text, source.source_group, source.source_status
            )

        expected_alias = stable_id(
            "span",
            reference.snapshot_revision,
            reference.document_id,
            reference.chunk_id,
            reference.start_char,
            reference.end_char,
        )
        if expected_alias != reference.source_span_id:
            raise InvalidAnswerHandoff("Generic source span ID does not match canonical tuple")
        stmt = (
            select(
                chunks.c.text,
                chunks.c.text_sha256,
                chunks.c.document_start,
                chunks.c.document_end,
                chunks.c.codepoint_length,
                revisions.c.normalized_text,
                revisions.c.original_text,
                revisions.c.source_group,
                snapshots.c.published_at,
                documents.c.withdrawn_at,
            )
            .join(
                revisions,
                and_(
                    revisions.c.snapshot_revision == chunks.c.snapshot_revision,
                    revisions.c.document_id == chunks.c.document_id,
                ),
            )
            .join(documents, documents.c.document_id == revisions.c.document_id)
            .join(snapshots, snapshots.c.snapshot_revision == revisions.c.snapshot_revision)
            .where(
                chunks.c.snapshot_revision == reference.snapshot_revision,
                chunks.c.document_id == reference.document_id,
                chunks.c.chunk_id == reference.chunk_id,
            )
        )
        with self.engine.connect() as conn:
            row = conn.execute(stmt).mappings().one_or_none()
        if row is None or row["published_at"] is None:
            raise InvalidAnswerHandoff("Canonical source chunk or published snapshot is missing")
        chunk = row["text"]
        start, end = reference.start_char, reference.end_char
        absolute_start = row["document_start"] + start
        absolute_end = row["document_start"] + end
        normalized, mapping = mapped_normalization(row["original_text"])
        if (
            len(chunk) != row["codepoint_length"]
            or digest(chunk) != row["text_sha256"]
            or row["document_end"] - row["document_start"] != len(chunk)
            or row["normalized_text"] != normalized
            or normalized[row["document_start"] : row["document_end"]] != chunk
            or not 0 <= start < end <= len(chunk)
            or not 0 <= absolute_start < absolute_end <= len(mapping)
        ):
            raise InvalidAnswerHandoff("Canonical chunk integrity or offsets are invalid")
        original_start, original_end = mapping[absolute_start][0], mapping[absolute_end - 1][1]
        exact = row["original_text"][original_start:original_end]
        if (
            original_start != reference.original_start_offset
            or original_end != reference.original_end_offset
            or (expected_text is not None and exact != expected_text)
        ):
            raise InvalidAnswerHandoff("Source span does not match canonical original text")
        status = (
            SourceResolutionStatus.WITHDRAWN
            if row["withdrawn_at"]
            else SourceResolutionStatus.ACTIVE
        )
        return CanonicalAnswerSource(exact, row["source_group"], status)


class AnswerHandoffValidator:
    def __init__(
        self, agra: AGRAStore, verification: VerificationStore, resolver: AnswerSourceResolver
    ):
        self.agra = agra
        self.verification = verification
        self.resolver = resolver

    def validate(self, run_id: UUID, settings: AnswerSettings) -> ValidatedAnswerInput:
        summary = self.agra.summary(run_id)
        request = self.agra.replay_request(run_id)
        payload = self.agra.answer_handoff(run_id)
        if summary.decision.value != "ANSWER":
            raise InvalidAnswerHandoff("Phase 7 explicitly abstained")
        if payload is None:
            raise InvalidAnswerHandoff("This Phase 7 run has no persisted answer-ready handoff")
        stored = StoredAnswerHandoff.model_validate(payload)
        if (
            stored.schema_version != "phase7-answer-ready-v1"
            or stored.run_id != run_id
            or stored.query_id != summary.query_id
            or stored.snapshot_revision != summary.snapshot_revision
            or stored.query != request.query
            or stored.mode != summary.mode
            or stored.decision != "ANSWER"
            or stored.decision_stage != "answer_ready"
        ):
            raise InvalidAnswerHandoff("Phase 7 handoff identity or schema is inconsistent")
        if (
            stored.mode == AGRAControllerMode.WITHOUT_SOURCE_VERIFICATION
            and not settings.allow_ablation_handoff
        ):
            raise InvalidAnswerHandoff("Source-verification ablation handoffs are not releasable")
        handoff = stored.handoff
        if (
            handoff.get("generated_answer") is not None
            or handoff.get("phase8_required") is not True
        ):
            raise InvalidAnswerHandoff("Phase 7 handoff is not an answer-ready handoff")
        if (
            handoff.get("decision") != "ANSWER"
            or handoff.get("decision_stage") != "answer_ready"
            or handoff.get("mode") != stored.mode.value
        ):
            raise InvalidAnswerHandoff("Embedded handoff decision or mode is inconsistent")
        if handoff.get("source_verification_status") != "enabled":
            raise InvalidAnswerHandoff("Phase 7 handoff did not complete source verification")
        sufficiency = handoff.get("sufficiency") or {}
        if not sufficiency.get("complete_witness_passed"):
            raise InvalidAnswerHandoff("Phase 7 evidence sufficiency gate did not pass")
        witness = AGRACompleteWitnessAssessment.model_validate(handoff.get("witness"))
        if not witness.complete or not witness.plan_complete:
            raise InvalidAnswerHandoff("Complete-witness gate is not satisfied")
        if not witness.plan_id:
            raise InvalidAnswerHandoff("No externally validated query-to-hop plan is attached")
        plan = next((item for item in request.plans if item.plan_id == witness.plan_id), None)
        if plan is None or not plan.complete or plan.snapshot_revision != stored.snapshot_revision:
            raise InvalidAnswerHandoff("The witness plan is absent, incomplete, or cross-snapshot")
        if {item.relation_key for item in witness.obligations if item.complete} != {
            item.relation_key for item in plan.relations
        }:
            raise InvalidAnswerHandoff("Complete witness does not cover every plan relation")
        if witness.missing_obligation_keys or witness.unresolved_material_contradiction:
            raise InvalidAnswerHandoff("Witness contains unresolved requirements or contradiction")
        self._validate_plan_bindings(plan, witness)
        refs = [
            AGRAEvidenceReference.model_validate(item)
            for item in handoff.get("qualifying_evidence", [])
        ]
        citation_refs = [
            AGRAEvidenceReference.model_validate(item)
            for item in handoff.get("citation_references", [])
        ]
        if not refs or not citation_refs:
            raise InvalidAnswerHandoff("Answer-ready handoff has no canonical evidence references")
        if len({self._ref_key(item) for item in refs}) != len(refs):
            raise InvalidAnswerHandoff("Qualifying evidence contains duplicate canonical spans")
        if {self._ref_key(item) for item in refs} != {
            self._ref_key(item) for item in citation_refs
        }:
            raise InvalidAnswerHandoff("Citation references differ from qualifying evidence")
        result_map = {}
        for stored_verification_id in stored.verification_result_ids:
            result = self.verification.result(stored_verification_id)
            if result is not None:
                result_map[(result.assertion_id, result.evidence_id)] = result
        planned_assertions = {
            assertion_id
            for obligation in witness.obligations
            for assertion_id in obligation.relation_assertion_ids
        }
        refs_by_key = {self._ref_key(item): item for item in refs}
        for result in result_map.values():
            if result.assertion_id not in planned_assertions:
                continue
            canonical_reference = self.verification.reference(
                result.assertion_id, result.evidence_id
            )
            if canonical_reference is None:
                raise InvalidAnswerHandoff(
                    "A verification result references missing graph evidence"
                )
            span, source_group = canonical_reference
            additional_ref = AGRAEvidenceReference(
                snapshot_revision=span.snapshot_revision,
                document_id=span.document_id,
                chunk_id=span.chunk_id,
                source_span_id=span.source_span_id,
                start_char=span.start_char,
                end_char=span.end_char,
                original_start_offset=span.original_start_offset,
                original_end_offset=span.original_end_offset,
                evidence_id=result.evidence_id,
                assertion_id=result.assertion_id,
                source_group=source_group,
            )
            refs_by_key.setdefault(self._ref_key(additional_ref), additional_ref)
        refs = list(refs_by_key.values())
        evidence = []
        for ref in refs:
            if ref.snapshot_revision != stored.snapshot_revision:
                raise InvalidAnswerHandoff("Evidence crosses the answer snapshot")
            source = self.resolver.resolve(ref)
            result = (
                result_map.get((ref.assertion_id, ref.evidence_id))
                if ref.assertion_id and ref.evidence_id
                else None
            )
            if settings.require_verified_phase7_handoff and result is None:
                raise InvalidAnswerHandoff(
                    "Qualifying evidence has no persisted Phase 6 verification result"
                )
            if result is not None and (
                result.snapshot_revision != ref.snapshot_revision
                or result.document_id != ref.document_id
                or result.chunk_id != ref.chunk_id
                or result.source_span_id != ref.source_span_id
                or result.start_char != ref.start_char
                or result.end_char != ref.end_char
                or result.original_start_offset != ref.original_start_offset
                or result.original_end_offset != ref.original_end_offset
                or result.exact_source_text != source.exact_text
                or result.source_status != source.status
            ):
                raise InvalidAnswerHandoff(
                    "Phase 6 verification result does not match the canonical source tuple"
                )
            classification = result.assessment.classification if result else None
            eligibility = EvidenceEligibility.ELIGIBLE
            reason = None
            if source.status != SourceResolutionStatus.ACTIVE:
                eligibility, reason = EvidenceEligibility.SOURCE_UNAVAILABLE, "Source is withdrawn"
            elif classification == VerificationClassification.CONTRADICTED:
                eligibility, reason = (
                    EvidenceEligibility.CONTRADICTORY,
                    "Phase 6 classified source as contradicted",
                )
            elif classification in {
                VerificationClassification.UNCERTAIN,
                VerificationClassification.MIXED,
            }:
                eligibility, reason = (
                    EvidenceEligibility.UNCERTAIN,
                    "Phase 6 verification is uncertain or mixed",
                )
            elif classification != VerificationClassification.SUPPORTED:
                eligibility, reason = (
                    EvidenceEligibility.INSUFFICIENT,
                    "Phase 6 did not classify source as supported",
                )
            verification_result_id = result.verification_id if result else None
            evidence.append(
                QualifiedAnswerEvidence(
                    evidence_id=ref.evidence_id or stable_id("answer-evidence", ref.source_span_id),
                    reference=ref,
                    exact_source_text=source.exact_text,
                    source_group=ref.source_group or source.source_group,
                    retrieval_channel=ref.retrieval_channel.value
                    if ref.retrieval_channel
                    else None,
                    retrieval_score=ref.retrieval_score,
                    assertion_id=ref.assertion_id,
                    phase7_verification=classification,
                    source_status=source.status,
                    verification_result_id=verification_result_id,
                    contradiction_detected=eligibility == EvidenceEligibility.CONTRADICTORY,
                    uncertainty_present=eligibility == EvidenceEligibility.UNCERTAIN,
                    eligibility=eligibility,
                    exclusion_reason=reason,
                )
            )
        if len(evidence) > settings.max_evidence_total:
            raise InvalidAnswerHandoff("Evidence exceeds the configured Phase 8 item bound")
        if any(len(item.exact_source_text) > settings.max_source_characters for item in evidence):
            raise InvalidAnswerHandoff("A canonical source span exceeds the configured size bound")
        if (
            sum(len(item.exact_source_text) for item in evidence)
            > settings.max_total_source_characters
        ):
            raise InvalidAnswerHandoff(
                "Canonical source text exceeds the configured total size bound"
            )
        claims = self._plan_claims(plan, witness, evidence)
        if not claims:
            raise InvalidAnswerHandoff("The answer plan has no verifiable required claims")
        return ValidatedAnswerInput(stored, plan, claims, evidence, witness)

    def _validate_plan_bindings(self, plan, witness) -> None:
        entities = {item.entity_key: item for item in plan.entities}
        for relation in plan.relations:
            obligation = next(
                item for item in witness.obligations if item.relation_key == relation.relation_key
            )
            assertion_ids = set(obligation.relation_assertion_ids)
            if relation.assertion_id is not None and relation.assertion_id not in assertion_ids:
                raise InvalidAnswerHandoff(
                    f"Plan assertion binding for {relation.relation_key} is absent from its witness"
                )
            if not assertion_ids:
                raise InvalidAnswerHandoff(
                    f"Plan relation {relation.relation_key} has no assertion binding"
                )
            subject = entities[relation.subject_key]
            obj = entities[relation.object_key]
            for assertion_id in assertion_ids:
                assertion = self.verification.assertion(assertion_id)
                if assertion is None or assertion["snapshot_revision"] != plan.snapshot_revision:
                    raise InvalidAnswerHandoff("Witness assertion is absent or cross-snapshot")
                if assertion["predicate"].casefold() != relation.predicate.casefold():
                    raise InvalidAnswerHandoff("Witness assertion predicate differs from the plan")
                if assertion["subject"].casefold() not in {
                    subject.canonical_name.casefold(),
                    *(alias.casefold() for alias in subject.aliases),
                }:
                    raise InvalidAnswerHandoff("Witness assertion subject differs from the plan")
                if assertion["object_name"].casefold() not in {
                    obj.canonical_name.casefold(),
                    *(alias.casefold() for alias in obj.aliases),
                }:
                    raise InvalidAnswerHandoff("Witness assertion object differs from the plan")
                stored_qualifiers = assertion.get("qualifiers") or {}
                if any(
                    stored_qualifiers.get(key) != value
                    for key, value in relation.qualifiers.items()
                ):
                    raise InvalidAnswerHandoff("Witness assertion qualifiers differ from the plan")

    @staticmethod
    def _ref_key(ref):
        return (
            ref.snapshot_revision,
            ref.document_id,
            ref.chunk_id,
            ref.source_span_id,
            ref.start_char,
            ref.end_char,
        )

    @staticmethod
    def _plan_claims(plan, witness, evidence) -> list[PlannedAnswerClaim]:
        entities = {item.entity_key: item for item in plan.entities}
        claims = []
        for relation in plan.relations:
            subject, obj = entities[relation.subject_key], entities[relation.object_key]
            obligation = next(
                (
                    item
                    for item in witness.obligations
                    if item.relation_key == relation.relation_key
                ),
                None,
            )
            if obligation is None or not obligation.complete:
                raise InvalidAnswerHandoff(
                    f"Plan relation {relation.relation_key} lacks a complete witness"
                )
            assertion_ids = set(obligation.relation_assertion_ids)
            if relation.assertion_id:
                assertion_ids.add(relation.assertion_id)
            if not assertion_ids:
                raise InvalidAnswerHandoff(
                    f"Plan relation {relation.relation_key} has no verified assertion binding"
                )
            candidate_ids = [
                item.evidence_id
                for item in evidence
                if item.assertion_id in assertion_ids
                and item.eligibility == EvidenceEligibility.ELIGIBLE
            ]
            groups = {item.source_group for item in evidence if item.evidence_id in candidate_ids}
            required_count = relation.evidence.min_supporting_passages
            min_groups = relation.evidence.min_distinct_source_groups
            if (
                len(candidate_ids) < required_count
                or len(groups) < min_groups
                or not set(relation.evidence.required_source_groups).issubset(groups)
            ):
                raise InvalidAnswerHandoff(
                    f"Plan relation {relation.relation_key} has insufficient qualifying evidence"
                )
            claims.append(
                PlannedAnswerClaim(
                    claim_id=stable_id("phase8-claim", plan.plan_id, relation.relation_key),
                    claim_key=relation.relation_key,
                    plan_id=plan.plan_id,
                    relation_key=relation.relation_key,
                    proposition=AnswerProposition(
                        subject=subject.canonical_name,
                        subject_aliases=subject.aliases,
                        predicate=relation.predicate,
                        object=obj.canonical_name,
                        object_aliases=obj.aliases,
                        qualifiers=relation.qualifiers,
                    ),
                    claim_type=AnswerClaimType.RELATION,
                    required_evidence_count=required_count,
                    required_source_groups=relation.evidence.required_source_groups,
                    minimum_distinct_source_groups=min_groups,
                    related_assertion_ids=sorted(assertion_ids, key=str),
                )
            )
        return claims


def lexical_verify_claim(
    planned: PlannedAnswerClaim,
    generated_text: str,
    evidence: QualifiedAnswerEvidence,
    verifier: DeterministicLexicalVerifier,
) -> tuple[ClaimVerificationStatus, CitationStatus, str]:
    if evidence.eligibility != EvidenceEligibility.ELIGIBLE or evidence.assertion_id is None:
        return (
            ClaimVerificationStatus.INVALID_CITATION,
            CitationStatus.INVALID,
            "Evidence is not eligible for citation.",
        )
    expected = planned.proposition
    claim = RelationClaim(
        assertion_id=evidence.assertion_id,
        snapshot_revision=evidence.reference.snapshot_revision,
        subject=expected.subject,
        subject_aliases=tuple(expected.subject_aliases),
        predicate=expected.predicate,
        object=expected.object,
        object_aliases=tuple(expected.object_aliases),
        qualifiers=expected.qualifiers,
    )
    source_result = verifier.verify(claim, evidence.exact_source_text)
    # The generated sentence is checked for the required proposition endpoints and relation cue.
    text = " ".join(unicodedata.normalize("NFC", generated_text).casefold().split())
    required_terms = (expected.subject, expected.predicate.replace("_", " "), expected.object)
    if any(" ".join(term.casefold().split()) not in text for term in required_terms):
        return (
            ClaimVerificationStatus.UNSUPPORTED,
            CitationStatus.IRRELEVANT,
            "Generated wording does not express the planned relation.",
        )
    mapping = {
        VerificationClassification.SUPPORTED: (
            ClaimVerificationStatus.SUPPORTED,
            CitationStatus.VERIFIED,
        ),
        VerificationClassification.CONTRADICTED: (
            ClaimVerificationStatus.CONTRADICTED,
            CitationStatus.CONTRADICTED,
        ),
        VerificationClassification.UNCERTAIN: (
            ClaimVerificationStatus.UNCERTAIN,
            CitationStatus.UNCERTAIN,
        ),
        VerificationClassification.INSUFFICIENT: (
            ClaimVerificationStatus.PARTIALLY_SUPPORTED,
            CitationStatus.UNSUPPORTED,
        ),
        VerificationClassification.SOURCE_UNAVAILABLE: (
            ClaimVerificationStatus.INVALID_CITATION,
            CitationStatus.INVALID,
        ),
        VerificationClassification.MIXED: (
            ClaimVerificationStatus.UNCERTAIN,
            CitationStatus.UNCERTAIN,
        ),
    }
    status, citation = mapping[source_result.classification]
    return status, citation, source_result.explanation


def verifier_metadata(configuration_version: str) -> VerificationMethodMetadata:
    digest_value = hashlib.sha256(configuration_version.encode()).hexdigest()
    return VerificationMethodMetadata(
        method_name="deterministic-lexical-claim",
        method_version="1",
        model_name=None,
        model_version=None,
        configuration_version=configuration_version,
        configuration_digest=digest_value,
        score_is_calibrated=False,
    )
