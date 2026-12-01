from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool

from app.core.agra_config import AGRASettings
from app.db.agra_store import AGRARunNotFound, AGRAStore
from app.schemas.agra import (
    AGRAConfigResponse,
    AGRAControllerMode,
    AGRAExecutionRequest,
    AGRAPairedReplayResponse,
    AGRAReplayRequest,
    AGRARunPage,
    AGRARunResponse,
    AGRARunSummary,
    AGRASingleReplayResponse,
    AGRATraceResponse,
)
from app.services.agra_controller import AGRAControllerService

router = APIRouter(prefix="/api/v1/agra", tags=["agra"])


def get_service(request: Request) -> AGRAControllerService:
    service = cast(
        AGRAControllerService | None, getattr(request.app.state, "agra_controller", None)
    )
    if service is None:
        raise HTTPException(503, "PostgreSQL-backed AGRA controller is unavailable")
    return service


def get_store(request: Request) -> AGRAStore:
    store = cast(AGRAStore | None, getattr(request.app.state, "agra_store", None))
    if store is None:
        raise HTTPException(503, "PostgreSQL-backed AGRA history is unavailable")
    return store


Service = Annotated[AGRAControllerService, Depends(get_service)]
Store = Annotated[AGRAStore, Depends(get_store)]


@router.post("/run", response_model=AGRARunResponse)
async def run_controller(body: AGRAExecutionRequest, service: Service, store: Store):
    try:
        if not await run_in_threadpool(store.snapshot_available, body.snapshot_revision):
            raise HTTPException(404, "Published snapshot was not found")
        result, trace = await run_in_threadpool(service.run, body)
        await run_in_threadpool(
            store.save,
            body,
            result,
            trace,
            policy_version=service.settings.policy_version,
            configuration_version=service.settings.configuration_version,
        )
        return result
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


@router.post(
    "/replay",
    response_model=AGRARunResponse | AGRAPairedReplayResponse | AGRASingleReplayResponse,
)
async def replay_controller(body: AGRAReplayRequest, service: Service, store: Store):
    try:
        original = await run_in_threadpool(store.replay_request, body.source_run_id)
    except AGRARunNotFound as exc:
        raise HTTPException(404, "AGRA run was not found") from exc
    if not await run_in_threadpool(store.snapshot_available, original.snapshot_revision):
        raise HTTPException(409, "The source snapshot is no longer available for replay")
    try:
        source_trace = await run_in_threadpool(store.trace, body.source_run_id)
    except AGRARunNotFound as exc:
        raise HTTPException(404, "AGRA execution trace was not found") from exc
    source_summary = await run_in_threadpool(store.summary, body.source_run_id)
    if body.paired_ablation:
        mode_a_request = original.model_copy(
            update={"mode": AGRAControllerMode.WITHOUT_SOURCE_VERIFICATION}
        )
        mode_b_request = original.model_copy(
            update={"mode": AGRAControllerMode.WITH_SOURCE_VERIFICATION}
        )
        mode_a, trace_a = await run_in_threadpool(service.run, mode_a_request, source_trace)
        mode_b, trace_b = await run_in_threadpool(service.run, mode_b_request, source_trace)
        for request_copy, response, trace in (
            (mode_a_request, mode_a, trace_a),
            (mode_b_request, mode_b, trace_b),
        ):
            await run_in_threadpool(
                store.save,
                request_copy,
                response,
                trace,
                policy_version=service.settings.policy_version,
                configuration_version=service.settings.configuration_version,
            )
        actions_a = [item.action for item in trace_a.actions]
        actions_b = [item.action for item in trace_b.actions]
        source_stream = _candidate_stream(source_trace)
        stream_a = _candidate_stream(trace_a)
        stream_b = _candidate_stream(trace_b)
        has_observed_candidates = any(
            observation for stream_kind in source_stream for observation in stream_kind
        )
        candidate_stream_matched = (
            has_observed_candidates
            and stream_a == stream_b
            and _is_stream_prefix(stream_a, source_stream)
            and _is_stream_prefix(stream_b, source_stream)
        )
        replay_limitations = [
            "Phase 6 verification is re-executed with the current verifier configuration.",
            "Action timing is new; missing or withdrawn source spans are reported as "
            "replay failures.",
        ]
        if (
            source_summary.policy_version != service.settings.policy_version
            or source_summary.configuration_version != service.settings.configuration_version
        ):
            replay_limitations.append(
                "Current AGRA policy/configuration differs from the source run; compare versions "
                "in each run trace."
            )
        if service.verification is not None:
            method = service.verification.method
            replay_limitations.append(
                f"Current verifier is {method.method_name}/{method.method_version} "
                f"({method.configuration_version})."
            )
        return AGRAPairedReplayResponse(
            source_run_id=body.source_run_id,
            mode_a=mode_a,
            mode_b=mode_b,
            candidate_stream_matched=candidate_stream_matched,
            match_scope=(
                "Same stored query, snapshot, plan, and budgets. Recorded retrieval span "
                "references and graph assertion IDs are replayed from the source trace; "
                "candidate equality is "
                "computed from both output traces."
            ),
            action_sequences_differ=actions_a != actions_b,
            stop_decisions_differ=mode_a.decision != mode_b.decision,
            replay_exact=False,
            limitations=replay_limitations,
        )
    request_copy = original.model_copy(update={"mode": body.mode or original.mode})
    result, trace = await run_in_threadpool(service.run, request_copy, source_trace)
    await run_in_threadpool(
        store.save,
        request_copy,
        result,
        trace,
        policy_version=service.settings.policy_version,
        configuration_version=service.settings.configuration_version,
    )
    return AGRASingleReplayResponse(
        source_run_id=body.source_run_id,
        run=result,
        replay_exact=False,
        match_scope=(
            "Same stored query, snapshot, plan, and budget; recorded retrieval span references and "
            "graph assertion IDs are replayed."
        ),
        limitations=[
            "A new run ID is issued; action timing and Phase 6 verification are re-executed.",
            "Current policy/configuration versions may differ from the source run ("
            f"source {source_summary.policy_version}/{source_summary.configuration_version}; "
            f"current {service.settings.policy_version}/{service.settings.configuration_version}).",
            *(
                [
                    f"Current verifier is {service.verification.method.method_name}/"
                    f"{service.verification.method.method_version} "
                    f"({service.verification.method.configuration_version})."
                ]
                if service.verification is not None
                else ["Source verification is currently unavailable."]
            ),
        ],
    )


