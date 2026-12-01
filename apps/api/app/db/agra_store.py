from uuid import UUID

from sqlalchemy import Engine, exists, func, insert, select

from app.models.documents import agra_runs, snapshots
from app.schemas.agra import (
    AGRAControllerMode,
    AGRADecision,
    AGRAExecutionRequest,
    AGRAExecutionTrace,
    AGRAResourceUse,
    AGRARunResponse,
    AGRARunStatus,
    AGRARunSummary,
)


class AGRARunNotFound(LookupError):
    pass


class AGRAStore:
    """PostgreSQL history store; retains references and trace, never document bodies."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine

    def save(
        self,
        request: AGRAExecutionRequest,
        response: AGRARunResponse,
        trace: AGRAExecutionTrace,
        *,
        policy_version: str,
        configuration_version: str,
    ) -> None:
        values = {
            "run_id": response.run_id,
            "query_id": response.query_id,
            "snapshot_revision": response.snapshot_revision,
            "mode": response.mode.value,
            "status": response.status.value,
            "decision": response.decision.value,
            "policy_version": policy_version,
            "configuration_version": configuration_version,
            "created_at": response.started_at,
            "elapsed_ms": response.elapsed_ms,
            "resource_use": trace.final_state.budget.consumed.model_dump(mode="json"),
            "request_data": request.model_dump(mode="json"),
            "trace_data": trace.model_dump(mode="json"),
            "answer_handoff": self._handoff_envelope(request, response),
        }
        with self.engine.begin() as connection:
            connection.execute(insert(agra_runs).values(**values))

    @staticmethod
    def _handoff_envelope(request: AGRAExecutionRequest, response: AGRARunResponse) -> dict | None:
        if response.handoff is None or response.decision.value != "ANSWER":
            return None
        if response.decision_stage is None:
            return None
        handoff = response.handoff.model_dump(mode="json")
        result_ids = [str(item.verification_id) for item in response.handoff.verification_results]
        handoff.pop("verification_results", None)
        return {
            "schema_version": "phase7-answer-ready-v1",
            "run_id": str(response.run_id),
            "query_id": str(response.query_id) if response.query_id else None,
            "query": request.query,
            "snapshot_revision": str(response.snapshot_revision),
            "mode": response.mode.value,
            "decision": response.decision.value,
            "decision_stage": response.decision_stage.value,
            "handoff": handoff,
            "verification_result_ids": result_ids,
        }

    def snapshot_available(self, snapshot_revision: UUID) -> bool:
        with self.engine.connect() as connection:
            return bool(
                connection.execute(
                    select(
                        exists().where(
                            snapshots.c.snapshot_revision == snapshot_revision,
                            snapshots.c.published_at.is_not(None),
                        )
                    )
                ).scalar_one()
            )

    def summary(self, run_id: UUID) -> AGRARunSummary:
        with self.engine.connect() as connection:
            row = (
                connection.execute(select(agra_runs).where(agra_runs.c.run_id == run_id))
                .mappings()
                .one_or_none()
            )
        if row is None:
            raise AGRARunNotFound(str(run_id))
        return self._summary(row)

    def trace(self, run_id: UUID) -> AGRAExecutionTrace:
        with self.engine.connect() as connection:
            row = connection.execute(
                select(agra_runs.c.trace_data).where(agra_runs.c.run_id == run_id)
            ).scalar_one_or_none()
        if row is None:
            raise AGRARunNotFound(str(run_id))
        return AGRAExecutionTrace.model_validate(row)

    def replay_request(self, run_id: UUID) -> AGRAExecutionRequest:
        with self.engine.connect() as connection:
            row = connection.execute(
                select(agra_runs.c.request_data).where(agra_runs.c.run_id == run_id)
            ).scalar_one_or_none()
        if row is None:
            raise AGRARunNotFound(str(run_id))
        return AGRAExecutionRequest.model_validate(row)

    def answer_handoff(self, run_id: UUID) -> dict | None:
        with self.engine.connect() as connection:
            return connection.execute(
                select(agra_runs.c.answer_handoff).where(agra_runs.c.run_id == run_id)
            ).scalar_one_or_none()

    def list(self, *, limit: int, offset: int) -> tuple[list[AGRARunSummary], int]:
        with self.engine.connect() as connection:
            total = connection.execute(select(func.count()).select_from(agra_runs)).scalar_one()
            rows = connection.execute(
                select(agra_runs)
                .order_by(agra_runs.c.created_at.desc(), agra_runs.c.run_id.desc())
                .limit(limit)
                .offset(offset)
            ).mappings()
            return [self._summary(row) for row in rows], int(total)

    @staticmethod
    def _summary(row) -> AGRARunSummary:
        return AGRARunSummary(
            run_id=row["run_id"],
            query_id=row["query_id"],
            snapshot_revision=row["snapshot_revision"],
            mode=AGRAControllerMode(row["mode"]),
            status=AGRARunStatus(row["status"]),
            decision=AGRADecision(row["decision"]),
            policy_version=row["policy_version"],
            configuration_version=row["configuration_version"],
            created_at=row["created_at"],
            elapsed_ms=row["elapsed_ms"],
            resource_use=AGRAResourceUse.model_validate(row["resource_use"]),
        )
