"""Isolated, synthetic-only E6/E7 contract checks.

This module deliberately has no API, database, provider, or application startup integration. It
reports eligibility only and never creates an AnswerResponse or releases answer text.
"""

from __future__ import annotations

import hashlib
import json
import math
from datetime import datetime
from enum import StrEnum
from typing import Any, Literal, Protocol, Sequence
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.agra import (
    AGRAAnswerReadyHandoff,
    AGRAControllerMode,
    AGRAEvidenceReference,
    AGRAExecutionRequest,
    AGRASourceVerificationMode,
)
from app.schemas.answers import (
    AnswerOutcome,
    AnswerResponse,
    CitationAssessment,
    CitationStatus,
    ClaimCitation,
    ClaimVerificationResult,
    ClaimVerificationStatus,
    EvidenceEligibility,
    GroundingAssessment,
    PlannedAnswerClaim,
    QualifiedAnswerEvidence,
    StoredAnswerHandoff,
)
from app.schemas.verification import (
    EvidenceVerificationResult,
    SourceResolutionStatus,
    VerificationClassification,
)
from app.services.answer_pipeline import (
    AnswerHandoffValidator,
    CanonicalAnswerSource,
    InvalidAnswerHandoff,
    lexical_verify_claim,
)
from app.services.evidence_verification import DeterministicLexicalVerifier

SHA256_PATTERN = r"^[0-9a-f]{64}$"


class Arm(StrEnum):
    E6 = "E6"
    E7 = "E7"


class Gate(StrEnum):
    HANDOFF_PLAN = "handoff_plan_validation"
    SOURCE = "source_resolution"
    EVIDENCE = "evidence_qualification_provenance"
    PHASE6 = "post_controller_phase6_verification"
    CLAIMS = "claim_level_citation_verification"
    ABSTENTION = "abstention_behavior"
    RELEASE = "release_eligibility"
    IDENTITY = "experiment_arm_run_identity"
    INTEGRITY = "persistence_integrity_tamper_detection"
    SETTINGS = "frozen_effective_settings"


