from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool

from app.core.answer_config import AnswerSettings
from app.db.answer_store import AnswerNotFound, AnswerStore
from app.schemas.answers import (
    AnswerCitationPage,
    AnswerClaimPage,
    AnswerConfigResponse,
    AnswerGenerationRequest,
    AnswerHealthResponse,
    AnswerPage,
    AnswerResponse,
    AnswerTraceResponse,
    AnswerVerifyRequest,
    AnswerVerifyResponse,
)
from app.services.answer_execution import AnswerExecutionService

router = APIRouter(prefix="/api/v1/answers", tags=["answers"])


def get_service(request: Request) -> AnswerExecutionService:
    service = cast(
        AnswerExecutionService | None, getattr(request.app.state, "answer_service", None)
    )
    if service is None:
        raise HTTPException(503, "PostgreSQL-backed answer service is unavailable")
    return service


def get_store(request: Request) -> AnswerStore:
    store = cast(AnswerStore | None, getattr(request.app.state, "answer_store", None))
    if store is None:
        raise HTTPException(503, "PostgreSQL-backed answer history is unavailable")
    return store


Service = Annotated[AnswerExecutionService, Depends(get_service)]
Store = Annotated[AnswerStore, Depends(get_store)]


@router.post("/generate", response_model=AnswerResponse)
async def generate_answer(
    body: AnswerGenerationRequest,
    service: Service,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key", max_length=128)] = None,
):
    try:
        return await run_in_threadpool(service.generate, body.agra_run_id, idempotency_key)
    except LookupError as exc:
        raise HTTPException(404, "AGRA run was not found") from exc


@router.post("/verify", response_model=AnswerVerifyResponse)
async def verify_answer(body: AnswerVerifyRequest, service: Service):
    try:
        return await run_in_threadpool(service.verify, body.answer_id)
    except AnswerNotFound as exc:
        raise HTTPException(404, "Answer was not found") from exc


@router.get("/config", response_model=AnswerConfigResponse)
def get_config():
    return AnswerConfigResponse.model_validate(AnswerSettings().configuration_response())


@router.get("/health", response_model=AnswerHealthResponse)
def health(request: Request):
    store = getattr(request.app.state, "answer_store", None)
    if store is None:
        return AnswerHealthResponse(
            status="unavailable", provider_available=AnswerSettings().provider_available
        )
    try:
        store.engine.connect().close()
    except Exception:
        return AnswerHealthResponse(
            status="unavailable", provider_available=AnswerSettings().provider_available
        )
    return AnswerHealthResponse(
        status="healthy", provider_available=AnswerSettings().provider_available
    )


@router.get("", response_model=AnswerPage)
def list_answers(
    store: Store,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return store.list(limit, offset)


@router.get("/{answer_id}", response_model=AnswerResponse)
def get_answer(answer_id: UUID, store: Store):
    try:
        return store.get(answer_id)
    except AnswerNotFound as exc:
        raise HTTPException(404, "Answer was not found") from exc


@router.get("/{answer_id}/claims", response_model=AnswerClaimPage)
def get_claims(answer_id: UUID, store: Store):
    try:
        return store.claims(answer_id)
    except AnswerNotFound as exc:
        raise HTTPException(404, "Answer was not found") from exc


@router.get("/{answer_id}/citations", response_model=AnswerCitationPage)
def get_citations(answer_id: UUID, store: Store):
    try:
        return store.citations(answer_id)
    except AnswerNotFound as exc:
        raise HTTPException(404, "Answer was not found") from exc


@router.get("/{answer_id}/trace", response_model=AnswerTraceResponse)
def get_trace(answer_id: UUID, store: Store):
    try:
        return store.trace(answer_id)
    except AnswerNotFound as exc:
        raise HTTPException(404, "Answer was not found") from exc
