from uuid import UUID

from sqlalchemy import Engine, func, insert, select
from sqlalchemy.exc import IntegrityError

from app.models.documents import (
    answer_citations,
    answer_claim_evidence,
    answer_claim_verifications,
    answer_claims,
    answer_evidence,
    answer_trace_events,
    generated_answers,
)
from app.schemas.answers import (
    AnswerCitationPage,
    AnswerClaim,
    AnswerClaimPage,
    AnswerPage,
    AnswerResponse,
    AnswerSummary,
    AnswerTraceEvent,
    AnswerTraceResponse,
    ClaimCitation,
)
from app.services.documents import stable_id


class AnswerNotFound(LookupError):
    pass


class AnswerStore:
    """Append-only Phase 8 response snapshots and normalized audit indexes."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def save(
        self,
        response: AnswerResponse,
        evidence_items: list[dict],
        *,
        idempotency_key: str | None = None,
    ) -> AnswerResponse:
        if idempotency_key is not None:
            previous = self.get_by_idempotency_key(idempotency_key)
            if previous is not None:
                return previous
        try:
            with self.engine.begin() as conn:
                conn.execute(
                    insert(generated_answers).values(
                        answer_id=response.answer_id,
                        idempotency_key=idempotency_key,
                        agra_run_id=response.agra_run_id,
                        snapshot_revision=response.snapshot_revision,
                        outcome=response.outcome.value,
                        query=response.query,
                        answer_text=response.answer_text,
                        response_data=response.model_dump(mode="json"),
                        generation_metadata=(
                            response.generation.model_dump(mode="json")
                            if response.generation
                            else None
                        ),
                        verifier_metadata=response.verifier.model_dump(mode="json"),
                        grounding_assessment=response.grounding.model_dump(mode="json"),
                        citation_assessment=response.citation_assessment.model_dump(mode="json"),
                        created_at=response.created_at,
                    )
                )
                if response.claims:
                    conn.execute(
                        insert(answer_claims),
                        [
                            {
                                "claim_id": item.claim_id,
                                "answer_id": response.answer_id,
                                "claim_key": item.claim_key,
                                "claim_data": item.model_dump(mode="json"),
                            }
                            for item in response.claims
                        ],
                    )
                for item in evidence_items:
                    ref = item["reference"]
                    conn.execute(
                        insert(answer_evidence).values(
                            record_id=stable_id(
                                "answer-evidence-row", response.answer_id, item["evidence_id"]
                            ),
                            evidence_id=item["evidence_id"],
                            answer_id=response.answer_id,
                            snapshot_revision=ref.snapshot_revision,
                            document_id=ref.document_id,
                            chunk_id=ref.chunk_id,
                            source_span_id=ref.source_span_id,
                            start_char=ref.start_char,
                            end_char=ref.end_char,
                            original_start_offset=ref.original_start_offset,
                            original_end_offset=ref.original_end_offset,
                            graph_evidence_id=ref.evidence_id,
                            assertion_id=ref.assertion_id,
                            source_group=item.get("source_group"),
                            eligibility=(
                                item.get("eligibility", "ELIGIBLE").value
                                if hasattr(item.get("eligibility"), "value")
                                else item.get("eligibility", "ELIGIBLE")
                            ),
                            evidence_data={
                                "reference": ref.model_dump(mode="json"),
                                "verification_result_id": (
                                    str(item["verification_result_id"])
                                    if item.get("verification_result_id")
                                    else None
                                ),
                            },
                        )
                    )
                for claim in response.claims:
                    for citation in (
                        item for item in response.citations if item.claim_id == claim.claim_id
                    ):
                        conn.execute(
                            insert(answer_claim_evidence).values(
                                answer_id=response.answer_id,
                                claim_id=claim.claim_id,
                                evidence_id=citation.evidence_id,
                            )
                        )
                        conn.execute(
                            insert(answer_citations).values(
                                citation_id=citation.citation_id,
                                answer_id=response.answer_id,
                                claim_id=citation.claim_id,
                                evidence_id=citation.evidence_id,
                                citation_data=citation.model_dump(mode="json"),
                            )
                        )
                if response.claim_verifications:
                    conn.execute(
                        insert(answer_claim_verifications),
                        [
                            {
                                "verification_id": item.verification_id,
                                "answer_id": response.answer_id,
                                "claim_id": item.claim_id,
                                "evidence_id": item.evidence_id,
                                "result_data": item.model_dump(mode="json"),
                                "executed_at": item.executed_at,
                            }
                            for item in response.claim_verifications
                        ],
                    )
                trace_types = [
                    "handoff_validated",
                    "evidence_qualified",
                    "claims_planned",
                    "generation_completed",
                    "claim_verification_completed",
                    "answer_decided",
                ]
                for sequence, event_type in enumerate(trace_types):
                    conn.execute(
                        insert(answer_trace_events).values(
                            event_id=stable_id("answer-trace", response.answer_id, sequence),
                            answer_id=response.answer_id,
                            sequence=sequence,
                            event_type=event_type,
                            status=(
                                "completed"
                                if response.outcome.value == "ANSWER_RELEASED"
                                else response.outcome.value.lower()
                            ),
                            details={"outcome": response.outcome.value},
                            created_at=response.created_at,
                        )
                    )
        except IntegrityError:
            if idempotency_key is None:
                raise
            previous = self.get_by_idempotency_key(idempotency_key)
            if previous is None:
                raise
            return previous
        return response

    def get_by_idempotency_key(self, idempotency_key: str) -> AnswerResponse | None:
        with self.engine.connect() as conn:
            payload = conn.scalar(
                select(generated_answers.c.response_data).where(
                    generated_answers.c.idempotency_key == idempotency_key
                )
            )
        return AnswerResponse.model_validate(payload) if payload else None

    def record_reverification(self, answer_id: UUID, results, outcome: str, verified_at) -> None:
        """Append a verification attempt without changing the immutable answer snapshot."""
        with self.engine.begin() as conn:
            current = conn.scalar(
                select(func.coalesce(func.max(answer_trace_events.c.sequence), -1)).where(
                    answer_trace_events.c.answer_id == answer_id
                )
            )
            for result in results:
                conn.execute(
                    insert(answer_claim_verifications).values(
                        verification_id=result.verification_id,
                        answer_id=answer_id,
                        claim_id=result.claim_id,
                        evidence_id=result.evidence_id,
                        result_data=result.model_dump(mode="json"),
                        executed_at=result.executed_at,
                    )
                )
            sequence = int(current or 0) + 1
            conn.execute(
                insert(answer_trace_events).values(
                    event_id=stable_id("answer-reverify-trace", answer_id, verified_at),
                    answer_id=answer_id,
                    sequence=sequence,
                    event_type="answer_reverified",
                    status=outcome.lower(),
                    details={
                        "outcome": outcome,
                        "verification_result_count": len(results),
                    },
                    created_at=verified_at,
                )
            )

    def get(self, answer_id: UUID) -> AnswerResponse:
        with self.engine.connect() as conn:
            row = conn.scalar(
                select(generated_answers.c.response_data).where(
                    generated_answers.c.answer_id == answer_id
                )
            )
        if row is None:
            raise AnswerNotFound(str(answer_id))
        return AnswerResponse.model_validate(row)

    def list(self, limit: int, offset: int) -> AnswerPage:
        with self.engine.connect() as conn:
            total = int(conn.scalar(select(func.count()).select_from(generated_answers)) or 0)
            rows = conn.execute(
                select(generated_answers)
                .order_by(
                    generated_answers.c.created_at.desc(), generated_answers.c.answer_id.desc()
                )
                .limit(limit)
                .offset(offset)
            ).mappings()
        return AnswerPage(
            items=[
                AnswerSummary(
                    answer_id=row["answer_id"],
                    agra_run_id=row["agra_run_id"],
                    outcome=row["outcome"],
                    query=row["query"],
                    snapshot_revision=row["snapshot_revision"],
                    claim_count=len(row["response_data"].get("claims", [])),
                    citation_count=len(row["response_data"].get("citations", [])),
                    created_at=row["created_at"],
                )
                for row in rows
            ],
            total=total,
            limit=limit,
            offset=offset,
        )

    def claims(self, answer_id: UUID) -> AnswerClaimPage:
        self.get(answer_id)
        with self.engine.connect() as conn:
            payloads = conn.scalars(
                select(answer_claims.c.claim_data)
                .where(answer_claims.c.answer_id == answer_id)
                .order_by(answer_claims.c.claim_key)
            ).all()
        return AnswerClaimPage(
            answer_id=answer_id,
            items=[AnswerClaim.model_validate(item) for item in payloads],
        )

    def citations(self, answer_id: UUID) -> AnswerCitationPage:
        self.get(answer_id)
        with self.engine.connect() as conn:
            payloads = conn.scalars(
                select(answer_citations.c.citation_data)
                .where(answer_citations.c.answer_id == answer_id)
                .order_by(answer_citations.c.citation_id)
            ).all()
        return AnswerCitationPage(
            answer_id=answer_id,
            items=[ClaimCitation.model_validate(item) for item in payloads],
        )

    def trace(self, answer_id: UUID) -> AnswerTraceResponse:
        self.get(answer_id)
        with self.engine.connect() as conn:
            rows = conn.execute(
                select(answer_trace_events)
                .where(answer_trace_events.c.answer_id == answer_id)
                .order_by(answer_trace_events.c.sequence)
            ).mappings()
        return AnswerTraceResponse(
            answer_id=answer_id,
            events=[
                AnswerTraceEvent(
                    sequence=row["sequence"],
                    event_type=row["event_type"],
                    status=row["status"],
                    details=row["details"],
                    created_at=row["created_at"],
                )
                for row in rows
            ],
        )
