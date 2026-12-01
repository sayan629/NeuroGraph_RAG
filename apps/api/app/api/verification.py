from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request

from app.db.verification_store import VerificationConflict, VerificationNotFound
from app.schemas.verification import (
    EvidenceVerificationRequest,
    EvidenceVerificationResult,
    RelationSupportAssessment,
    RelationVerificationHistory,
    VerificationBatchRequest,
    VerificationBatchResult,
    VerificationConfigResponse,
    VerificationHealthResponse,
    VerificationHistoryPage,
)
from app.services.verification import (
    VerificationLimitExceeded,
    VerificationService,
    VerificationUnavailable,
)

router = APIRouter(prefix="/api/v1/verification", tags=["verification"])


def get_verification(request: Request) -> VerificationService:
    service = cast(VerificationService | None, getattr(request.app.state, "verification", None))
    if service is None:
        raise HTTPException(503, "PostgreSQL-backed verification is unavailable")
    return service


Service = Annotated[VerificationService, Depends(get_verification)]
IdempotencyKey = Annotated[
    str | None, Header(alias="Idempotency-Key", min_length=1, max_length=128)
]


@router.get("/health", response_model=VerificationHealthResponse)
def verification_health(request: Request) -> VerificationHealthResponse:
    service = getattr(request.app.state, "verification", None)
    connections = getattr(request.app.state, "connections", None)
    database_probe = getattr(connections, "probes", {}).get("database")
    if service is None or database_probe is None:
        return VerificationHealthResponse(status="unavailable")
    try:
        database_probe()
    except Exception:
        return VerificationHealthResponse(status="unavailable")
    return VerificationHealthResponse(status="healthy")


@router.get("/config", response_model=VerificationConfigResponse)
def verification_config(service: Service) -> VerificationConfigResponse:
    return VerificationConfigResponse.model_validate(service.configuration_response())


@router.post("/evidence", response_model=EvidenceVerificationResult)
def verify_evidence(
    payload: EvidenceVerificationRequest, service: Service
) -> EvidenceVerificationResult:
    try:
        return service.verify_evidence(payload)
    except VerificationNotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    except VerificationConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except VerificationUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc


@router.post("/relations/{relation_id}", response_model=RelationSupportAssessment)
def verify_relation(
    relation_id: UUID,
    service: Service,
    idempotency_key: IdempotencyKey = None,
) -> RelationSupportAssessment:
    try:
        return service.verify_relation(relation_id, idempotency_key=idempotency_key)
    except VerificationNotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    except VerificationConflict as exc:
        raise HTTPException(409, str(exc)) from exc
    except VerificationLimitExceeded as exc:
        raise HTTPException(422, str(exc)) from exc
    except VerificationUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc


@router.post("/batch", response_model=VerificationBatchResult)
def verify_batch(payload: VerificationBatchRequest, service: Service) -> VerificationBatchResult:
    try:
        return service.verify_batch(payload)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except VerificationUnavailable as exc:
        raise HTTPException(503, str(exc)) from exc


@router.get("/relations/{relation_id}", response_model=RelationVerificationHistory)
def relation_history(
    relation_id: UUID,
    service: Service,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> RelationVerificationHistory:
    if limit > service.settings.max_page_size:
        raise HTTPException(422, "limit exceeds the configured maximum")
    try:
        if service.store.assertion(relation_id) is None:
            raise VerificationNotFound("Relation assertion was not found")
        items, total = service.store.get_result_page(relation_id, limit=limit, offset=offset)
        latest = service.store.latest_assessment(relation_id)
    except VerificationNotFound as exc:
        raise HTTPException(404, str(exc)) from exc
    return RelationVerificationHistory(
        latest_assessment=latest,
        history=VerificationHistoryPage(items=items, total=total, limit=limit, offset=offset),
    )


@router.get("/{verification_id}", response_model=EvidenceVerificationResult)
def get_verification_result(verification_id: UUID, service: Service) -> EvidenceVerificationResult:
    result = service.store.result(verification_id)
    if result is None:
        raise HTTPException(404, "Verification result was not found")
    return result
