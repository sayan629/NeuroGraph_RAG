# Stopping and abstention

Define a material contradiction as credible counterevidence to a mandatory obligation or factual draft claim under the same entity, temporal and semantic scope. Include eligible retrieved counterevidence even if reranking excluded it from the generation prompt. Presence of a resolved qualifier difference can be documented as non-conflicting. Weak disagreement below the contradiction threshold contributes to uncertainty and does not by itself count as a resolved claim.

For witness $w$, $N_{\rm bad}(w)$ counts distinct relied-upon graph edges lacking a supported original-span verdict. It excludes distractor edges and equals zero for a text-only witness. Let $J_{\rm conflict}(w)$ be the number of unresolved material contradictions for the plan and binding. Fix $\tau_S,\tau_U\in[0,1]$ on development. The **pre-draft gate** is existence of a witness satisfying all of

$$
K(w)=1,\quad N_{\rm bad}(w)=0,\quad J_{\rm conflict}(w)=0,\quad
M(w)L(w)(1-U(w))\ge\tau_S,\quad U(w)\le\tau_U.
$$

The per-verdict thresholds in the provenance model determine which contradictions count. Deployment may also impose a calibrated residual-risk bound when calibration evidence supports one. No empirical guarantee follows from the heuristic threshold.

The **release gate** requires a current draft/check pass for a witness that still meets the pre-draft gate. Validate stable citation IDs, offset bounds, and source membership. Check every mandatory factual answer claim against its cited set and reject irrelevant citations or unresolved contradictors. Verify that the conclusion answers the query and follows from the witness's binding and verified premises. If the draft changes the binding, it must be checked against a new eligible witness before release.

| Priority | Predicate | Decision |
|---|---|---|
| 1 | Release gate passes | ANSWER |
| 2 | Release gate fails and policy selects a feasible, useful action | RETRIEVE, including draft/check where eligible |
| 3 | Release gate fails and there is no such action | ABSTAIN |

Prioritize terminal release evaluation even at $t=T$ or when a hard retrieval coordinate is depleted. Feasibility already masks further operations. If admission or execution hits the declared deadline, emit the reserved abstention unless release is complete and deliverable on time. Otherwise preserve reason flags for material contradiction, insufficient evidence with exhausted rounds or resources, failed citation checks, uncertain support, exhausted routes, and attempted operations with no progress. Use a frozen primary-reason order and retain all flags. Lack of retrieval hits is a search failure signal. Emit outside-corpus only when declared scope or a justified exhaustive check establishes it. If scope is merely uncertain, record that uncertainty and use ordinary retrieval or insufficient-evidence abstention. Use this primary-reason order if multiple flags are present. Confirmed outside scope, deadline, unresolved material contradiction, round or resource exhaustion, citation failure, uncertain support, and then exhausted routes or insufficient evidence. A contradiction may justify further retrieval for a scoped resolution. If it remains at termination, the abstention can report that the available sources disagree without presenting a disputed answer. [Pseudocode](agra_pseudocode.md)
