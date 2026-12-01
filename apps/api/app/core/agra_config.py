from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.config import ROOT
from app.schemas.agra import AGRABudgetLimits


class AGRABudgetError(ValueError):
    pass


class AGRASettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AGRA_", env_file=ROOT / ".env", extra="ignore")

    policy_name: str = Field(default="agra-rule-based", min_length=1, max_length=128)
    policy_version: str = Field(default="reference-v1", min_length=1, max_length=64)
    configuration_version: str = Field(default="agra-v1", min_length=1, max_length=64)

    default_max_iterations: int = Field(default=8, ge=1, le=30)
    default_max_dense_calls: int = Field(default=2, ge=0, le=10)
    default_max_sparse_calls: int = Field(default=2, ge=0, le=10)
    default_max_hybrid_calls: int = Field(default=2, ge=0, le=10)
    default_max_graph_expansions: int = Field(default=3, ge=0, le=10)
    default_max_verification_calls: int = Field(default=10, ge=0, le=20)
    default_max_graph_depth: int = Field(default=2, ge=1, le=5)
    default_max_results_per_action: int = Field(default=20, ge=1, le=100)
    default_max_elapsed_seconds: float | None = Field(default=None, gt=0, le=600)

    hard_max_iterations: int = Field(default=16, ge=1, le=30)
    hard_max_dense_calls: int = Field(default=5, ge=0, le=10)
    hard_max_sparse_calls: int = Field(default=5, ge=0, le=10)
    hard_max_hybrid_calls: int = Field(default=5, ge=0, le=10)
    hard_max_graph_expansions: int = Field(default=6, ge=0, le=10)
    hard_max_verification_calls: int = Field(default=20, ge=0, le=20)
    hard_max_graph_depth: int = Field(default=3, ge=1, le=5)
    hard_max_results_per_action: int = Field(default=50, ge=1, le=100)
    hard_max_elapsed_seconds: float = Field(default=600, gt=0, le=600)

    max_entity_scan: int = Field(default=500, ge=1, le=2000)
    max_evidence_items: int = Field(default=500, ge=1, le=5000)
    max_relation_evidence: int = Field(default=100, ge=1, le=1000)
    max_replay_observations: int = Field(default=1000, ge=1, le=5000)
    max_history_page_size: int = Field(default=50, ge=1, le=100)

    threshold_sufficiency: float = Field(default=0.8, ge=0, le=1)
    threshold_uncertainty: float = Field(default=0.2, ge=0, le=1)

    def default_budget(self) -> AGRABudgetLimits:
        return AGRABudgetLimits(
            max_iterations=self.default_max_iterations,
            max_dense_calls=self.default_max_dense_calls,
            max_sparse_calls=self.default_max_sparse_calls,
            max_hybrid_calls=self.default_max_hybrid_calls,
            max_graph_expansions=self.default_max_graph_expansions,
            max_verification_calls=self.default_max_verification_calls,
            max_graph_depth=self.default_max_graph_depth,
            max_results_per_action=self.default_max_results_per_action,
            max_elapsed_seconds=self.default_max_elapsed_seconds,
        )

    def hard_budget(self) -> AGRABudgetLimits:
        return AGRABudgetLimits(
            max_iterations=self.hard_max_iterations,
            max_dense_calls=self.hard_max_dense_calls,
            max_sparse_calls=self.hard_max_sparse_calls,
            max_hybrid_calls=self.hard_max_hybrid_calls,
            max_graph_expansions=self.hard_max_graph_expansions,
            max_verification_calls=self.hard_max_verification_calls,
            max_graph_depth=self.hard_max_graph_depth,
            max_results_per_action=self.hard_max_results_per_action,
            max_elapsed_seconds=self.hard_max_elapsed_seconds,
        )

    def effective_budget(self, requested: AGRABudgetLimits | None) -> AGRABudgetLimits:
        budget = requested or self.default_budget()
        hard = self.hard_budget()
        for name in (
            "max_iterations",
            "max_dense_calls",
            "max_sparse_calls",
            "max_hybrid_calls",
            "max_graph_expansions",
            "max_verification_calls",
            "max_graph_depth",
            "max_results_per_action",
        ):
            if getattr(budget, name) > getattr(hard, name):
                raise AGRABudgetError(f"Requested {name} exceeds the configured hard limit")
        if (
            budget.max_elapsed_seconds is not None
            and budget.max_elapsed_seconds > self.hard_max_elapsed_seconds
        ):
            raise AGRABudgetError("Requested elapsed-time budget exceeds the configured hard limit")
        return budget

    def configuration_response(self) -> dict:
        return {
            "policy_name": self.policy_name,
            "policy_version": self.policy_version,
            "configuration_version": self.configuration_version,
            "controller_modes": ["without_source_verification", "with_source_verification"],
            "default_budgets": self.default_budget().model_dump(mode="json"),
            "hard_budgets": self.hard_budget().model_dump(mode="json"),
            "threshold_sufficiency": self.threshold_sufficiency,
            "threshold_uncertainty": self.threshold_uncertainty,
            "supports_replay": True,
            "answer_semantics": "answer_ready_handoff",
            "final_answer_generation": False,
        }
