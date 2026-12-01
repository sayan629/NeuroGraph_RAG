# Evidence sufficiency model

Fix the query analysis and verifier configuration. Let $H_t$ contain candidate plans $h$, each a nonempty finite set of mandatory obligations $J(h)$, with shared entity bindings and constraints. A witness $w$ consists of a plan, one coherent binding and an evidence bundle per obligation. Enumerate a bounded, deterministically ranked family $\mathcal W_t$ drawn from $E_t$ and $G_t$. Partial witnesses retain missing obligations. Enumerate candidate bundles using IDs, scoped bindings and frozen retrieval ranks before asking for their verdicts. Unassessed bundles enter the pending verification queue with zero support and never need to pass the draft gate to be scored. Comparison questions can require two branches plus an ordering operation. Verified facts for unrelated bindings cannot be combined. All selected witness spans must fit the actual draft context.

For each $j\in J(h)$, let $p_j(w)\in[0,1]$ be the bounded entailment score of its selected span bundle. Set it to zero when missing, invalid or unverified. For a graph-backed obligation cap $p_j(w)$ by the minimum original-span support score among its relied-upon edges. Let $I_j(w)$ be one when that obligation passes the supported verdict, has all required edges verified, and satisfies its binding constraints. Define

$$
M(w)=\min_{j\in J(h)}p_j(w),\qquad
K(w)=\frac{\sum_{j\in J(h)} I_j(w)}{|J(h)|}.
$$

Let $L(w)$ be the mean normalized query relevance across mandatory bundles with missing bundles scored zero. Let $D_s(w)$ be the ratio of distinct origins to cited passages, $R_d(w)$ the mean pairwise similarity of repeated content, and $X(w)$ the share of obligations with unresolved applicable contradictions. Let $U(w)$ be the maximum uncertainty among mandatory judgments, assigning one to missing judgments. Diversity and redundancy use frozen origin grouping and text similarity conventions. Empty evidence gets zero diversity and redundancy. Fewer than two passages give zero pairwise redundancy. $D_s$ is a diagnostic without a universal minimum, since one passage can support multiple obligations. Complete coverage is $K=1$ with compatible bindings, and outranking partial evidence cannot override required hops.

The experimental reference uses a minimum-hop score moderated by relevance and uncertainty. Define the bounded score

$$
 S(E_t,V_t,G_t,q)=
 \max_{w\in\mathcal W_t} M(w)L(w)(1-U(w)),
 \qquad \max\varnothing=0.
$$

The reference scorer is a deterministic function of the inputs and the frozen configuration, which supplies the question-derived plans and deterministic bundle enumeration. Use local scores derived from stored judgments only. A policy with online plan repair must include the current plan family explicitly in the scorer input. Retain per-witness values and compute the answer gate on **one witness**. The aggregate maximum is telemetry, so a high score from one witness cannot combine with coverage or provenance from another. Source diversity, redundancy and contradiction rate stay in $C_t$ for routing, diagnosis and optional learned scoring. Unresolved material contradiction remains a separate veto even when its rate is small. A raw score here is a heuristic.

| Aggregation | Use and weakness |
|---|---|
| Weighted linear | Nonnegative simplex weights over bounded features and inverted penalties give a unit-range score. Compensatory scoring can hide a missing required hop |
| Multiplicative | Downweights weak components, sensitive to near-zero inputs and plan size. A product of correlated scores is not a joint probability |
| Minimum-hop | Exposes the bottleneck, sensitive to noise and long or over-decomposed plans |
| Learned evidence score | Fit a regularized model over witness features and interactions. Audit shift and shortcut use |
| Calibrated probability | Define a target such as independently judged sufficiency of the full witness. Calibrate on separate grouped data and validate reliability at operating thresholds |

Select thresholds by grouped development search with grounded-correct yield and cost constraints. If learning weights, fit on train data and choose hyperparameters and calibration on separate folds. Audit maximum-over-witness inflation and hop-count and origin effects. Evaluate the complete selection pipeline, including cap-related missed witnesses. [Calibration methodology](https://proceedings.mlr.press/v70/guo17a.html) · [Stopping rules](stopping_and_abstention.md)
