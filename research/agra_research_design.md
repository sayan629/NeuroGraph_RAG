# AGRA research design

AGRA is a family of candidate retrieval controllers. Begin with interpretable rules so that evaluation can attribute any effect to evidence signals. The main candidate estimates whether the graph's proposed connections are supported by original source text and whether those connections fill gaps necessary for the answer.

## State, actions and signals

| Element | Initial design |
|---|---|
| Retrieval state | Query constraints and predicted hop requirements, entity candidates, evidence IDs and spans, explored frontier, unresolved requirements, channel ranks, support and contradiction flags, prior actions, cache status, cumulative and remaining resources |
| Query complexity | Entity count and ambiguity, temporal and comparison cues, relation dependencies, predicted decomposition depth and initial retriever agreement. Use only features available at decision time |
| Actions | Dense, sparse, parallel hybrid, rewrite and retrieve for a particular requirement, expand selected graph seeds, rerank a bounded pool, verify candidate spans, answer or abstain. Cap attempts and log actions that fail |
| Evidence sufficiency | Validate span linkage, score whether spans support each inferred requirement, check entity/temporal agreement and joint chain completeness. Calibrate on labeled development data including alternative valid chains |
| Graph expansion | Prioritize unresolved requirements near corroborated seeds. Bound depth and visits, guard against cycles and repeated passages, and use text fallback when seeds are missing or ambiguous |
| Stopping | Compare fixed depth, global context score, HALT-style per-hop checking and span-verified per-hop scores. Stop with an answer at calibrated support and acceptable contradiction risk. At the cap, abstain when the evidence gate fails. Log the trigger |
| Cost | Estimate next-step latency and usage by channel, batch size, predicted tokens and cache state. Account for both online and amortized graph build. Replay isolates outcomes and live runs estimate actual latency |

Use question-derived requirements and update them only through logged evidence-based rules. Missing-span labels used for experimental perturbation stay out of controller state. Finish with citations validated against source IDs and supporting spans. Preserve the trace for intervention tests.

## Policy options

| Policy | Strength | Weakness | Data and compute |
|---|---|---|---|
| Rule-based adaptive policy | Traceable decisions and direct ablations | Threshold interactions and transfer sensitivity | Small development calibration set and replay traces, low training cost |
| Supervised routing or stopping | Learns interactions and can use calibrated probabilities | Confounded by noisy oracle labels or observed-policy selection bias | Labeled or counterfactual replay across actions, moderate training and labeling cost |
| Contextual bandit | Optimizes a route choice using quality and cost feedback | One-step credit assignment, logged action coverage required for offline evaluation | Route outcomes or randomized logged propensities and exploration, moderate rollout cost |
| Sequential RL | Can learn long-horizon effects of exploration | Sparse and noisy reward, reward gaming, expensive and hard to attribute effects | Many varied interactions, reliable reward and separate held-out evaluation, potentially high cost |

Use rules for the first controlled experiments and supervised thresholds where labels support them. Consider a bandit for initial routing when counterfactual outcome coverage is adequate. Revisit sequential RL only if rollout evidence suggests long-horizon gains that simpler policies miss. Define the precise objective, state variables, stopping guarantees and policy constraints in Phase 2.

## Experiment sequence

First audit graph-span mapping and scorer calibration. Then replay shared candidate streams with provenance checking toggled and each stopping rule applied. Run the live controller with matched caps. Probe missing-middle-hop spans, misleading endpoint citations, entity swaps, and natural contradictions without exposing test perturbation labels. Publish traces, costs, calibration diagnostics and bootstrap intervals in the experimental phase. [Hypotheses](hypotheses.md) · [Baselines](baseline_methods.md)
