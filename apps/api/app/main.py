import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import cast
from uuid import uuid4

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.middleware.base import RequestResponseEndpoint

from app.api.agra import router as agra_router
from app.api.answers import router as answers_router
from app.api.graph import router as graph_router
from app.api.health import router
from app.api.retrieval import router as retrieval_router
from app.api.verification import router as verification_router
from app.core.agra_config import AGRASettings
from app.core.answer_config import AnswerSettings
from app.core.config import Settings
from app.core.graph_config import GraphSettings
from app.core.logging import configure_logging
from app.core.retrieval_config import RetrievalSettings
from app.core.verification_config import VerificationSettings
from app.db.agra_store import AGRAStore
from app.db.answer_store import AnswerStore
from app.db.connections import Connections
from app.db.document_store import DocumentStore
from app.db.graph_store import GraphProjectionStore
from app.db.vector_store import QdrantStore
from app.db.verification_store import VerificationStore
from app.services.agra_controller import AGRAControllerService
from app.services.answer_execution import AnswerExecutionService
from app.services.answer_generation import (
    GenerationProvider,
    OpenAICompatibleGenerationProvider,
    UnavailableGenerationProvider,
)
from app.services.answer_pipeline import AnswerSourceResolver
from app.services.embeddings import SentenceTransformerEmbeddings
from app.services.graph import GraphBuildService
from app.services.graph_queries import GraphQueryService
from app.services.retrieval import RetrievalService
from app.services.source_resolution import CanonicalSourceResolver
from app.services.verification import VerificationService, VerificationUnavailable

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings if settings is not None else Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging()
        connections = Connections(config)
        app.state.connections = connections
        try:
            profile = RetrievalSettings()
            app.state.retrieval = None
            app.state.graph_builder = None
            app.state.graph_queries = None
            app.state.verification = None
            app.state.agra_controller = None
            app.state.agra_store = None
            app.state.answer_service = None
            app.state.answer_store = None
            answer_settings = AnswerSettings()
            app.state.answer_settings = answer_settings
            if connections.engine is not None:
                document_store = DocumentStore(connections.engine)
                graph_projection = GraphProjectionStore(
                    connections.neo4j_driver, connections.engine
                )
                app.state.graph_builder = GraphBuildService(
                    connections.engine, document_store, graph_projection, GraphSettings()
                )
                app.state.graph_queries = GraphQueryService(
                    connections.engine, document_store, graph_projection
                )
                vector_store = (
                    QdrantStore(connections.qdrant, profile.embedding)
                    if connections.qdrant is not None
                    else None
                )
                app.state.retrieval = RetrievalService(
                    DocumentStore(connections.engine),
                    vector_store,
                    SentenceTransformerEmbeddings(profile.embedding),
                    profile,
                )
                app.state.agra_store = AGRAStore(connections.engine)
                answer_store = AnswerStore(connections.engine)
                verification_store = VerificationStore(connections.engine)
                answer_source_resolver = AnswerSourceResolver(connections.engine)
                provider = (
                    OpenAICompatibleGenerationProvider(
                        base_url=answer_settings.base_url or "",
                        model=answer_settings.model or "",
                        api_key=answer_settings.api_key,
                    )
                    if answer_settings.provider_available
                    else UnavailableGenerationProvider()
                )
                configured_provider = cast(GenerationProvider, provider)
                app.state.answer_store = answer_store
                app.state.answer_service = AnswerExecutionService(
                    agra_store=app.state.agra_store,
                    answer_store=answer_store,
                    verification_store=verification_store,
                    source_resolver=answer_source_resolver,
                    provider=configured_provider,
                    settings=answer_settings,
                )
                app.state.answer_provider = provider
                try:
                    app.state.verification = VerificationService(
                        VerificationStore(connections.engine),
                        CanonicalSourceResolver(connections.engine),
                        VerificationSettings(),
                    )
                except VerificationUnavailable as exc:
                    logger.error(
                        "verification_service_unavailable",
                        extra={"error_type": type(exc).__name__},
                    )
                app.state.agra_controller = AGRAControllerService(
                    settings=AGRASettings(),
                    retrieval=app.state.retrieval,
                    graph=app.state.graph_queries,
                    verification=app.state.verification,
                )
            logger.info("api_started")
            yield
        finally:
            verification = getattr(app.state, "verification", None)
            if verification is not None:
                verification.close()
            answer_provider = getattr(app.state, "answer_provider", None)
            if answer_provider is not None and hasattr(answer_provider, "close"):
                answer_provider.close()
            connections.close()

    app = FastAPI(title="NeuroGraph-RAG API", version="0.1.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Accept", "Content-Type", "Idempotency-Key"],
        expose_headers=["X-Request-ID"],
    )

    @app.middleware("http")
    async def request_identity(request: Request, call_next: RequestResponseEndpoint) -> Response:
        request.state.request_id = uuid4().hex
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        logger.info(
            "request_completed",
            extra={
                "request_id": request.state.request_id,
                "status_code": response.status_code,
            },
        )
        return response

    @app.exception_handler(OperationalError)
    async def database_error(request: Request, exc: OperationalError) -> JSONResponse:
        logger.warning(
            "database_unavailable",
            extra={
                "request_id": request.state.request_id,
                "error_type": type(exc).__name__,
            },
        )
        return JSONResponse(status_code=503, content={"detail": "PostgreSQL is unavailable"})

    @app.exception_handler(Exception)
    async def internal_error(_request: Request, exc: Exception) -> JSONResponse:
        request_id = getattr(_request.state, "request_id", "unavailable")
        logger.error(
            "unexpected_error", extra={"request_id": request_id, "error_type": type(exc).__name__}
        )
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
            headers={"X-Request-ID": request_id},
        )

    app.include_router(router)
    app.include_router(router, prefix="/api/v1")
    app.include_router(retrieval_router)
    app.include_router(graph_router)
    app.include_router(verification_router)
    app.include_router(agra_router)
    app.include_router(answers_router)
    return app


app = create_app()
