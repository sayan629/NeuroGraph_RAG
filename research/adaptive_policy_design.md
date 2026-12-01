# Adaptive policy design

Let $\mathcal F(s)$ denote nonterminal candidates that satisfy action-specific preconditions, remaining rounds and componentwise resource reservations. The reference $\pi(a\mid s)$ is a point mass on the first action selected by the following priorities, with a fixed published tie order across IDs and action types.

1. Release an eligible checked draft.
2. If a witness passes the pre-draft gate and draft/check is feasible, execute it.
3. If existing eligible spans can decide a missing or conflicted requirement, consider bounded verification before requesting more evidence. Skip already assessed input versions. Rerank a changed active pool when it is needed to expose a compatible context, at most once per pool version.
4. With an empty evidence pool, choose sparse for a precise entity or rare term signal, dense for paraphrase-heavy questions, or hybrid for mixed or high-complexity queries when affordable. If the preferred route is unavailable, choose the next legal text route. After seeding, use bounded graph expansion from corroborated seeds for an uncovered relation with an applicable frontier. Use a targeted text query for an unlinked or disputed hop, switching channels when a previous route stalled. After a failed draft, focus on the failed claims with new evidence.
5. If no admissible useful action remains, abstain. Record the cause.

Within each priority class rank admissible operations by the deterministic proxy $\widehat g(s,a)/(1+\widehat c_{\rm norm}(s,a))$. The gain proxy is a frozen ordinal unit-range score derived from candidate alignment with unresolved obligations, frontier eligibility, expected deduplication and whether the action can alter an identified blocker. The cost estimate is a nonnegative dimensionless scalar on fixed reference scales. Neither proxy controls resource feasibility. Without fitted estimates use a locked rank rubric and explicit per-action reservation for normalized cost. Filter declared no-progress candidates. Observed zero gain does not prove that every other route will fail.

| Policy | Data and sample efficiency | Cost and reproducibility | Research role |
|---|---|---|---|
| Rules | Development labels and pilot traces suffice for thresholds and priorities | Low training cost, reproducible with frozen versions and fixed tie order | Primary component attribution |
| Supervised policy | Grouped candidate or outcome labels, with exposure and selection accounted for | Moderate training, directly audit calibration and routing errors | First extension for scoring or routing |
| Contextual bandit | Exogenous query features, complete replay of route outcomes or randomized logs with positive propensities | Moderate exploration and off-policy estimator variance, reproducible with logged route probabilities | Optional choice among complete initial routes, with downstream policy fixed |
| Sequential RL | Repeated trajectories, coverage of legal actions, independent terminal labels and reliable credit assignment | Largest rollout cost and greater seed and reward sensitivity | Consider only when fixed-budget pilots show delayed effects beyond simple controllers |

A repeated myopic bandit at each step cannot generally optimize delayed effects of traversal. Assess an initial-route bandit against exhaustive replay or randomized, supported logging. Compare with a supervised cost-aware router and include confidence intervals for off-policy estimates. Formulate a constrained partially observed sequential problem only if trajectory experiments justify it. Apply the same legal mask and release rules to learned policies. [MBA-RAG](https://aclanthology.org/2025.coling-main.218/) · [State and action definition](state_action_definition.md)
