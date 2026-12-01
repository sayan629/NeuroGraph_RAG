from dataclasses import dataclass
from time import monotonic

from app.schemas.agra import (
    AGRAActionType,
    AGRABudgetLimits,
    AGRAResourceUse,
)


class ReservationError(ValueError):
    pass


@dataclass(frozen=True)
class ActionReservation:
    action: AGRAActionType
    resources: AGRAResourceUse


class BudgetLedger:
    """Componentwise operation ledger; measured costs stay separate from hard limits."""

    def __init__(self, limits: AGRABudgetLimits) -> None:
        self.limits = limits
        self.consumed = AGRAResourceUse()
        self._started = monotonic()

    def elapsed_ms(self) -> int:
        return max(0, int((monotonic() - self._started) * 1000))

    def can_reserve(self, action: AGRAActionType) -> bool:
        current = self.consumed
        limits = self.limits
        if current.iterations >= limits.max_iterations:
            return False
        if (
            limits.max_elapsed_seconds is not None
            and self.elapsed_ms() >= limits.max_elapsed_seconds * 1000
        ):
            return False
        if action == AGRAActionType.DENSE_RETRIEVE:
            return current.dense_calls < limits.max_dense_calls
        if action == AGRAActionType.SPARSE_RETRIEVE:
            return current.sparse_calls < limits.max_sparse_calls
        if action == AGRAActionType.HYBRID_RETRIEVE:
            return (
                current.hybrid_calls < limits.max_hybrid_calls
                and current.dense_calls < limits.max_dense_calls
                and current.sparse_calls < limits.max_sparse_calls
            )
        if action == AGRAActionType.GRAPH_EXPAND:
            return current.graph_expansions < limits.max_graph_expansions
        if action == AGRAActionType.VERIFY_EVIDENCE:
            return current.verification_calls < limits.max_verification_calls
        return action == AGRAActionType.REASSESS_EVIDENCE

    def reserve(self, action: AGRAActionType) -> ActionReservation:
        if not self.can_reserve(action):
            raise ReservationError(f"No remaining budget for {action.value}")
        resources = AGRAResourceUse(iterations=1)
        if action == AGRAActionType.DENSE_RETRIEVE:
            resources.dense_calls = 1
        elif action == AGRAActionType.SPARSE_RETRIEVE:
            resources.sparse_calls = 1
        elif action == AGRAActionType.HYBRID_RETRIEVE:
            resources.hybrid_calls = 1
            resources.dense_calls = 1
            resources.sparse_calls = 1
        elif action == AGRAActionType.GRAPH_EXPAND:
            resources.graph_expansions = 1
        elif action == AGRAActionType.VERIFY_EVIDENCE:
            resources.verification_calls = 1
        return ActionReservation(action=action, resources=resources)

    def commit(
        self,
        reservation: ActionReservation,
        *,
        duration_ms: int,
        actual: AGRAResourceUse | None = None,
        measured_cost: float | None = None,
    ) -> AGRAResourceUse:
        used = actual or reservation.resources
        if used.iterations != 1:
            raise ReservationError("Every attempted nonterminal action consumes one iteration")
        for name in (
            "dense_calls",
            "sparse_calls",
            "hybrid_calls",
            "graph_expansions",
            "verification_calls",
        ):
            if getattr(used, name) > getattr(reservation.resources, name):
                raise ReservationError(f"Actual {name} exceeds its reservation")
        self.consumed = AGRAResourceUse(
            dense_calls=self.consumed.dense_calls + used.dense_calls,
            sparse_calls=self.consumed.sparse_calls + used.sparse_calls,
            hybrid_calls=self.consumed.hybrid_calls + used.hybrid_calls,
            graph_expansions=self.consumed.graph_expansions + used.graph_expansions,
            verification_calls=self.consumed.verification_calls + used.verification_calls,
            iterations=self.consumed.iterations + used.iterations,
            elapsed_ms=self.consumed.elapsed_ms + max(0, duration_ms),
            tokens=(
                self.consumed.tokens + used.tokens
                if self.consumed.tokens is not None and used.tokens is not None
                else None
            ),
            measured_cost=(
                self.consumed.measured_cost + measured_cost
                if self.consumed.measured_cost is not None and measured_cost is not None
                else measured_cost
            ),
        )
        return used.model_copy(
            update={"elapsed_ms": max(0, duration_ms), "measured_cost": measured_cost}
        )

    def remaining(self) -> dict[str, int]:
        return {
            "remaining_iterations": max(0, self.limits.max_iterations - self.consumed.iterations),
            "remaining_dense_calls": max(
                0, self.limits.max_dense_calls - self.consumed.dense_calls
            ),
            "remaining_sparse_calls": max(
                0, self.limits.max_sparse_calls - self.consumed.sparse_calls
            ),
            "remaining_hybrid_calls": max(
                0, self.limits.max_hybrid_calls - self.consumed.hybrid_calls
            ),
            "remaining_graph_expansions": max(
                0, self.limits.max_graph_expansions - self.consumed.graph_expansions
            ),
            "remaining_verification_calls": max(
                0, self.limits.max_verification_calls - self.consumed.verification_calls
            ),
        }
