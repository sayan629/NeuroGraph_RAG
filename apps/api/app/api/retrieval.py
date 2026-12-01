import logging
from typing import Annotated, Literal, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.types import Message

from app.db.document_store import DocumentConflict
from app.db.vector_store import VectorUnavailable
from app.schemas.retrieval import DocumentSummary, SearchRequest, SearchResponse
from app.services.documents import InvalidDocument, extract_document
from app.services.embeddings import EmbeddingUnavailable
from app.services.retrieval import RetrievalService, UnknownSnapshot

router = APIRouter(prefix="/api/v1", tags=["retrieval"])
logger = logging.getLogger(__name__)
Method = Literal["dense", "sparse", "hybrid"]
Corpus = Annotated[str, Query(min_length=1, max_length=128, pattern=r"^[a-zA-Z0-9_-]+$")]


def get_retrieval(request: Request) -> RetrievalService:
    service = cast(RetrievalService | None, request.app.state.retrieval)
    if service is None:
        raise HTTPException(503, "PostgreSQL is required for retrieval")
    return service


Service = Annotated[RetrievalService, Depends(get_retrieval)]


@router.post(
    "/documents/upload",
    status_code=201,
    openapi_extra={
        "requestBody": {
            "required": True,
            "content": {
                "multipart/form-data": {
                    "schema": {
                        "type": "object",
                        "required": ["files"],
                        "properties": {
                            "files": {
                                "type": "array",
                                "items": {"type": "string", "format": "binary"},
                            }
                        },
                    }
                }
            },
        }
    },
)
async def upload(
    request: Request, service: Service, corpus: Corpus = "local"
) -> list[DocumentSummary]:
    content_type = request.headers.get("content-type", "").partition(";")[0].strip().lower()
    if content_type != "multipart/form-data":
        raise HTTPException(415, "Use multipart/form-data")
    max_body = service.config.max_batch_bytes + 65536
    received = 0

    async def limited_receive() -> Message:
        nonlocal received
        message = await request.receive()
        if message["type"] == "http.request":
            received += len(message.get("body", b""))
            if received > max_body:
                raise HTTPException(413, "Upload batch exceeds the request size limit")
        return message

    limited = Request(request.scope, receive=limited_receive)
    async with limited.form(max_files=service.config.max_files, max_fields=0) as form:
        uploads = form.getlist("files")
        if not uploads or len(uploads) != len(form.multi_items()):
            raise HTTPException(422, "Provide one or more files in the files field")
        total = 0
        batch = []
        for value in uploads:
            if not isinstance(value, UploadFile) or not value.filename:
                raise HTTPException(422, "A named upload is required")
            raw = await value.read(service.config.max_file_bytes + 1)
            total += len(raw)
            if len(raw) > service.config.max_file_bytes or total > service.config.max_batch_bytes:
                raise HTTPException(413, "Upload exceeds the configured limit")
            try:
                doc = await run_in_threadpool(
                    extract_document, value.filename, raw, service.config.max_file_bytes
                )
            except InvalidDocument as exc:
                logger.info(
                    "extraction_rejected",
                    extra={
                        "request_id": request.state.request_id,
                        "error_type": type(exc).__name__,
                    },
                )
                raise HTTPException(422, str(exc)) from exc
            batch.append((doc, raw))
    try:
        return await run_in_threadpool(
            service.documents.publish,
            corpus,
            batch,
            service.config.chunking,
            service.config.max_snapshot_chunks,
        )
    except (DocumentConflict, InvalidDocument) as exc:
        raise HTTPException(409, str(exc)) from exc


@router.get("/documents")
def list_documents(
    service: Service,
    snapshot_revision: UUID | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[DocumentSummary]:
    return service.documents.summaries(snapshot_revision, limit=limit, offset=offset)


@router.get("/documents/{document_id}")
def get_document(
    document_id: UUID,
    service: Service,
    snapshot_revision: UUID,
) -> DocumentSummary:
    rows = service.documents.summaries(snapshot_revision, document_id)
    if not rows:
        raise HTTPException(404, "Document revision not found")
    return rows[0]


@router.delete(
    "/documents/{document_id}", status_code=204, responses={202: {"description": "Cleanup pending"}}
)
def delete_document(document_id: UUID, request: Request, service: Service) -> Response:
    found, cleaned = service.delete(document_id)
    if not found:
        raise HTTPException(404, "Document not found")
    graph_builder = getattr(request.app.state, "graph_builder", None)
    graph_cleaned = True
    if graph_builder is not None:
        graph_cleaned = graph_builder.retry_document_projection(document_id)
    return Response(status_code=204 if cleaned and graph_cleaned else 202)


@router.get("/retrieval/config")
def configuration(service: Service) -> dict:
    config = service.config
    return {
        "embedding": config.embedding.identity(),
        "chunking": config.chunking.model_dump(),
        "max_top_k": config.max_top_k,
        "bm25": {"k1": config.bm25_k1, "b": config.bm25_b, "method": "lucene"},
        "rrf": {"k": config.rrf_k, "candidate_depth": config.candidate_depth},
    }


@router.post("/retrieval/{method}")
def search(method: Method, payload: SearchRequest, service: Service) -> SearchResponse:
    if payload.top_k > service.config.max_top_k:
        raise HTTPException(422, "top_k exceeds the configured maximum")
    if method == "sparse" and payload.score_threshold is not None:
        raise HTTPException(422, "score_threshold applies only to dense candidates")
    try:
        hits, warnings = service.search(method, payload)
    except UnknownSnapshot as exc:
        raise HTTPException(404, str(exc)) from exc
    except (EmbeddingUnavailable, VectorUnavailable) as exc:
        raise HTTPException(503, "Dense retrieval is unavailable") from exc
    return SearchResponse(results=hits, warnings=warnings)