def _candidate_stream(trace):
    retrieval = [
        [
            (
                str(item.snapshot_revision),
                str(item.document_id),
                str(item.chunk_id),
                str(item.source_span_id),
                item.start_char,
                item.end_char,
                item.original_start_offset,
                item.original_end_offset,
            )
            for item in action.output_evidence
        ]
        for action in trace.actions
        if action.action.value.endswith("_RETRIEVE")
    ]
    graph = [
        [str(assertion_id) for assertion_id in action.output_assertion_ids]
        for action in trace.actions
        if action.action.value == "GRAPH_EXPAND"
    ]
    return retrieval, graph


def _is_stream_prefix(candidate, source) -> bool:
    return all(
        len(candidate[index]) <= len(source[index])
        and candidate[index] == source[index][: len(candidate[index])]
        for index in range(len(source))
    ) and all(len(candidate[index]) == 0 for index in range(len(source), len(candidate)))


@router.get("/runs/{run_id}", response_model=AGRARunSummary)
def get_run(run_id: UUID, store: Store):
    try:
        return store.summary(run_id)
    except AGRARunNotFound as exc:
        raise HTTPException(404, "AGRA run was not found") from exc


@router.get("/runs", response_model=AGRARunPage)
def list_runs(
    store: Store,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    items, total = store.list(limit=limit, offset=offset)
    return AGRARunPage(items=items, total=total, limit=limit, offset=offset)


@router.get("/runs/{run_id}/trace", response_model=AGRATraceResponse)
def get_trace(run_id: UUID, store: Store):
    try:
        return AGRATraceResponse(run_id=run_id, trace=store.trace(run_id))
    except AGRARunNotFound as exc:
        raise HTTPException(404, "AGRA run was not found") from exc


@router.get("/config", response_model=AGRAConfigResponse)
def get_config():
    config = AGRASettings()
    return AGRAConfigResponse(
        policy_name=config.policy_name,
        policy_version=config.policy_version,
        configuration_version=config.configuration_version,
        controller_modes=[
            AGRAControllerMode.WITHOUT_SOURCE_VERIFICATION,
            AGRAControllerMode.WITH_SOURCE_VERIFICATION,
        ],
        default_budgets=config.default_budget(),
        hard_budgets=config.hard_budget(),
        threshold_sufficiency=config.threshold_sufficiency,
        threshold_uncertainty=config.threshold_uncertainty,
        supports_replay=True,
        answer_semantics="answer_ready_handoff",
    )


@router.get("/health")
def health(request: Request):
    store = getattr(request.app.state, "agra_store", None)
    connections = getattr(request.app.state, "connections", None)
    probe = getattr(connections, "probes", {}).get("database")
    if store is None or probe is None:
        return {"service": "agra", "status": "unavailable"}
    try:
        probe()
    except Exception:
        return {"service": "agra", "status": "unavailable"}
    return {"service": "agra", "status": "healthy"}