class GateCheck(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    status: Literal["passed", "failed", "not_applicable"]
    evidence_ids: tuple[UUID, ...] = ()
    detail: str


class SyntheticSettings(BaseModel):
    """Explicit test values; never loaded from the production environment or `.env`."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    phase6_configuration_digest: str = Field(pattern=SHA256_PATTERN)
    generation_configuration_digest: str = Field(pattern=SHA256_PATTERN)
    claim_verification_configuration_digest: str = Field(pattern=SHA256_PATTERN)
    citation_coverage_threshold: float = Field(ge=0, le=1)
    max_evidence_total: int = Field(ge=1, le=200)
    max_source_characters: int = Field(ge=1, le=32_768)
    max_total_source_characters: int = Field(ge=1, le=262_144)
    configuration_version: str = Field(min_length=1, max_length=64)

    @property
    def digest(self) -> str:
        return synthetic_json_digest(self.model_dump(mode="json"))


class PairManifest(BaseModel):
    """Synthetic manifest. Its external digest is only a test-fixture anchor."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    experiment_id: UUID
    pair_id: UUID
    authorization_reference: str = Field(min_length=1, max_length=128)
    query_id: UUID
    query_digest: str = Field(pattern=SHA256_PATTERN)
    snapshot_revision: UUID
    plan_id: UUID
    plan_version: str = Field(min_length=1, max_length=64)
    plan_digest: str = Field(pattern=SHA256_PATTERN)
    phase7_run_ids: dict[Arm, UUID]
    candidate_stream_digest: str = Field(pattern=SHA256_PATTERN)
    budget_digest: str = Field(pattern=SHA256_PATTERN)
    settings_digest: str = Field(pattern=SHA256_PATTERN)
    contract_version: Literal["e6e7-synthetic-contract-v1"] = "e6e7-synthetic-contract-v1"

    @model_validator(mode="after")
    def require_distinct_arm_runs(self) -> PairManifest:
        if set(self.phase7_run_ids) != {Arm.E6, Arm.E7}:
            raise ValueError("Manifest must bind exactly one E6 and one E7 run")
        if self.phase7_run_ids[Arm.E6] == self.phase7_run_ids[Arm.E7]:
            raise ValueError("E6 and E7 must have distinct Phase 7 run identities")
        return self


class Phase7Attempt(BaseModel):
    """A synthetic projection of stored Phase 7 identity plus its real local model payloads."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    arm: Arm
    run_id: UUID
    query_id: UUID
    snapshot_revision: UUID
    mode: AGRAControllerMode
    source_verification_status: AGRASourceVerificationMode
    decision: Literal["ANSWER", "ABSTAIN"]
    completed_at: datetime
    request: dict[str, Any]
    stored_handoff: dict[str, Any] | None = None
    candidate_stream: tuple[AGRAEvidenceReference, ...]
    candidate_stream_digest: str = Field(pattern=SHA256_PATTERN)
    budget_digest: str = Field(pattern=SHA256_PATTERN)


class PostControllerEvent(BaseModel):
    """Synthetic Phase 6 event; classifications here are test sentinels, not evidence."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    event_id: UUID
    experiment_id: UUID
    pair_id: UUID
    arm: Arm
    phase7_run_id: UUID
    verification_run_ids: tuple[UUID, ...]
    status: Literal["completed", "partial", "failed"]
    verifier_configuration_digest: str = Field(pattern=SHA256_PATTERN)
    started_at: datetime
    completed_at: datetime
    results: tuple[EvidenceVerificationResult, ...]

    @model_validator(mode="after")
    def nonempty_unique_runs_and_results(self) -> PostControllerEvent:
        if not self.verification_run_ids:
            raise ValueError("A completed ANSWER event must list verification runs")
        if len(set(self.verification_run_ids)) != len(self.verification_run_ids):
            raise ValueError("Verification run identities must be unique")
        ids = [item.verification_id for item in self.results]
        if len(set(ids)) != len(ids):
            raise ValueError("Verification result identities must be unique")
        result_runs = {item.run_id for item in self.results}
        if result_runs != set(self.verification_run_ids):
            raise ValueError("Every listed verification run must have results in this synthetic scope")
        return self


class SyntheticEventChainRecord(BaseModel):
    """One result-bound record in the synthetic-only append-order hash chain."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    profile: Literal["e6e7-synthetic-event-chain-v1"] = "e6e7-synthetic-event-chain-v1"
    sequence: int = Field(ge=0)
    event_id: UUID
    experiment_id: UUID
    pair_id: UUID
    arm: Arm
    phase7_run_id: UUID
    verification_run_id: UUID
    assertion_id: UUID
    verification_result: EvidenceVerificationResult
    effective_settings_digest: str = Field(pattern=SHA256_PATTERN)
    previous_event_digest: str = Field(pattern=SHA256_PATTERN)
    record_digest: str = Field(pattern=SHA256_PATTERN)

    @model_validator(mode="after")
    def result_binding_is_exact(self) -> SyntheticEventChainRecord:
        result = self.verification_result
        if result.run_id != self.verification_run_id or result.assertion_id != self.assertion_id:
            raise ValueError("Synthetic chain record does not bind its result run/assertion")
        return self


class SyntheticClaimCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    claim_key: str = Field(min_length=1, max_length=64)
    text: str = Field(min_length=1, max_length=20_000)
    evidence_ids: tuple[UUID, ...]


class PairFixture(BaseModel):
    """Test-only pair container; adapters must not receive production or dataset records."""

    model_config = ConfigDict(extra="forbid", frozen=True, arbitrary_types_allowed=True)

    fixture_namespace: Literal["synthetic-e6e7-v1"]
    storage_kind: Literal["disposable-test-only"]
    manifest: PairManifest
    manifest_digest_anchor: str = Field(pattern=SHA256_PATTERN)
    attempts: dict[Arm, Phase7Attempt]
    events: dict[Arm, PostControllerEvent | None]
    event_chain: tuple[SyntheticEventChainRecord, ...]
    event_chain_anchor: str = Field(pattern=SHA256_PATTERN)
    settings: dict[Arm, SyntheticSettings]
    assertion_bindings: dict[UUID, SyntheticAssertion]
    claim_candidates: dict[Arm, tuple[SyntheticClaimCandidate, ...]]


class SyntheticAssertion(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    assertion_id: UUID
    snapshot_revision: UUID
    subject: str = Field(min_length=1, max_length=512)
    predicate: str = Field(min_length=1, max_length=128)
    object: str = Field(min_length=1, max_length=512)
    qualifiers: dict[str, str] = Field(default_factory=dict)


class SourceResolver(Protocol):
    def resolve(
        self, reference: AGRAEvidenceReference, expected_text: str | None = None
    ) -> CanonicalAnswerSource: ...


class ContractFailure(ValueError):
    def __init__(self, gate: Gate, code: str, message: str) -> None:
        super().__init__(message)
        self.gate = gate
        self.code = code


class ArmEligibility(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    arm: Arm
    phase7_run_id: UUID
    phase7_source_verification_status: AGRASourceVerificationMode
    post_controller_event_id: UUID | None
    experiment_eligible: bool
    post_controller_verification_complete: bool
    canonical_source_validation_passed: bool
    claim_citation_verification_passed: bool
    abstained: bool
    answer_release_eligibility: Literal["eligible", "ineligible", "abstained"]
    answer_response: None = None
    answer_text: None = None
    reason_codes: tuple[str, ...] = ()


class PairEligibilityReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    experiment_id: UUID
    pair_id: UUID
    gates: dict[Gate, GateCheck]
    arms: dict[Arm, ArmEligibility]
    answer_release_path_used: Literal[False] = False
    overall_gate_equivalence: Literal["not_demonstrated"] = "not_demonstrated"


class SyntheticResponseConformance(BaseModel):
    """Summary only. The validated synthetic AnswerResponse is never returned or persisted."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    arm: Arm
    phase7_run_id: UUID
    phase7_source_verification_status: AGRASourceVerificationMode
    post_controller_event_id: UUID | None
    effective_settings_digest: str = Field(pattern=SHA256_PATTERN)
    response_schema_valid: bool
    evidence_provenance_valid: bool
    claim_set_complete: bool
    citation_bindings_complete: bool
    citation_threshold_valid: bool
    grounding_counts_valid: bool
    abstention_semantics_valid: bool
    phase8_release_eligible: bool
    synthetic_outcome: str
    answer_response: None = None
    answer_text: None = None
    answer_release_path_used: Literal[False] = False


SYNTHETIC_EVENT_CHAIN_PROFILE = "e6e7-synthetic-event-chain-v1"
_SYNTHETIC_EVENT_DOMAIN = b"neurograph-rag:e6e7-synthetic-event-chain-v1\x00"
_GENESIS_DIGEST = "0" * 64


def canonical_synthetic_json_bytes(value: Any) -> bytes:
    """Test profile: sorted compact UTF-8 JSON, no BOM/newline, non-finite numbers rejected."""
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def synthetic_json_bytes(value: Any) -> bytes:
    """Compatibility alias for existing synthetic manifest/settings digests."""
    return canonical_synthetic_json_bytes(value)


def synthetic_json_digest(value: Any) -> str:
    return hashlib.sha256(synthetic_json_bytes(value)).hexdigest()


def _chain_record_digest(record_data: dict[str, Any]) -> str:
    return hashlib.sha256(
        _SYNTHETIC_EVENT_DOMAIN + canonical_synthetic_json_bytes(record_data)
    ).hexdigest()


def build_synthetic_event_chain(
    events_by_arm: dict[Arm, PostControllerEvent | None],
    phase7_run_ids: dict[Arm, UUID],
    effective_settings_digests: dict[Arm, str],
) -> tuple[SyntheticEventChainRecord, ...]:
    """Build ordered, result-bound records from generated E6 then E7 events."""
    records: list[SyntheticEventChainRecord] = []
    previous = _GENESIS_DIGEST
    for arm in (Arm.E6, Arm.E7):
        event = events_by_arm[arm]
        if event is None:
            continue
        for result in event.results:
            body = {
                "profile": SYNTHETIC_EVENT_CHAIN_PROFILE,
                "sequence": len(records),
                "event_id": str(event.event_id),
                "experiment_id": str(event.experiment_id),
                "pair_id": str(event.pair_id),
                "arm": arm.value,
                "phase7_run_id": str(phase7_run_ids[arm]),
                "verification_run_id": str(result.run_id),
                "assertion_id": str(result.assertion_id),
                "verification_result": result.model_dump(mode="json"),
                "effective_settings_digest": effective_settings_digests[arm],
                "previous_event_digest": previous,
            }
            record = SyntheticEventChainRecord.model_validate(
                {**body, "record_digest": _chain_record_digest(body)}
            )
            records.append(record)
            previous = record.record_digest
    return tuple(records)


def verify_synthetic_event_chain(
    records: Sequence[SyntheticEventChainRecord],
    events_by_arm: dict[Arm, PostControllerEvent | None],
    phase7_run_ids: dict[Arm, UUID],
    effective_settings_digests: dict[Arm, str],
    *,
    expected_experiment_id: UUID,
    expected_pair_id: UUID,
    trusted_terminal_digest: str | None = None,
) -> bool:
    """Verify ordered bindings and optional checkpoint; no production trust is implied."""
    try:
        expected: list[tuple[Arm, PostControllerEvent, EvidenceVerificationResult]] = []
        for arm in (Arm.E6, Arm.E7):
            event = events_by_arm[arm]
            if event is None:
                continue
            if (
                event.arm != arm
                or event.experiment_id != expected_experiment_id
                or event.pair_id != expected_pair_id
                or event.phase7_run_id != phase7_run_ids[arm]
                or event.verifier_configuration_digest != effective_settings_digests[arm]
            ):
                return False
            expected.extend((arm, event, result) for result in event.results)
        if not expected or len(records) != len(expected):
            return False
        previous = _GENESIS_DIGEST
        seen_result_ids: set[UUID] = set()
        for index, (record, expected_item) in enumerate(zip(records, expected, strict=True)):
            arm, event, result = expected_item
            data = record.model_dump(mode="json", exclude={"record_digest"})
            if (
                record.sequence != index
                or record.previous_event_digest != previous
                or record.record_digest != _chain_record_digest(data)
                or record.event_id != event.event_id
                or record.experiment_id != expected_experiment_id
                or record.pair_id != expected_pair_id
                or record.arm != arm
                or record.phase7_run_id != phase7_run_ids[arm]
                or record.verification_run_id != result.run_id
                or record.assertion_id != result.assertion_id
                or record.verification_result != result
                or record.effective_settings_digest != effective_settings_digests[arm]
                or result.verification_id in seen_result_ids
            ):
                return False
            seen_result_ids.add(result.verification_id)
            previous = record.record_digest
        return trusted_terminal_digest is None or previous == trusted_terminal_digest
    except (KeyError, TypeError, ValueError):
        return False


def write_synthetic_event_chain(path, records: Sequence[SyntheticEventChainRecord]) -> str:
    """Write canonical synthetic JSONL and return its terminal record digest."""
    payload = b"\n".join(canonical_synthetic_json_bytes(item) for item in records) + b"\n"
    path.write_bytes(payload)
    return records[-1].record_digest if records else _GENESIS_DIGEST


def read_synthetic_event_chain(path) -> tuple[SyntheticEventChainRecord, ...] | None:
    try:
        raw = path.read_bytes()
        if not raw.endswith(b"\n") or raw.startswith(b"\xef\xbb\xbf"):
            return None
        lines = raw[:-1].split(b"\n")
        records = tuple(SyntheticEventChainRecord.model_validate_json(line) for line in lines)
        if any(
            canonical_synthetic_json_bytes(record) != line
            for record, line in zip(records, lines, strict=True)
        ):
            return None
        return records
    except (OSError, ValueError):
        return None


def write_synthetic_chain_anchor(path, terminal_digest: str) -> None:
    """Write a separate test checkpoint; this is not an independently administered anchor."""
    path.write_text(terminal_digest, encoding="ascii")


def verify_synthetic_chain_anchor(path, terminal_digest: str) -> bool:
    try:
        return path.read_text(encoding="ascii") == terminal_digest
    except OSError:
        return False


def compute_answer_release_eligibility(
    *,
    phase7_decision: str,
    handoff_valid: bool,
    post_controller_verification_complete: bool,
    canonical_sources_valid: bool,
    claims_and_citations_valid: bool,
    settings_match: bool,
) -> Literal["eligible", "ineligible", "abstained"]:
    """Pure decision helper; eligibility is not a response or permission to release."""
    if phase7_decision == "ABSTAIN":
        return "abstained"
    if phase7_decision != "ANSWER":
        return "ineligible"
    return (
        "eligible"
        if all(
            (
                handoff_valid,
                post_controller_verification_complete,
                canonical_sources_valid,
                claims_and_citations_valid,
                settings_match,
            )
        )
        else "ineligible"
    )


class E6E7SyntheticAdapter:
    """Validate synthetic pair fixtures and return eligibility only; no side effects or release."""

    def __init__(self, source_resolver: SourceResolver) -> None:
        self.source_resolver = source_resolver

    def validate_pair(self, fixture: PairFixture) -> PairEligibilityReport:
        gates: dict[Gate, GateCheck] = {}
        manifest = fixture.manifest
        if fixture.fixture_namespace != "synthetic-e6e7-v1" or (
            fixture.storage_kind != "disposable-test-only"
        ):
            self._fail(Gate.IDENTITY, "NON_SYNTHETIC_SCOPE", "Only disposable synthetic fixtures are accepted")
        if synthetic_json_digest(manifest) != fixture.manifest_digest_anchor:
            self._fail(Gate.IDENTITY, "MANIFEST_DIGEST_MISMATCH", "Synthetic manifest anchor mismatch")
        if set(fixture.attempts) != {Arm.E6, Arm.E7} or set(fixture.events) != {Arm.E6, Arm.E7}:
            self._fail(Gate.IDENTITY, "PAIR_ARM_SET_INVALID", "Pair must contain exactly E6 and E7")
        for arm in (Arm.E6, Arm.E7):
            attempt = fixture.attempts[arm]
            if (
                attempt.arm != arm
                or attempt.run_id != manifest.phase7_run_ids[arm]
                or attempt.query_id != manifest.query_id
                or attempt.snapshot_revision != manifest.snapshot_revision
                or attempt.candidate_stream_digest != manifest.candidate_stream_digest
                or attempt.budget_digest != manifest.budget_digest
            ):
                self._fail(Gate.IDENTITY, "ARM_RUN_BINDING_MISMATCH", f"Invalid {arm} run binding")
        if fixture.attempts[Arm.E6].run_id == fixture.attempts[Arm.E7].run_id:
            self._fail(Gate.IDENTITY, "ARM_RUN_NOT_DISTINCT", "E6 and E7 run IDs must differ")
        gates[Gate.IDENTITY] = GateCheck(
            status="passed", detail="Manifest digest and both distinct arm/run bindings match"
        )

        if set(fixture.settings) != {Arm.E6, Arm.E7}:
            self._fail(Gate.SETTINGS, "SETTINGS_ARM_SET_INVALID", "Both arms need frozen test settings")
        settings_a, settings_b = fixture.settings[Arm.E6], fixture.settings[Arm.E7]
        if (
            settings_a.digest != settings_b.digest
            or settings_a.digest != manifest.settings_digest
        ):
            self._fail(Gate.SETTINGS, "SETTINGS_DIGEST_MISMATCH", "Arm settings differ from frozen manifest")
        gates[Gate.SETTINGS] = GateCheck(
            status="passed", detail="Explicit synthetic settings match across arms and the manifest"
        )

        phase7: dict[Arm, tuple[AGRAExecutionRequest, StoredAnswerHandoff | None, AGRAAnswerReadyHandoff | None]] = {}
        for arm in (Arm.E6, Arm.E7):
            attempt = fixture.attempts[arm]
            expected_mode, expected_status = self._expected_phase7_mode(arm)
            if attempt.mode != expected_mode or attempt.source_verification_status != expected_status:
                self._fail(Gate.HANDOFF_PLAN, "PHASE7_MODE_STATUS_INVALID", f"{arm} Phase 7 status changed")
            try:
                request = AGRAExecutionRequest.model_validate(attempt.request)
            except ValueError as exc:
                self._fail(Gate.HANDOFF_PLAN, "INVALID_PHASE7_REQUEST", str(exc))
            if (
                request.query_id != manifest.query_id
                or request.snapshot_revision != manifest.snapshot_revision
                or request.mode != expected_mode
                or synthetic_json_digest(request.query) != manifest.query_digest
                or not any(
                    plan.plan_id == manifest.plan_id
                    and plan.plan_version == manifest.plan_version
                    and plan.complete
                    and synthetic_json_digest(plan) == manifest.plan_digest
                    for plan in request.plans
                )
            ):
                self._fail(Gate.HANDOFF_PLAN, "REQUEST_PLAN_BINDING_INVALID", f"Invalid {arm} request/plan")
            budget_digest = synthetic_json_digest(
                {
                    "budget": request.budget.model_dump(mode="json") if request.budget else None,
                    "top_k": request.top_k,
                }
            )
            if budget_digest != manifest.budget_digest:
                self._fail(Gate.SETTINGS, "BUDGET_DIGEST_MISMATCH", f"{arm} request budget differs")
            candidate_digest = synthetic_json_digest(
                [item.model_dump(mode="json") for item in attempt.candidate_stream]
            )
            if candidate_digest != manifest.candidate_stream_digest:
                self._fail(Gate.IDENTITY, "CANDIDATE_STREAM_DIGEST_MISMATCH", f"{arm} candidate stream differs")
            stored = None
            handoff = None
            if attempt.decision == "ABSTAIN":
                if attempt.stored_handoff is not None:
                    self._fail(Gate.HANDOFF_PLAN, "ABSTAIN_HAS_HANDOFF", "Abstention cannot carry answer handoff")
            else:
                if attempt.stored_handoff is None:
                    self._fail(Gate.HANDOFF_PLAN, "ANSWER_HANDOFF_MISSING", "ANSWER requires stored handoff")
                try:
                    stored = StoredAnswerHandoff.model_validate(attempt.stored_handoff)
                    handoff = AGRAAnswerReadyHandoff.model_validate(stored.handoff)
                except ValueError as exc:
                    self._fail(Gate.HANDOFF_PLAN, "INVALID_STORED_HANDOFF", str(exc))
                if (
                    stored.run_id != attempt.run_id
                    or stored.query_id != attempt.query_id
                    or stored.snapshot_revision != attempt.snapshot_revision
                    or stored.query != request.query
                    or stored.mode != expected_mode
                    or stored.decision != "ANSWER"
                    or stored.decision_stage != "answer_ready"
                    or handoff.mode != expected_mode
                    or handoff.source_verification_status != expected_status
                    or not handoff.phase8_required
                    or handoff.generated_answer is not None
                    or any(item.contradiction.detected for item in handoff.contradiction_assessments)
                    or any(item.uncertainty.present for item in handoff.uncertainty_assessments)
                    or handoff.sufficiency.contradiction_flags
                    or handoff.sufficiency.uncertainty_flags
                ):
                    self._fail(Gate.HANDOFF_PLAN, "HANDOFF_IDENTITY_OR_STATUS_MISMATCH", f"Invalid {arm} handoff")
                plan = next(item for item in request.plans if item.plan_id == manifest.plan_id)
                witness = handoff.witness
                if (
                    witness.plan_id != plan.plan_id
                    or witness.plan_version != plan.plan_version
                    or not witness.complete
                    or not witness.plan_complete
                    or not handoff.sufficiency.complete_witness_passed
                    or witness.unresolved_material_contradiction
                    or witness.missing_obligation_keys
                    or {item.relation_key for item in witness.obligations if item.complete}
                    != {item.relation_key for item in plan.relations}
                ):
                    self._fail(Gate.HANDOFF_PLAN, "WITNESS_INCOMPLETE", f"{arm} witness does not cover plan")
                if arm == Arm.E6 and handoff.verification_results:
                    self._fail(Gate.HANDOFF_PLAN, "MODE_A_HAS_PHASE7_VERIFICATION", "E6 cannot claim Phase 7 verification")
                self._validate_assertion_bindings(arm, plan, handoff, fixture)
            phase7[arm] = (request, stored, handoff)
        gates[Gate.HANDOFF_PLAN] = GateCheck(
            status="passed", detail="Actual Phase 7 request/plan/handoff Pydantic contracts and witness bindings pass"
        )

        self._validate_pair_matching(fixture, phase7)
        # Pair matching is part of identity eligibility; record it explicitly in the same gate evidence.
        gates[Gate.IDENTITY] = gates[Gate.IDENTITY].model_copy(
            update={"detail": "Manifest, arm/run identity, pair matching, snapshot, plan, budget, and candidate stream match"}
        )

        phase7_run_ids = {arm: fixture.attempts[arm].run_id for arm in (Arm.E6, Arm.E7)}
        effective_settings_digests = {
            arm: fixture.settings[arm].phase6_configuration_digest for arm in (Arm.E6, Arm.E7)
        }
        if not verify_synthetic_event_chain(
            fixture.event_chain,
            fixture.events,
            phase7_run_ids,
            effective_settings_digests,
            expected_experiment_id=manifest.experiment_id,
            expected_pair_id=manifest.pair_id,
            trusted_terminal_digest=fixture.event_chain_anchor,
        ):
            self._fail(
                Gate.INTEGRITY,
                "EVENT_CHAIN_INVALID",
                "Synthetic event chain, expected inventory, bindings, or test checkpoint differs",
            )
        gates[Gate.INTEGRITY] = GateCheck(
            status="passed", detail="Result-bound synthetic event chain matches its test-only checkpoint"
        )

        resolved_by_arm: dict[Arm, dict[tuple, CanonicalAnswerSource]] = {}
        for arm in (Arm.E6, Arm.E7):
            attempt = fixture.attempts[arm]
            handoff = phase7[arm][2]
            if attempt.decision == "ABSTAIN":
                resolved_by_arm[arm] = {}
                continue
            assert handoff is not None
            refs = handoff.qualifying_evidence
            citations = handoff.citation_references
            keys = [self._reference_key(item) for item in refs]
            citation_keys = [self._reference_key(item) for item in citations]
            if len(set(keys)) != len(keys) or set(keys) != set(citation_keys) or len(citation_keys) != len(set(citation_keys)):
                self._fail(Gate.EVIDENCE, "EVIDENCE_CITATION_SET_MISMATCH", f"{arm} refs are duplicate or citation sets differ")
            if any(ref.evidence_id is None or ref.assertion_id is None for ref in refs):
                self._fail(Gate.EVIDENCE, "UNBOUND_GRAPH_EVIDENCE", f"{arm} required graph evidence is unbound")
            sources: dict[tuple, CanonicalAnswerSource] = {}
            try:
                for ref in refs:
                    if ref.snapshot_revision != manifest.snapshot_revision:
                        self._fail(Gate.SOURCE, "CROSS_SNAPSHOT_SOURCE", f"{arm} source crosses snapshot")
                    source = self.source_resolver.resolve(ref)
                    if source.status != SourceResolutionStatus.ACTIVE:
                        self._fail(Gate.SOURCE, "SOURCE_NOT_ACTIVE", f"{arm} source is not active")
                    if ref.source_group is not None and ref.source_group != source.source_group:
                        self._fail(Gate.EVIDENCE, "SOURCE_GROUP_MISMATCH", f"{arm} source group differs")
                    sources[self._reference_key(ref)] = source
            except ContractFailure:
                raise
            except (ValueError, KeyError, LookupError) as exc:
                self._fail(Gate.SOURCE, "CANONICAL_SOURCE_REJECTED", str(exc))
            settings = fixture.settings[arm]
            if (
                len(refs) > settings.max_evidence_total
                or any(len(source.exact_text) > settings.max_source_characters for source in sources.values())
                or sum(len(source.exact_text) for source in sources.values())
                > settings.max_total_source_characters
            ):
                self._fail(Gate.SETTINGS, "PHASE8_EVIDENCE_LIMIT_EXCEEDED", f"{arm} evidence exceeds frozen test limits")
            resolved_by_arm[arm] = sources
        gates[Gate.SOURCE] = GateCheck(
            status="passed", detail="All answer-arm references resolve through the injected canonical resolver"
        )
        gates[Gate.EVIDENCE] = GateCheck(
            status="passed", detail="Citation and qualifying reference identities match with graph provenance"
        )

        post_complete: dict[Arm, bool] = {}
        evidence_by_arm: dict[Arm, list[QualifiedAnswerEvidence]] = {}
        for arm in (Arm.E6, Arm.E7):
            attempt = fixture.attempts[arm]
            event = fixture.events[arm]
            if attempt.decision == "ABSTAIN":
                if event is not None:
                    self._fail(Gate.PHASE6, "ABSTENTION_HAS_PHASE6_EVENT", f"{arm} abstention must have no downstream event")
                post_complete[arm] = False
                evidence_by_arm[arm] = []
                continue
            if event is None:
                self._fail(Gate.PHASE6, "POST_CONTROLLER_EVENT_MISSING", f"{arm} ANSWER requires a separate event")
            assert event is not None
            attempt_handoff = phase7[arm][2]
            assert attempt_handoff is not None
            settings = fixture.settings[arm]
            if (
                event.experiment_id != manifest.experiment_id
                or event.pair_id != manifest.pair_id
                or event.arm != arm
                or event.phase7_run_id != attempt.run_id
                or event.status != "completed"
                or event.started_at <= attempt.completed_at
                or event.completed_at < event.started_at
                or event.verifier_configuration_digest != settings.phase6_configuration_digest
            ):
                self._fail(Gate.PHASE6, "POST_CONTROLLER_EVENT_BINDING_INVALID", f"{arm} event binding/status invalid")
            refs = attempt_handoff.qualifying_evidence
            expected = {self._reference_key(item): item for item in refs}
            found: dict[tuple, EvidenceVerificationResult] = {}
            for result in event.results:
                if result.run_id not in event.verification_run_ids:
                    self._fail(Gate.PHASE6, "VERIFICATION_RUN_NOT_IN_EVENT", f"{arm} result run not bound")
                key = self._result_key(result)
                if key not in expected or key in found:
                    self._fail(Gate.PHASE6, "VERIFICATION_IDENTITY_MISMATCH", f"{arm} extra/duplicate verification result")
                ref = expected[key]
                source = resolved_by_arm[arm][key]
                if (
                    result.assertion_id != ref.assertion_id
                    or result.evidence_id != ref.evidence_id
                    or result.snapshot_revision != ref.snapshot_revision
                    or result.exact_source_text != source.exact_text
                    or result.source_status != SourceResolutionStatus.ACTIVE
                    or result.assessment.classification != VerificationClassification.SUPPORTED
                    or result.method.configuration_digest != settings.phase6_configuration_digest
                    or result.executed_at < event.started_at
                    or result.executed_at > event.completed_at
                ):
                    self._fail(Gate.PHASE6, "VERIFICATION_RESULT_INVALID", f"{arm} verification is not qualifying")
                found[key] = result
            if set(found) != set(expected):
                self._fail(Gate.PHASE6, "VERIFICATION_COVERAGE_INCOMPLETE", f"{arm} verification set is incomplete")
            post_complete[arm] = True
            evidence_by_arm[arm] = [
                QualifiedAnswerEvidence(
                    evidence_id=ref.evidence_id,
                    reference=ref,
                    exact_source_text=resolved_by_arm[arm][key].exact_text,
                    source_group=resolved_by_arm[arm][key].source_group,
                    assertion_id=ref.assertion_id,
                    phase7_verification=None,
                    source_status=SourceResolutionStatus.ACTIVE,
                    verification_result_id=None,
                    eligibility=EvidenceEligibility.ELIGIBLE,
                )
                for key, ref in expected.items()
            ]
        gates[Gate.PHASE6] = GateCheck(
            status="passed", detail="Separate synthetic post-controller events bind exact result sets; abstention is not verified"
        )

        claim_passed: dict[Arm, bool] = {}
        claim_evidence_ids: dict[Arm, tuple[UUID, ...]] = {}
        lexical = DeterministicLexicalVerifier()
        for arm in (Arm.E6, Arm.E7):
            attempt = fixture.attempts[arm]
            if attempt.decision == "ABSTAIN":
                claim_passed[arm] = False
                claim_evidence_ids[arm] = ()
                continue
            request, _, handoff = phase7[arm]
            assert handoff is not None
            plan = next(item for item in request.plans if item.plan_id == manifest.plan_id)
            try:
                planned: list[PlannedAnswerClaim] = AnswerHandoffValidator._plan_claims(
                    plan, handoff.witness, evidence_by_arm[arm]
                )
            except InvalidAnswerHandoff as exc:
                self._fail(Gate.CLAIMS, "CLAIM_EVIDENCE_QUALIFICATION_FAILED", str(exc))
            candidates = fixture.claim_candidates.get(arm, ())
            expected_keys = {claim.claim_key for claim in planned}
            candidate_keys = [item.claim_key for item in candidates]
            if len(candidate_keys) != len(set(candidate_keys)) or set(candidate_keys) != expected_keys:
                self._fail(Gate.CLAIMS, "CLAIM_KEY_SET_INVALID", f"{arm} claim keys differ from plan")
            evidence_map = {item.evidence_id: item for item in evidence_by_arm[arm]}
            planned_map = {item.claim_key: item for item in planned}
            citation_count = verified_count = 0
            used_ids: list[UUID] = []
            for candidate in candidates:
                if not candidate.evidence_ids or any(item not in evidence_map for item in candidate.evidence_ids):
                    self._fail(Gate.CLAIMS, "CLAIM_CITATION_BINDING_INVALID", f"{arm} claim has unbound citation")
                for evidence_id in candidate.evidence_ids:
                    citation_count += 1
                    status, citation_status, _ = lexical_verify_claim(
                        planned_map[candidate.claim_key],
                        candidate.text,
                        evidence_map[evidence_id],
                        lexical,
                    )
                    if status != ClaimVerificationStatus.SUPPORTED or citation_status != CitationStatus.VERIFIED:
                        self._fail(Gate.CLAIMS, "CLAIM_CITATION_NOT_VERIFIED", f"{arm} claim/citation failed")
                    verified_count += 1
                    used_ids.append(evidence_id)
            coverage = verified_count / citation_count if citation_count else 0.0
            if coverage < fixture.settings[arm].citation_coverage_threshold or not citation_count:
                self._fail(Gate.CLAIMS, "CITATION_COVERAGE_BELOW_THRESHOLD", f"{arm} citation coverage failed")
            claim_passed[arm] = True
            claim_evidence_ids[arm] = tuple(used_ids)
        gates[Gate.CLAIMS] = GateCheck(
            status="passed", detail="All synthetic planned claims have exact bound verified citations"
        )

        arm_results: dict[Arm, ArmEligibility] = {}
        for arm in (Arm.E6, Arm.E7):
            attempt = fixture.attempts[arm]
            abstained = attempt.decision == "ABSTAIN"
            if abstained and (attempt.stored_handoff is not None or fixture.events[arm] is not None):
                self._fail(Gate.ABSTENTION, "ABSTENTION_PATH_INVALID", f"{arm} abstention path is invalid")
            release_status = compute_answer_release_eligibility(
                phase7_decision=attempt.decision,
                handoff_valid=True,
                post_controller_verification_complete=post_complete[arm],
                canonical_sources_valid=attempt.decision == "ANSWER",
                claims_and_citations_valid=claim_passed[arm],
                settings_match=True,
            )
            arm_results[arm] = ArmEligibility(
                arm=arm,
                phase7_run_id=attempt.run_id,
                phase7_source_verification_status=attempt.source_verification_status,
                post_controller_event_id=fixture.events[arm].event_id if fixture.events[arm] else None,
                experiment_eligible=True,
                post_controller_verification_complete=post_complete[arm],
                canonical_source_validation_passed=attempt.decision == "ANSWER",
                claim_citation_verification_passed=claim_passed[arm],
                abstained=abstained,
                answer_release_eligibility=release_status,
                reason_codes=("PHASE7_ABSTAINED",) if abstained else (),
            )
        gates[Gate.ABSTENTION] = GateCheck(
            status="passed", detail="Abstentions remain observed outcomes and have no generation/release payload"
        )
        gates[Gate.RELEASE] = GateCheck(
            status="passed",
            detail="Eligibility computed only; no AnswerResponse, answer text, or release path exists",
        )
        return PairEligibilityReport(
            experiment_id=manifest.experiment_id,
            pair_id=manifest.pair_id,
            gates=gates,
            arms=arm_results,
        )

    def validate_response_fixture(
        self,
        payload: dict[str, Any],
        fixture: PairFixture,
        arm: Arm,
        planned_claims: Sequence[PlannedAnswerClaim],
    ) -> SyntheticResponseConformance:
        """Check an ephemeral Phase 8 response fixture; never returns its response or answer text."""
        try:
            response = AnswerResponse.model_validate(payload)
        except ValueError as exc:
            self._fail(Gate.RELEASE, "ANSWER_RESPONSE_SCHEMA_INVALID", str(exc))
        manifest = fixture.manifest
        attempt = fixture.attempts[arm]
        settings = fixture.settings[arm]
        expected_mode, expected_status = self._expected_phase7_mode(arm)
        expected_handoff_schema = (
            StoredAnswerHandoff.model_validate(attempt.stored_handoff).schema_version
            if attempt.stored_handoff is not None
            else "phase7-answer-ready-v1"
        )
        if (
            attempt.arm != arm
            or attempt.mode != expected_mode
            or attempt.source_verification_status != expected_status
            or response.agra_run_id != attempt.run_id
            or response.snapshot_revision != manifest.snapshot_revision
            or response.query != fixture.attempts[arm].request.get("query")
            or response.agra_mode != expected_mode
            or response.phase7_handoff_schema_version != expected_handoff_schema
        ):
            self._fail(Gate.IDENTITY, "ANSWER_RESPONSE_IDENTITY_MISMATCH", "Response does not bind the selected arm/run")
        if (
            settings.digest != manifest.settings_digest
            or fixture.settings[Arm.E6].digest != fixture.settings[Arm.E7].digest
            or response.generation_configuration_version != settings.configuration_version
            or response.verification_configuration_version != settings.configuration_version
            or response.verifier.configuration_version != settings.configuration_version
            or response.verifier.configuration_digest != settings.claim_verification_configuration_digest
            or response.grounding.configuration_version != settings.configuration_version
            or response.citation_assessment.configuration_version != settings.configuration_version
            or response.generation is not None
        ):
            self._fail(Gate.SETTINGS, "RESPONSE_SETTINGS_MISMATCH", "Response or verifier differs from frozen synthetic settings")

        event = fixture.events[arm]
        if attempt.decision == "ABSTAIN":
            if (
                event is not None
                or response.outcome != AnswerOutcome.ABSTAINED
                or response.reason_code != "PHASE7_ABSTAIN"
                or response.answer_text is not None
                or response.generation is not None
                or response.claims
                or response.citations
                or response.evidence_references
                or response.evidence_qualifications
                or response.claim_verifications
                or response.grounding.passed
                or response.citation_assessment.passed
                or response.grounding.required_claim_count != 0
                or response.grounding.supported_claim_count != 0
                or response.grounding.partially_supported_claim_count != 0
                or response.grounding.unsupported_claim_count != 0
                or response.grounding.contradicted_claim_count != 0
                or response.grounding.uncertain_claim_count != 0
                or response.grounding.missing_claim_keys
                or response.citation_assessment.citation_count != 0
                or response.citation_assessment.verified_count != 0
                or response.citation_assessment.citation_coverage != 0
            ):
                self._fail(Gate.ABSTENTION, "ABSTENTION_RESPONSE_INVALID", "Abstention carries an answer, evidence, event, or passing gate")
            return SyntheticResponseConformance(
                arm=arm,
                phase7_run_id=attempt.run_id,
                phase7_source_verification_status=attempt.source_verification_status,
                post_controller_event_id=None,
                effective_settings_digest=settings.digest,
                response_schema_valid=True,
                evidence_provenance_valid=True,
                claim_set_complete=True,
                citation_bindings_complete=True,
                citation_threshold_valid=True,
                grounding_counts_valid=True,
                abstention_semantics_valid=True,
                phase8_release_eligible=False,
                synthetic_outcome=response.outcome.value,
            )

        if event is None:
            self._fail(Gate.PHASE6, "RESPONSE_POST_VERIFICATION_MISSING", "ANSWER response lacks post-controller verification")
        if (
            event.status != "completed"
            or event.arm != arm
            or event.experiment_id != manifest.experiment_id
            or event.pair_id != manifest.pair_id
            or event.phase7_run_id != attempt.run_id
            or event.started_at < attempt.completed_at
        ):
            self._fail(Gate.PHASE6, "RESPONSE_POST_VERIFICATION_BINDING_INVALID", "Post-controller event identity/status is invalid")
        if not verify_synthetic_event_chain(
            fixture.event_chain,
            fixture.events,
            {key: fixture.attempts[key].run_id for key in (Arm.E6, Arm.E7)},
            {key: fixture.settings[key].phase6_configuration_digest for key in (Arm.E6, Arm.E7)},
            expected_experiment_id=manifest.experiment_id,
            expected_pair_id=manifest.pair_id,
            trusted_terminal_digest=fixture.event_chain_anchor,
        ):
            self._fail(Gate.INTEGRITY, "RESPONSE_EVENT_CHAIN_INVALID", "Response event chain is not bound to this fixture")

        qualifications = {item.evidence_id: item for item in response.evidence_qualifications}
        if len(qualifications) != len(response.evidence_qualifications):
            self._fail(Gate.EVIDENCE, "RESPONSE_EVIDENCE_DUPLICATED", "Response repeats evidence qualification IDs")
        reference_keys = [self._reference_key(item) for item in response.evidence_references]
        qualification_keys = [self._reference_key(item.reference) for item in response.evidence_qualifications]
        if len(set(reference_keys)) != len(reference_keys) or set(reference_keys) != set(qualification_keys):
            self._fail(Gate.EVIDENCE, "RESPONSE_EVIDENCE_SET_MISMATCH", "Response refs and qualifications differ")
        event_results = {item.evidence_id: item for item in event.results}
        if len(event_results) != len(event.results) or set(event_results) != set(qualifications):
            self._fail(Gate.PHASE6, "RESPONSE_VERIFICATION_COVERAGE_MISMATCH", "Post-controller results do not cover response evidence exactly")
        try:
            phase7_handoff = AGRAAnswerReadyHandoff.model_validate(
                StoredAnswerHandoff.model_validate(attempt.stored_handoff).handoff
            )
        except (ValueError, AttributeError) as exc:
            self._fail(Gate.HANDOFF_PLAN, "RESPONSE_PHASE7_HANDOFF_INVALID", str(exc))
        phase7_results = {item.evidence_id: item for item in phase7_handoff.verification_results}
        if len(phase7_results) != len(phase7_handoff.verification_results):
            self._fail(Gate.HANDOFF_PLAN, "PHASE7_RESULT_IDS_DUPLICATED", "Phase 7 handoff repeats evidence verification")
        try:
            for evidence_id, qualification in qualifications.items():
                result = event_results[evidence_id]
                if (
                    qualification.evidence_id != qualification.reference.evidence_id
                    or qualification.assertion_id != qualification.reference.assertion_id
                ):
                    self._fail(Gate.EVIDENCE, "RESPONSE_QUALIFICATION_REFERENCE_MISMATCH", "Qualification IDs differ from canonical evidence reference")
                source = self.source_resolver.resolve(qualification.reference, qualification.exact_source_text)
                if (
                    source.status != SourceResolutionStatus.ACTIVE
                    or result.assertion_id != qualification.assertion_id
                    or result.snapshot_revision != qualification.reference.snapshot_revision
                    or result.document_id != qualification.reference.document_id
                    or result.chunk_id != qualification.reference.chunk_id
                    or result.source_span_id != qualification.reference.source_span_id
                    or result.start_char != qualification.reference.start_char
                    or result.end_char != qualification.reference.end_char
                    or result.original_start_offset != qualification.reference.original_start_offset
                    or result.original_end_offset != qualification.reference.original_end_offset
                    or result.exact_source_text != source.exact_text
                    or result.source_status != source.status
                    or result.method.configuration_digest != settings.phase6_configuration_digest
                    or qualification.source_status != source.status
                    or qualification.exact_source_text != source.exact_text
                    or qualification.source_group != source.source_group
                    or result.verification_id == qualification.verification_result_id
                ):
                    self._fail(Gate.SOURCE, "RESPONSE_SOURCE_PROVENANCE_INVALID", "Response qualification differs from canonical source/event tuple")
                expected_eligibility = {
                    VerificationClassification.SUPPORTED: EvidenceEligibility.ELIGIBLE,
                    VerificationClassification.CONTRADICTED: EvidenceEligibility.CONTRADICTORY,
                    VerificationClassification.INSUFFICIENT: EvidenceEligibility.INSUFFICIENT,
                    VerificationClassification.UNCERTAIN: EvidenceEligibility.UNCERTAIN,
                    VerificationClassification.MIXED: EvidenceEligibility.UNCERTAIN,
                    VerificationClassification.SOURCE_UNAVAILABLE: EvidenceEligibility.SOURCE_UNAVAILABLE,
                }[result.assessment.classification]
                if qualification.eligibility != expected_eligibility:
                    self._fail(Gate.PHASE6, "RESPONSE_EVIDENCE_CLASSIFICATION_MISMATCH", "Evidence eligibility differs from post-controller classification")
                if arm == Arm.E6 and (
                    qualification.phase7_verification is not None
                    or qualification.verification_result_id is not None
                ):
                    self._fail(Gate.PHASE6, "POST_VERIFICATION_MISLABELED_AS_PHASE7", "E6 post-controller result appears in Phase 7 fields")
                if arm == Arm.E7:
                    p7_result = phase7_results.get(evidence_id)
                    if (
                        p7_result is None
                        or p7_result.assertion_id != qualification.assertion_id
                        or p7_result.snapshot_revision != qualification.reference.snapshot_revision
                        or p7_result.source_span_id != qualification.reference.source_span_id
                        or p7_result.exact_source_text != source.exact_text
                        or p7_result.source_status != source.status
                        or p7_result.assessment.classification != qualification.phase7_verification
                        or p7_result.verification_id != qualification.verification_result_id
                        or p7_result.verification_id == result.verification_id
                        or p7_result.run_id in event.verification_run_ids
                        or p7_result.executed_at > attempt.completed_at
                    ):
                        self._fail(Gate.PHASE6, "PHASE7_POSTCONTROLLER_SEPARATION_INVALID", "E7 Phase 7 and post-controller results are missing or conflated")
        except ContractFailure:
            raise
        except (ValueError, KeyError, LookupError) as exc:
            self._fail(Gate.SOURCE, "RESPONSE_SOURCE_RESOLUTION_FAILED", str(exc))

        planned_by_key = {item.claim_key: item for item in planned_claims}
        if len(planned_by_key) != len(planned_claims):
            self._fail(Gate.CLAIMS, "PLANNED_CLAIM_KEYS_DUPLICATED", "Synthetic plan has duplicate claim keys")
        claims_by_key = {item.claim_key: item for item in response.claims}
        excluded_by_key = {item.claim_key: item for item in response.excluded_claims}
        if (
            len(claims_by_key) != len(response.claims)
            or len(excluded_by_key) != len(response.excluded_claims)
            or set(claims_by_key) != set(planned_by_key)
            or not set(excluded_by_key).issubset(claims_by_key)
            or any(
                claims_by_key[key].verification_status == ClaimVerificationStatus.SUPPORTED
                for key in excluded_by_key
            )
        ):
            self._fail(Gate.CLAIMS, "RESPONSE_CLAIM_SET_INCOMPLETE", "Response claim keys do not match the frozen plan")

        citations_by_id = {item.citation_id: item for item in response.citations}
        verification_by_id = {item.verification_id: item for item in response.claim_verifications}
        if len(citations_by_id) != len(response.citations) or len(verification_by_id) != len(response.claim_verifications):
            self._fail(Gate.CLAIMS, "RESPONSE_CITATION_IDS_DUPLICATED", "Response repeats citation or verification IDs")
        for citation in response.citations:
            claim = next((item for item in response.claims if item.claim_id == citation.claim_id), None)
            qualification = qualifications.get(citation.evidence_id)
            verification = verification_by_id.get(citation.verification_result_id)
            if (
                claim is None
                or citation.citation_id not in claim.citation_ids
                or citation.answer_id != response.answer_id
                or qualification is None
                or citation.reference != qualification.reference
                or citation.exact_quote != qualification.exact_source_text
                or citation.source_status != SourceResolutionStatus.ACTIVE
                or verification is None
                or verification.answer_id != response.answer_id
                or verification.claim_id != claim.claim_id
                or verification.claim_key != claim.claim_key
                or verification.evidence_id != citation.evidence_id
                or verification.citation_status != citation.verification_status
                or verification.source_status != citation.source_status
                or verification.verifier.configuration_digest != settings.claim_verification_configuration_digest
                or verification.verifier.configuration_version != settings.configuration_version
                or citation.verifier.configuration_digest != settings.claim_verification_configuration_digest
                or citation.verifier.configuration_version != settings.configuration_version
            ):
                self._fail(Gate.CLAIMS, "RESPONSE_CITATION_BINDING_INVALID", "Citation, claim, verification, and source do not bind")
            expected_proposition_assessment = (
                qualification.phase7_verification or VerificationClassification.INSUFFICIENT
            )
            if verification.proposition_assessment != expected_proposition_assessment:
                self._fail(Gate.PHASE6, "POST_VERIFICATION_MISLABELED_AS_PHASE7", "Claim proposition assessment does not reflect Phase 7-only state")
        if (
            set(citations_by_id) != {item for claim in response.claims for item in claim.citation_ids}
            or len({item.verification_result_id for item in response.citations}) != len(response.citations)
            or len({item.citation_number for item in response.citations}) != len(response.citations)
        ):
            self._fail(Gate.CLAIMS, "RESPONSE_CITATION_SET_INCOMPLETE", "Claim citation references do not equal response citations")
        if set(verification_by_id) != {item.verification_result_id for item in response.citations}:
            self._fail(Gate.CLAIMS, "RESPONSE_VERIFICATION_SET_INCOMPLETE", "Every citation must have exactly one verification record")

        for claim_key, planned in planned_by_key.items():
            claim = claims_by_key[claim_key]
            excluded = excluded_by_key.get(claim_key)
            if excluded is not None and (
                excluded.claim_id != claim.claim_id
                or excluded.critical != claim.critical
                or excluded.text != claim.text
            ):
                self._fail(Gate.CLAIMS, "EXCLUDED_CLAIM_BINDING_INVALID", f"Excluded claim {claim_key} does not bind its claim")
            if len(set(claim.citation_ids)) != len(claim.citation_ids) or len(set(claim.verification_ids)) != len(claim.verification_ids):
                self._fail(Gate.CLAIMS, "CLAIM_REFERENCE_IDS_DUPLICATED", f"Claim {claim_key} repeats citation or verification IDs")
            claim_citations = [citations_by_id[item] for item in claim.citation_ids]
            claim_results = [
                verification_by_id[item.verification_result_id] for item in claim_citations
            ]
            if set(claim.verification_ids) != {item.verification_id for item in claim_results}:
                self._fail(Gate.CLAIMS, "CLAIM_VERIFICATION_SET_MISMATCH", f"Claim {claim_key} verification IDs do not reconcile")
            selected_qualifications = [qualifications[item.evidence_id] for item in claim_citations]
            groups = {item.source_group for item in selected_qualifications if item.eligibility == EvidenceEligibility.ELIGIBLE}
            enough = (
                len(selected_qualifications) >= planned.required_evidence_count
                and len(groups) >= planned.minimum_distinct_source_groups
                and set(planned.required_source_groups).issubset(groups)
            )
            per_item = [item.outcome for item in claim_results]
            for citation, verification, qualification in zip(
                claim_citations, claim_results, selected_qualifications, strict=True
            ):
                recomputed_status, recomputed_citation, _ = lexical_verify_claim(
                    planned,
                    claim.text,
                    qualification,
                    DeterministicLexicalVerifier(),
                )
                if (
                    verification.outcome != recomputed_status
                    or citation.verification_status != recomputed_citation
                ):
                    self._fail(Gate.CLAIMS, "CLAIM_CITATION_RECOMPUTE_MISMATCH", f"Claim {claim_key} citation does not recompute")
            related_qualifications = [
                item
                for item in qualifications.values()
                if item.assertion_id in planned.related_assertion_ids
            ]
            material_conflict = any(item.contradiction_detected for item in related_qualifications)
            material_uncertainty = any(item.uncertainty_present for item in related_qualifications)
            if not enough:
                expected_status = (
                    ClaimVerificationStatus.PARTIALLY_SUPPORTED
                    if per_item
                    else ClaimVerificationStatus.UNSUPPORTED
                )
            elif material_conflict or ClaimVerificationStatus.CONTRADICTED in per_item:
                expected_status = ClaimVerificationStatus.CONTRADICTED
            elif ClaimVerificationStatus.INVALID_CITATION in per_item:
                expected_status = ClaimVerificationStatus.INVALID_CITATION
            elif material_uncertainty or ClaimVerificationStatus.UNCERTAIN in per_item:
                expected_status = ClaimVerificationStatus.UNCERTAIN
            elif per_item and all(item == ClaimVerificationStatus.SUPPORTED for item in per_item):
                expected_status = ClaimVerificationStatus.SUPPORTED
            else:
                expected_status = ClaimVerificationStatus.UNSUPPORTED
            if claim.verification_status != expected_status:
                self._fail(Gate.CLAIMS, "CLAIM_STATUS_DOES_NOT_RECONCILE", f"Claim {claim_key} status differs from evidence/count rules")

        verified_count = sum(item.verification_status == CitationStatus.VERIFIED for item in response.citations)
        citation_count = len(response.citations)
        coverage = verified_count / citation_count if citation_count else 0.0
        invalid_count = max(
            sum(item.verification_status == CitationStatus.INVALID for item in response.citations),
            sum(item.verification_status == ClaimVerificationStatus.INVALID_CITATION for item in response.claims),
        )
        irrelevant_count = sum(item.verification_status == CitationStatus.IRRELEVANT for item in response.citations)
        unsupported_count = sum(item.verification_status == CitationStatus.UNSUPPORTED for item in response.citations)
        contradicted_count = sum(item.verification_status == CitationStatus.CONTRADICTED for item in response.citations)
        threshold_passed = coverage >= settings.citation_coverage_threshold and verified_count > 0
        citation_assessment = response.citation_assessment
        if (
            citation_assessment.citation_count != citation_count
            or citation_assessment.verified_count != verified_count
            or citation_assessment.invalid_count != invalid_count
            or citation_assessment.irrelevant_count != irrelevant_count
            or citation_assessment.unsupported_count != unsupported_count
            or citation_assessment.contradicted_count != contradicted_count
            or not math.isclose(citation_assessment.citation_coverage, coverage, abs_tol=1e-12)
            or citation_assessment.passed != threshold_passed
        ):
            self._fail(Gate.CLAIMS, "CITATION_ASSESSMENT_INCONSISTENT", "Citation counts, coverage, or frozen threshold do not reconcile")

        statuses = [item.verification_status for item in response.claims]
        supported = sum(item == ClaimVerificationStatus.SUPPORTED for item in statuses)
        partial = sum(item == ClaimVerificationStatus.PARTIALLY_SUPPORTED for item in statuses)
        unsupported = sum(item == ClaimVerificationStatus.UNSUPPORTED for item in statuses)
        contradicted = sum(item == ClaimVerificationStatus.CONTRADICTED for item in statuses)
        uncertain = sum(item == ClaimVerificationStatus.UNCERTAIN for item in statuses)
        missing_keys = sorted(item.claim_key for item in response.claims if item.verification_status != ClaimVerificationStatus.SUPPORTED)
        grounding = response.grounding
        grounding_passed = supported == len(planned_by_key) and not missing_keys
        if (
            grounding.required_claim_count != len(planned_by_key)
            or grounding.supported_claim_count != supported
            or grounding.partially_supported_claim_count != partial
            or grounding.unsupported_claim_count != unsupported
            or grounding.contradicted_claim_count != contradicted
            or grounding.uncertain_claim_count != uncertain
            or sorted(grounding.missing_claim_keys) != missing_keys
            or grounding.passed != grounding_passed
        ):
            self._fail(Gate.CLAIMS, "GROUNDING_ASSESSMENT_INCONSISTENT", "Grounding counts do not reconcile with claim outcomes")

        all_critical_citations_verified = all(
            not claim.critical
            or (
                claim.verification_status == ClaimVerificationStatus.SUPPORTED
                and bool(claim.citation_ids)
                and all(citations_by_id[citation_id].verification_status == CitationStatus.VERIFIED for citation_id in claim.citation_ids)
            )
            for claim in response.claims
        )
        release_eligible = (
            attempt.decision == "ANSWER"
            and grounding.passed
            and citation_assessment.passed
            and all_critical_citations_verified
            and all(qualifications[citation.evidence_id].eligibility == EvidenceEligibility.ELIGIBLE for citation in response.citations)
        )
        expected_outcome = (
            AnswerOutcome.ANSWER_RELEASED
            if release_eligible
            else AnswerOutcome.VERIFICATION_FAILED
            if invalid_count or any(item.outcome == ClaimVerificationStatus.INVALID_CITATION for item in response.claim_verifications)
            else AnswerOutcome.ABSTAINED
        )
        if response.outcome != expected_outcome:
            self._fail(Gate.RELEASE, "RESPONSE_OUTCOME_INCONSISTENT", "Response outcome disagrees with validated gates")
        return SyntheticResponseConformance(
            arm=arm,
            phase7_run_id=attempt.run_id,
            phase7_source_verification_status=attempt.source_verification_status,
            post_controller_event_id=event.event_id,
            effective_settings_digest=settings.digest,
            response_schema_valid=True,
            evidence_provenance_valid=True,
            claim_set_complete=True,
            citation_bindings_complete=True,
            citation_threshold_valid=True,
            grounding_counts_valid=True,
            abstention_semantics_valid=True,
            phase8_release_eligible=release_eligible,
            synthetic_outcome=response.outcome.value,
        )

    @staticmethod
    def _expected_phase7_mode(arm: Arm) -> tuple[AGRAControllerMode, AGRASourceVerificationMode]:
        if arm == Arm.E6:
            return AGRAControllerMode.WITHOUT_SOURCE_VERIFICATION, AGRASourceVerificationMode.DISABLED_ABLATION
        return AGRAControllerMode.WITH_SOURCE_VERIFICATION, AGRASourceVerificationMode.ENABLED

    @staticmethod
    def _reference_key(reference: AGRAEvidenceReference) -> tuple:
        return (
            reference.snapshot_revision,
            reference.document_id,
            reference.chunk_id,
            reference.source_span_id,
            reference.start_char,
            reference.end_char,
            reference.original_start_offset,
            reference.original_end_offset,
            reference.evidence_id,
            reference.assertion_id,
        )

    @staticmethod
    def _result_key(result: EvidenceVerificationResult) -> tuple:
        return (
            result.snapshot_revision,
            result.document_id,
            result.chunk_id,
            result.source_span_id,
            result.start_char,
            result.end_char,
            result.original_start_offset,
            result.original_end_offset,
            result.evidence_id,
            result.assertion_id,
        )

    @staticmethod
    def _validate_assertion_bindings(arm: Arm, plan, handoff: AGRAAnswerReadyHandoff, fixture: PairFixture) -> None:
        witness = {item.relation_key: item for item in handoff.witness.obligations}
        for relation in plan.relations:
            obligation = witness.get(relation.relation_key)
            if obligation is None or not obligation.relation_assertion_ids:
                raise ContractFailure(Gate.HANDOFF_PLAN, "ASSERTION_BINDING_MISSING", f"{arm} relation has no assertion")
            for assertion_id in obligation.relation_assertion_ids:
                assertion = fixture.assertion_bindings.get(assertion_id)
                if (
                    assertion is None
                    or assertion.snapshot_revision != plan.snapshot_revision
                    or assertion.predicate.casefold() != relation.predicate.casefold()
                    or assertion.qualifiers != relation.qualifiers
                ):
                    raise ContractFailure(Gate.HANDOFF_PLAN, "ASSERTION_BINDING_INVALID", f"{arm} assertion differs from plan")
                entities = {item.entity_key: item for item in plan.entities}
                subject, obj = entities[relation.subject_key], entities[relation.object_key]
                if assertion.subject.casefold() not in {
                    subject.canonical_name.casefold(), *(x.casefold() for x in subject.aliases)
                } or assertion.object.casefold() not in {
                    obj.canonical_name.casefold(), *(x.casefold() for x in obj.aliases)
                }:
                    raise ContractFailure(Gate.HANDOFF_PLAN, "ASSERTION_ENDPOINT_INVALID", f"{arm} assertion endpoints differ")
            if relation.assertion_id is not None and relation.assertion_id not in obligation.relation_assertion_ids:
                raise ContractFailure(Gate.HANDOFF_PLAN, "PLAN_ASSERTION_NOT_IN_WITNESS", f"{arm} plan assertion is absent")

    @staticmethod
    def _validate_pair_matching(fixture: PairFixture, phase7: dict) -> None:
        manifest = fixture.manifest
        a, b = fixture.attempts[Arm.E6], fixture.attempts[Arm.E7]
        if (
            a.query_id != b.query_id
            or a.snapshot_revision != b.snapshot_revision
            or a.candidate_stream_digest != b.candidate_stream_digest
            or a.candidate_stream != b.candidate_stream
            or a.budget_digest != b.budget_digest
            or a.run_id == b.run_id
        ):
            raise ContractFailure(Gate.IDENTITY, "PAIR_NOT_MATCHED", "E6/E7 pair identities or streams differ")
        for arm in (Arm.E6, Arm.E7):
            request = phase7[arm][0]
            if request.plans:
                selected = next((item for item in request.plans if item.plan_id == manifest.plan_id), None)
                if selected is None or selected.snapshot_revision != manifest.snapshot_revision:
                    raise ContractFailure(Gate.IDENTITY, "PAIR_PLAN_MISMATCH", f"{arm} plan/snapshot differs")

    @staticmethod
    def _fail(gate: Gate, code: str, message: str) -> None:
        raise ContractFailure(gate, code, message)
