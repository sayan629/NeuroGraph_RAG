# Phase 2 report

Phase 2 formalizes AGRA as a bounded controller over observed evidence. The core research question from Phase 1 is whether original-source verification of graph edges adds measurable value to adaptive retrieval and citation support. HALT, SAFE and PropRAG motivate separate controls for per-hop stopping, passage-based verification and graph-path retrieval. [Formal problem](../../research/mathematical_formulation.md) · [Phase 1 report](../research/phase_1_summary.md)

| Deliverable | Main decision |
|---|---|
| [State and action space](../../research/state_action_definition.md) | Track graph, verified evidence, frontier, observed blockers, attempts and remaining resources. Each nonterminal action reserves resources and consumes one round. |
| [Provenance verification](../../research/provenance_verification_model.md) | Link each edge to versioned original spans and preserve support, contradiction, insufficiency and uncertainty. |
| [Sufficiency](../../research/evidence_sufficiency_model.md) | Rank coherent witnesses by weakest hop, relevance and uncertainty. Require complete coverage within a single binding. |
| [Adaptive policy](../../research/adaptive_policy_design.md) | Start with a deterministic rule and reserve bandit experiments for initial routing with adequate action coverage. |
| [Stopping and abstention](../../research/stopping_and_abstention.md) | Require pre-draft support and a current checked draft to answer. Continue only with a useful feasible action. Distinguish scope, contradiction, resource and search failures. |
| [Objective and reward](../../research/objective_and_reward_function.md) | Maximize expected grounded correctness under costs and hard budgets, with explicit unsupported-answer and missed-answer penalties. Tune rules without RL. |
| [Pseudocode](../../research/agra_pseudocode.md) and [flowchart](algorithm_flow.md) | Show the full sequence from query admission to verified answer or abstention. |
| [Complexity](../../research/computational_complexity.md) | Bound search, graph visits, verifier calls, witness enumeration and total rounds. Meter actual latency and resource use. |
| [Validation and ablations](../../research/mathematical_validation_plan.md) | Cross provenance and stopping at matched candidate exposure, then compare live routing, score, graph and conflict ablations with independent evaluation. |

## Unresolved decisions

- Freeze admissible corpora, versioned graph extraction and provenance granularity.
- Choose question decomposition, binding enumeration caps and allowable alternative chains. Pilot false-complete witnesses and missed valid witnesses.
- Select verifier, resampling and calibration cohorts, score thresholds, and the adjudication rules for joint support and scope.
- Fix round and cost limits, resource reservations, output context and precise tie mapping. Verify timeout behavior with the selected service.
- Preregister cost scales, F1 noninferiority margin, inference clusters, minimum effect of interest and sample size using development data.
- Decide whether router supervision or a bandit adds value after rule-based replay. Sequential RL requires evidence of delayed traversal value and adequate trajectories.

## Phase 3 recommendation

After human approval, freeze the corpus and admissible tracks. Audit a small development sample of provenance records and matched prefixes, then test budget, conflict and termination edge cases in the experimental harness. Use that pilot to lock thresholds and preregister the provenance-by-stopping experiment before held-out evaluation. This specification establishes conditional properties and experimental hypotheses. Effectiveness, calibration and novelty remain unverified. [Specification index](agra_specification.md) · [Notation](mathematical_notation.md)
