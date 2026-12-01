from dataclasses import dataclass
from hashlib import sha256
from typing import Any, Protocol
from uuid import UUID

from app.schemas.agra import (
    AGRAActionType,
    AGRABudgetLimits,
    AGRAControllerMode,
    AGRADecision,
    AGRAResourceUse,
)


@dataclass(frozen=True)
class ActionChoice:
    decision: AGRADecision
    action: AGRAActionType | None
    parameters: dict[str, Any]
    action_key: str
    rationale: str
    reason_code: str | None = None


@dataclass(frozen=True)
class PolicyContext:
    mode: AGRAControllerMode
    query: str
    query_complexity: dict[str, int | bool | str | None]
    has_evidence: bool
    plan_available: bool
    complete_witness_passed: bool
    assessment_stale: bool
    pending_assertion_ids: tuple[UUID, ...]
    graph_seed_ids: tuple[UUID, ...]
    graph_seed_scan_available: bool
    graph_depth: int
    tried_action_keys: frozenset[str]
    resource_use: AGRAResourceUse
    limits: AGRABudgetLimits
    dense_available: bool = True
    sparse_available: bool = True
    hybrid_available: bool = True
    graph_available: bool = True
    verification_available: bool = True


class AGRAActionPolicy(Protocol):
    def choose(self, context: PolicyContext) -> ActionChoice: ...


class RuleBasedAGRAPolicy:
    """Versioned, deterministic baseline policy; future policies implement the same method."""

    def choose(self, context: PolicyContext) -> ActionChoice:
        return select_action(context)


def _query_key(query: str) -> str:
    return sha256(query.strip().casefold().encode("utf-8")).hexdigest()[:16]


def _can_retrieve(method: str, context: PolicyContext) -> bool:
    use, limits = context.resource_use, context.limits
    if method == "dense":
        return context.dense_available and use.dense_calls < limits.max_dense_calls
    if method == "sparse":
        return context.sparse_available and use.sparse_calls < limits.max_sparse_calls
    if method == "hybrid":
        return (
            context.hybrid_available
            and use.hybrid_calls < limits.max_hybrid_calls
            and use.dense_calls < limits.max_dense_calls
            and use.sparse_calls < limits.max_sparse_calls
        )
    return False


def _route_order(context: PolicyContext) -> tuple[str, ...]:
    features = context.query_complexity
    estimated_hops = features.get("estimated_hops")
    multi_hop = (
        isinstance(estimated_hops, int)
        and not isinstance(estimated_hops, bool)
        and estimated_hops >= 2
    )
    if features.get("precise_entity_signal") is True:
        preferred = "sparse"
    elif features.get("comparison") is True or features.get("temporal") is True or multi_hop:
        preferred = "hybrid"
    elif features.get("paraphrase_heavy") is True:
        preferred = "dense"
    else:
        preferred = "hybrid"
    fallbacks = {
        "dense": ("dense", "hybrid", "sparse"),
        "sparse": ("sparse", "hybrid", "dense"),
        "hybrid": ("hybrid", "sparse", "dense"),
    }
    return fallbacks[preferred]


def _choice(
    action: AGRAActionType,
    key: str,
    rationale: str,
    **parameters: Any,
) -> ActionChoice:
    return ActionChoice(AGRADecision.RETRIEVE, action, parameters, key, rationale)


def select_action(context: PolicyContext) -> ActionChoice:
    """Deterministic Phase 2 priority policy over an explicit, auditable state."""
    if context.complete_witness_passed:
        return ActionChoice(
            AGRADecision.ANSWER,
            AGRAActionType.ANSWER,
            {},
            "answer-ready",
            "A complete witness passes the answer-ready gate; Phase 8 performs final release.",
        )

    if context.resource_use.iterations >= context.limits.max_iterations:
        return ActionChoice(
            AGRADecision.ABSTAIN,
            AGRAActionType.ABSTAIN,
            {},
            "abstain:iteration-budget-exhausted",
            "The complete-witness gate is unsatisfied and the iteration budget is exhausted.",
            "iteration_budget_exhausted",
        )
    if (
        context.limits.max_elapsed_seconds is not None
        and context.resource_use.elapsed_ms >= context.limits.max_elapsed_seconds * 1000
    ):
        return ActionChoice(
            AGRADecision.ABSTAIN,
            AGRAActionType.ABSTAIN,
            {},
            "abstain:elapsed-budget-exhausted",
            "The complete-witness gate is unsatisfied and the elapsed-time budget is exhausted.",
            "elapsed_budget_exhausted",
        )

    if (
        context.mode == AGRAControllerMode.WITH_SOURCE_VERIFICATION
        and context.verification_available
        and context.resource_use.verification_calls < context.limits.max_verification_calls
    ):
        for assertion_id in sorted(context.pending_assertion_ids, key=str):
            key = f"verify:{assertion_id}"
            if key not in context.tried_action_keys:
                return _choice(
                    AGRAActionType.VERIFY_EVIDENCE,
                    key,
                    "Verify matched assertion evidence before retrieval.",
                    assertion_id=assertion_id,
                )

    if context.assessment_stale:
        key = "reassess:current-evidence-version"
        if key not in context.tried_action_keys:
            return _choice(
                AGRAActionType.REASSESS_EVIDENCE,
                key,
                "Evidence changed; refresh the structured sufficiency assessment.",
            )

    if context.has_evidence and context.graph_available:
        if context.graph_seed_ids:
            seed_id = next(
                (
                    value
                    for value in sorted(context.graph_seed_ids, key=str)
                    if f"graph:{value}" not in context.tried_action_keys
                ),
                None,
            )
            key = f"graph:{seed_id}" if seed_id is not None else ""
            seed_ids = [str(seed_id)] if seed_id is not None else []
            scan_for_seeds = False
        elif context.graph_seed_scan_available:
            key = "graph:seed-scan"
            seed_ids = []
            scan_for_seeds = True
        else:
            key = ""
            seed_ids = []
            scan_for_seeds = False
        if (
            key
            and context.resource_use.graph_expansions < context.limits.max_graph_expansions
            and key not in context.tried_action_keys
        ):
            return _choice(
                AGRAActionType.GRAPH_EXPAND,
                key,
                "A new graph seed may cover an unresolved relation.",
                seed_entity_ids=seed_ids,
                scan_for_seeds=scan_for_seeds,
                depth=context.limits.max_graph_depth,
            )

    query_hash = _query_key(context.query)
    for method in _route_order(context):
        key = f"retrieve:{method}:{query_hash}"
        if _can_retrieve(method, context) and key not in context.tried_action_keys:
            rationale = (
                "No evidence yet; choose the highest-priority legal text route."
                if not context.has_evidence
                else "A required relation remains open; try an unspent text route."
            )
            return _choice(
                AGRAActionType(f"{method.upper()}_RETRIEVE"),
                key,
                rationale,
                method=method,
                query=context.query,
            )

    reason = "No useful untried action remains within the configured budget."
    reason_code = "actions_exhausted"
    if (
        context.pending_assertion_ids
        and context.mode == AGRAControllerMode.WITH_SOURCE_VERIFICATION
    ):
        reason = (
            "Matching assertions remain unverified, but verification is exhausted or unavailable."
        )
        reason_code = "verification_unavailable_or_exhausted"
    elif not context.plan_available:
        reason = (
            "No valid plan was supplied; retrieval is exhausted and the witness gate cannot pass."
        )
        reason_code = "plan_unavailable"
    return ActionChoice(
        AGRADecision.ABSTAIN,
        AGRAActionType.ABSTAIN,
        {},
        f"abstain:{reason_code}",
        reason,
        reason_code,
    )
