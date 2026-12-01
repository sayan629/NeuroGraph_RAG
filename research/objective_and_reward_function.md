# Objective and reward function

Let $A^\star\in\{0,1\}$ denote independent answerability under the allowed evidence, $Y_{\rm ok}\in\{0,1\}$ independent answer correctness, and $J_{\rm cite}\in\{0,1\}$ complete valid citations for all required answer claims, including source support for relied-upon graph relations. Let $P_f\in\{0,1\}$ indicate an unsupported or contradicted factual answer. These are training or evaluation labels. Runtime cannot consult them.

Define terminal utility $u$. An ANSWER earns $Y_{\rm ok}J_{\rm cite}-\lambda_f P_f$. An ABSTAIN earns $-\lambda_m A^\star$. Assign positive weights $\lambda_f,\lambda_m$ from a prespecified risk and missed-answer trade-off. Report sensitivity and coverage. Correctly abstaining on an unanswerable query avoids a penalty. A risk ceiling and/or minimum grounded-correct yield can prevent a degenerate operating point from being accepted as viable.

Fix $b_i^{\rm ref}>0$ in each budget coordinate's own units and weights $\rho_i\ge0$ summing to one. Set $\tilde c_t=\sum_{i=1}^{m}\rho_i c_{t,i}/b_i^{\rm ref}$. Report raw units separately. The scalar cost is dimensionless and can exceed one. Avoid charging derived monetary cost alongside all underlying components unless explicitly weighted as an additional preference. Let $\lambda_c\ge0$ define relative cost. The candidate policy objective is

$$
\max_\pi\ \mathbb E_\pi\!\left[u-\lambda_c\sum_{t} \tilde c_t\right],
\quad c_t\preceq\bar c(s_t,a_t)\preceq B_t,
\quad \#\{\text{nonterminal rounds}\}\le T.
$$

The sum covers charged operations, with admission and emission costs booked consistently in total online reporting. Hard-resource constraints apply pathwise. Fixed setup costs cancel only in the controlled contrast where they are shared, and are retained for end-to-end accounting. Optional statistical constraints include answerable-query coverage minimum or a selective unsupported-answer ceiling whenever answer coverage is positive. If optimized, state those as population targets and audit independent confidence bounds.

For a sequential extension use per-operation reward $-\lambda_c\tilde c_t$ and terminal reward $u$ with undiscounted finite horizon. The answer-quality term is joint with citation completeness. Support and coverage are separately tracked outcomes and gate inputs instead of positive rewards for every low-level feature. The unsupported and contradiction penalties share one incident indicator so a contradicted claim does not incur both penalties. Sparse terminal utility motivates evaluating trajectory replay before considering RL. Avoid paying for incremental claims, repeated passages, artificially short answers or visible evaluator approval. Audit alternative valid citations, denominator shifts, false abstention and reward-model exploitation.

The reference optimizes a finite set of rule and threshold settings on training and development replay, then selects an operating point on held-out development under preset resource and risk priorities. Final metrics are independently estimated EM/F1, grounded-correct yield, chain coverage, false answers and abstentions, and cost. Runtime thresholds come from the stopping specification. [Evaluation metrics](evaluation_metrics.md) · [Validation plan](mathematical_validation_plan.md)
