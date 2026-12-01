# AGRA specification

AGRA is a finite-horizon adaptive retrieval controller for evidence-grounded multi-hop QA. The research treatment is the original-span verification of relied-upon graph relations. It tests whether that signal adds value beyond passage-level hop checking.

| Part | Normative research reference |
|---|---|
| Inputs, feasibility and properties | [Mathematical formulation](../../research/mathematical_formulation.md) |
| Symbols and units | [Mathematical notation](mathematical_notation.md) |
| Observations and action contracts | [State and actions](../../research/state_action_definition.md) |
| Edge records and checker | [Provenance model](../../research/provenance_verification_model.md) |
| Witness and aggregate score | [Sufficiency model](../../research/evidence_sufficiency_model.md) |
| Reference selection order | [Adaptive policy](../../research/adaptive_policy_design.md) |
| Release, continuation and refusal | [Stopping and abstention](../../research/stopping_and_abstention.md) |
| Utility and budget trade-offs | [Objective and reward](../../research/objective_and_reward_function.md) |
| End-to-end decision flow | [Mermaid flowchart](algorithm_flow.md) · [Pseudocode](../../research/agra_pseudocode.md) |
| Expected work and evaluation | [Complexity](../../research/computational_complexity.md) · [Validation plan](../../research/mathematical_validation_plan.md) |

## Contract summary

- Pin corpus, graph, model, scorer, cardinality caps and tie order. Keep all research labels outside the runtime interface.
- Treat passages as evidence and graph edges as pointers to potentially useful evidence. Require original source support for every graph edge used in a qualifying witness.
- Allow text-only witnesses. For any witness, require compatible bindings, complete mandatory coverage and acceptable uncertainty, with material conflicts resolved.
- Evaluate the release gate on the checked draft and its current witness. Return source IDs and available offsets.
- Charge all attempted work and cap intermediate rounds. Log action, evidence change, scores, debit, remaining budget and terminal reason for each request.

The policy defines executable decisions conditional on frozen thresholds and bounded services. The [Phase 2 report](phase_2_summary.md) identifies calibration and protocol decisions for human review.
