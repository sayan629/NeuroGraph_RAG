import logging
from typing import Annotated, Literal, cast

from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from app.db.connections import Connections

router = APIRouter(prefix="/health", tags=["health"])
logger = logging.getLogger(__name__)
Service = Literal["database", "vector-db", "graph-db", "cache"]


class Health(BaseModel):
    status: Literal["ok", "unavailable"]
    service: str
    reason: Literal["not_configured", "connection_failed"] | None = None


def get_connections(request: Request) -> Connections:
    return cast(Connections, request.app.state.connections)


@router.get("", response_model_exclude_none=True)
def health() -> Health:
    return Health(status="ok", service="api")


@router.get(
    "/{service}",
    response_model_exclude_none=True,
    responses={503: {"model": Health}},
)
def dependency_health(
    service: Service,
    response: Response,
    connections: Annotated[Connections, Depends(get_connections)],
) -> Health:
    probe = connections.probes.get(service)
    if probe is None:
        response.status_code = 503
        return Health(status="unavailable", service=service, reason="not_configured")
    try:
        probe()
    except Exception as exc:
        logger.warning(
            "dependency_probe_failed",
            extra={"service": service, "error_type": type(exc).__name__},
        )
        response.status_code = 503
        return Health(status="unavailable", service=service, reason="connection_failed")
    return Health(status="ok", service=service)
