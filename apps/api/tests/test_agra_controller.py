from uuid import uuid4

from app.core.agra_config import AGRASettings
from app.schemas.agra import (
    AGRABudgetLimits,
    AGRADecision,
    AGRAExecutionRequest,
)
from app.services.agra_controller import AGRAControllerService


class EmptyRetrieval:
    def __init__(self):
        self.calls = []

    def search(self, method, request):
        self.calls.append(method)
        return [], []


class EmptyGraph:
    def list_entities(self, **kwargs):
        return []

    def traverse(self, *args, **kwargs):
        raise AssertionError("No graph traversal expected without a matched seed")


def test_missing_plan_can_retrieve_but_never_passes_complete_witness_gate():
    retrieval = EmptyRetrieval()
    settings = AGRASettings()
    controller = AGRAControllerService(
        settings=settings,
        retrieval=retrieval,
        graph=EmptyGraph(),
        verification=None,
    )
    request = AGRAExecutionRequest(
        query="What happened?",
        snapshot_revision=uuid4(),
        budget=AGRABudgetLimits(
            max_iterations=3,
            max_dense_calls=1,
            max_sparse_calls=1,
            max_hybrid_calls=1,
            max_graph_expansions=0,
            max_verification_calls=0,
        ),
    )

    response, trace = controller.run(request)

    assert retrieval.calls
    assert response.decision == AGRADecision.ABSTAIN
    assert response.handoff is None
    assert response.final_state.sufficiency.complete_witness_passed is False
    assert response.final_state.sufficiency.plan_status.value == "unavailable"
    assert trace.final_decision == AGRADecision.ABSTAIN


def test_controller_records_retrieval_failure_and_still_returns_bounded_abstention():
    class BrokenRetrieval(EmptyRetrieval):
        def search(self, method, request):
            self.calls.append(method)
            raise RuntimeError("backend unavailable")

    controller = AGRAControllerService(
        settings=AGRASettings(),
        retrieval=BrokenRetrieval(),
        graph=EmptyGraph(),
        verification=None,
    )
    response, trace = controller.run(
        AGRAExecutionRequest(
            query="What happened?",
            snapshot_revision=uuid4(),
            budget=AGRABudgetLimits(
                max_iterations=2,
                max_dense_calls=0,
                max_sparse_calls=1,
                max_hybrid_calls=0,
                max_graph_expansions=0,
                max_verification_calls=0,
            ),
        )
    )
    assert response.decision == AGRADecision.ABSTAIN
    assert response.status.value == "partial"
    assert trace.actions[0].status.value == "failed"
    assert trace.actions[0].error_code == "action_failed:RuntimeError"
