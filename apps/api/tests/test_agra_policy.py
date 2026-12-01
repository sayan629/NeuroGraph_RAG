from dataclasses import replace
from uuid import uuid4

from app.schemas.agra import (
    AGRAActionType,
    AGRABudgetLimits,
    AGRAControllerMode,
    AGRADecision,
    AGRAResourceUse,
)
from app.services.agra_policy import PolicyContext, select_action

BASE = PolicyContext(
    mode=AGRAControllerMode.WITH_SOURCE_VERIFICATION,
    query="Which person designed the engine?",
    query_complexity={"estimated_hops": 2, "comparison": False, "temporal": False},
    has_evidence=False,
    plan_available=True,
    complete_witness_passed=False,
    assessment_stale=False,
    pending_assertion_ids=(),
    graph_seed_ids=(),
    graph_seed_scan_available=False,
    graph_depth=0,
    tried_action_keys=frozenset(),
    resource_use=AGRAResourceUse(),
    limits=AGRABudgetLimits(),
)


def test_complex_empty_query_uses_one_hybrid_action_first():
    selected = select_action(BASE)
    assert selected.decision == AGRADecision.RETRIEVE
    assert selected.action == AGRAActionType.HYBRID_RETRIEVE
    assert selected.parameters["method"] == "hybrid"


def test_precise_entity_signal_prefers_sparse_and_uses_fallback():
    sparse = select_action(replace(BASE, query_complexity={"precise_entity_signal": True}))
    assert sparse.action == AGRAActionType.SPARSE_RETRIEVE

    fallback = select_action(
        replace(
            BASE,
            query_complexity={"precise_entity_signal": True},
            sparse_available=False,
        )
    )
    assert fallback.action == AGRAActionType.HYBRID_RETRIEVE


def test_verification_precedes_more_retrieval_only_in_enabled_mode():
    assertion_id = uuid4()
    context = replace(
        BASE,
        has_evidence=True,
        graph_seed_ids=(uuid4(),),
        pending_assertion_ids=(assertion_id,),
    )

    enabled = select_action(context)
    disabled = select_action(replace(context, mode=AGRAControllerMode.WITHOUT_SOURCE_VERIFICATION))
    assert enabled.action == AGRAActionType.VERIFY_EVIDENCE
    assert enabled.parameters["assertion_id"] == assertion_id
    assert disabled.action == AGRAActionType.GRAPH_EXPAND


def test_graph_expansion_requires_an_evidence_seed_and_advances_depth():
    seed, second_seed = uuid4(), uuid4()
    no_evidence = select_action(
        replace(BASE, graph_seed_ids=(seed,), graph_seed_scan_available=True)
    )
    assert no_evidence.action == AGRAActionType.HYBRID_RETRIEVE

    first = select_action(replace(BASE, has_evidence=True, graph_seed_ids=(seed, second_seed)))
    assert first.action == AGRAActionType.GRAPH_EXPAND
    assert first.parameters["seed_entity_ids"] == [str(min(seed, second_seed, key=str))]
    assert first.parameters["depth"] == BASE.limits.max_graph_depth

    second = select_action(
        replace(
            BASE,
            has_evidence=True,
            graph_seed_ids=(seed, second_seed),
            tried_action_keys=frozenset({first.action_key}),
        )
    )
    assert second.action == AGRAActionType.GRAPH_EXPAND
    assert second.action_key != first.action_key


def test_graph_seed_discovery_is_a_bounded_graph_action():
    selected = select_action(replace(BASE, has_evidence=True, graph_seed_scan_available=True))
    assert selected.action == AGRAActionType.GRAPH_EXPAND
    assert selected.action_key == "graph:seed-scan"
    assert selected.parameters["scan_for_seeds"] is True


def test_reassessment_is_selected_when_state_features_are_stale():
    selected = select_action(replace(BASE, assessment_stale=True))
    assert selected.action == AGRAActionType.REASSESS_EVIDENCE


def test_answer_ready_gate_has_priority_even_after_budget_exhaustion():
    exhausted = replace(
        BASE,
        complete_witness_passed=True,
        resource_use=AGRAResourceUse(iterations=8),
    )
    selected = select_action(exhausted)
    assert selected.decision == AGRADecision.ANSWER
    assert selected.action == AGRAActionType.ANSWER


def test_no_plan_can_retrieve_but_abstains_once_routes_are_exhausted():
    retrieval = select_action(replace(BASE, plan_available=False))
    assert retrieval.action == AGRAActionType.HYBRID_RETRIEVE

    no_calls = AGRABudgetLimits(
        max_iterations=1,
        max_dense_calls=0,
        max_sparse_calls=0,
        max_hybrid_calls=0,
        max_graph_expansions=0,
        max_verification_calls=0,
    )
    abstain = select_action(replace(BASE, plan_available=False, limits=no_calls))
    assert abstain.decision == AGRADecision.ABSTAIN
    assert abstain.reason_code == "plan_unavailable"


def test_iteration_exhaustion_abstains_without_claiming_sufficiency():
    limits = AGRABudgetLimits(max_iterations=1)
    selected = select_action(
        replace(BASE, limits=limits, resource_use=AGRAResourceUse(iterations=1))
    )
    assert selected.decision == AGRADecision.ABSTAIN
    assert selected.reason_code == "iteration_budget_exhausted"
