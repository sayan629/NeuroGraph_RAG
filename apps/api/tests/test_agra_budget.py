import pytest

from app.schemas.agra import AGRAActionType, AGRABudgetLimits, AGRAResourceUse
from app.services.agra_budget import BudgetLedger, ReservationError


def test_hybrid_reserves_both_retrieval_channels_and_one_iteration():
    ledger = BudgetLedger(
        AGRABudgetLimits(
            max_iterations=2,
            max_dense_calls=1,
            max_sparse_calls=1,
            max_hybrid_calls=1,
        )
    )

    reservation = ledger.reserve(AGRAActionType.HYBRID_RETRIEVE)
    assert reservation.resources == AGRAResourceUse(
        iterations=1, dense_calls=1, sparse_calls=1, hybrid_calls=1
    )
    ledger.commit(reservation, duration_ms=9)
    assert ledger.consumed.iterations == 1
    assert not ledger.can_reserve(AGRAActionType.HYBRID_RETRIEVE)


def test_failed_nonterminal_action_consumes_its_reserved_attempt():
    ledger = BudgetLedger(AGRABudgetLimits(max_iterations=1, max_graph_expansions=1))
    reservation = ledger.reserve(AGRAActionType.GRAPH_EXPAND)
    ledger.commit(reservation, duration_ms=15)

    assert ledger.remaining()["remaining_iterations"] == 0
    assert ledger.remaining()["remaining_graph_expansions"] == 0
    with pytest.raises(ReservationError):
        ledger.reserve(AGRAActionType.GRAPH_EXPAND)


def test_actual_debit_cannot_exceed_reserved_subcalls():
    ledger = BudgetLedger(AGRABudgetLimits())
    reservation = ledger.reserve(AGRAActionType.SPARSE_RETRIEVE)
    with pytest.raises(ReservationError, match="exceeds its reservation"):
        ledger.commit(
            reservation,
            duration_ms=1,
            actual=AGRAResourceUse(iterations=1, sparse_calls=1, dense_calls=1),
        )


def test_elapsed_time_is_measured_without_fabricating_cost():
    ledger = BudgetLedger(AGRABudgetLimits())
    reservation = ledger.reserve(AGRAActionType.REASSESS_EVIDENCE)
    ledger.commit(reservation, duration_ms=3)
    assert ledger.consumed.elapsed_ms == 3
    assert ledger.consumed.measured_cost is None
    assert ledger.consumed.tokens is None
