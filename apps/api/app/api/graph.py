import logging
from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool

from app.core.graph_config import GraphSettings
from app.db.graph_store import Neo4jUnavailable
from app.schemas.graph import (
    EntityMention,
    GraphBuildJob,
    GraphEntity,
    GraphRelation,
    GraphTraversalResult,
)
from app.services.graph import GraphBuildService, UnknownGraphSnapshot
from app.services.graph_queries import GraphEvidenceUnavailable, GraphQueryService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/graph", tags=["graph"])
PageLimit = Annotated[int, Query(ge=1, le=500)]
PageOffset = Annotated[int, Query(ge=0)]


def validate_page_size(limit: int) -> None:
    if limit > GraphSettings().max_page_size:
        raise HTTPException(422, "Page size exceeds configured limit")


def get_builder(request: Request) -> GraphBuildService:
    service = cast(GraphBuildService | None, getattr(request.app.state, "graph_builder", None))
    if service is None:
        raise HTTPException(503, "Graph construction requires PostgreSQL")
    return service


def get_queries(request: Request) -> GraphQueryService:
    service = cast(GraphQueryService | None, getattr(request.app.state, "graph_queries", None))
    if service is None:
        raise HTTPException(503, "Graph retrieval requires PostgreSQL")
    return service


Builder = Annotated[GraphBuildService, Depends(get_builder)]
Queries = Annotated[GraphQueryService, Depends(get_queries)]


@router.post("/build/{snapshot_id}", response_model=GraphBuildJob)
async def build_snapshot(snapshot_id: UUID, service: Builder) -> GraphBuildJob:
    try:
        return await run_in_threadpool(service.build, snapshot_id)
    except UnknownGraphSnapshot as exc:
        raise HTTPException(404, "Published snapshot was not found") from exc


@router.get("/build/{job_id}", response_model=GraphBuildJob)
def get_build(job_id: UUID, service: Builder) -> GraphBuildJob:
    try:
        return service.get_job(job_id)
    except KeyError as exc:
        raise HTTPException(404, "Graph build was not found") from exc


@router.get("/entities", response_model=list[GraphEntity])
def list_entities(
    service: Queries,
    snapshot_revision: UUID | None = None,
    entity_type: Annotated[str | None, Query(min_length=1, max_length=64)] = None,
    limit: PageLimit = 50,
    offset: PageOffset = 0,
) -> list[GraphEntity]:
    validate_page_size(limit)
    return service.list_entities(
        snapshot=snapshot_revision, entity_type=entity_type, limit=limit, offset=offset
    )


@router.get("/entities/{entity_id}", response_model=GraphEntity)
def get_entity(entity_id: UUID, service: Queries) -> GraphEntity:
    entity = service.get_entity(entity_id)
    if entity is None:
        raise HTTPException(404, "Graph entity was not found")
    return entity


@router.get("/entities/{entity_id}/mentions", response_model=list[EntityMention])
def get_mentions(
    entity_id: UUID, service: Queries, limit: PageLimit = 50, offset: PageOffset = 0
) -> list[EntityMention]:
    validate_page_size(limit)
    if service.get_entity(entity_id) is None:
        raise HTTPException(404, "Graph entity was not found")
    return service.list_mentions(entity_id, limit=limit, offset=offset)


@router.get("/relations", response_model=list[GraphRelation])
def list_relations(
    service: Queries,
    snapshot_revision: UUID | None = None,
    document_id: UUID | None = None,
    predicate: Annotated[str | None, Query(min_length=1, max_length=128)] = None,
    limit: PageLimit = 50,
    offset: PageOffset = 0,
) -> list[GraphRelation]:
    validate_page_size(limit)
    return service.list_relations(
        snapshot=snapshot_revision,
        document_id=document_id,
        predicate=predicate,
        limit=limit,
        offset=offset,
    )


@router.get("/relations/{relation_id}", response_model=GraphRelation)
def get_relation(relation_id: UUID, service: Queries) -> GraphRelation:
    relation = service.get_relation(relation_id)
    if relation is None:
        raise HTTPException(404, "Evidence-backed graph relation was not found")
    return relation


@router.get("/traverse/{entity_id}", response_model=GraphTraversalResult)
def traverse(
    entity_id: UUID,
    service: Queries,
    depth: Annotated[int, Query(ge=1, le=5)] = 1,
    limit: PageLimit = 50,
    snapshot_revision: UUID | None = None,
    document_id: UUID | None = None,
    entity_type: Annotated[str | None, Query(min_length=1, max_length=64)] = None,
) -> GraphTraversalResult:
    settings = GraphSettings()
    if depth > settings.max_traversal_depth or limit > settings.max_page_size:
        raise HTTPException(422, "Traversal depth or page size exceeds configured limits")
    try:
        return service.traverse(
            entity_id,
            depth=depth,
            limit=limit,
            snapshot=snapshot_revision,
            entity_type=entity_type,
            document_id=document_id,
        )
    except GraphEvidenceUnavailable as exc:
        raise HTTPException(404, "No active graph evidence was found") from exc
    except Neo4jUnavailable as exc:
        raise HTTPException(503, "Graph database is unavailable") from exc


@router.get("/health")
def graph_health(request: Request) -> dict[str, str]:
    connections = getattr(request.app.state, "connections", None)
    if connections is None:
        return {"status": "unavailable"}
    probe = connections.probes.get("graph-db")
    if probe is None:
        return {"status": "unavailable"}
    try:
        probe()
    except Exception as exc:
        logger.warning("graph_health_failed", extra={"error_type": type(exc).__name__})
        return {"status": "unavailable"}
    return {"status": "healthy"}
