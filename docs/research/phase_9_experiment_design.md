# Phase 9 Experiment Design

## Status and source of truth

This document preregisters the evaluation structure, not favorable outcomes. The approved Phase 1
definitions remain authoritative in [`research/research_questions.md`](../../research/research_questions.md)
and [`research/hypotheses.md`](../../research/hypotheses.md). The Phase 9 brief's RQ descriptions
are treated as experiment groupings; they do not rename the approved RQs. H1–H6 and the shared
analysis plan are not changed. The original Phase 2 objective and state model remain unchanged.

## Objective and design

Investigate whether source-span-aware adaptive retrieval improves evidence reliability, citation
correctness, and answer quality at controlled retrieval cost. The primary approved contribution
questions are RQ2 and RQ4; RQ1, RQ3, RQ5, and RQ6 remain secondary/other approved questions as
specified in Phase 1. Separate evidence correctness from answer correctness.

Experiments use frozen dataset release/split, allowed corpus snapshot, model/provider, prompts,
retrieval and graph configuration, budget, query plan, metric version, and seed. Primary endpoints,
any F1 noninferiority margin, missing-run policy, multiplicity family, and power plan must be frozen
using development data before a held-out test is inspected. No numerical margin is introduced here.

## Hypothesis mapping and analysis contract

| Approved hypothesis | Null and alternative | Variables and controls | Comparison and analysis |
|---|---|---|---|
| H1 / RQ1 | H0: at matched mean budget, query-conditioned routing does not improve answer token F1 over fixed allocation. H1: it improves it. | IV: routing policy. DV: answer F1, EM, action distribution. Control branch implementations, evidence, mean budget; stratify by hop/type. | E4/AGRA routing vs fixed allocation. Paired cluster bootstrap CI; test and rejection rule frozen before test. |
| H2 / RQ2 | H0: source-verified stopping fails the prespecified F1 noninferiority criterion or does not reduce mean calls. H1: both noninferiority and fewer calls hold. | IV: stopping policy. DVs: answer F1 and calls; citation-gated quality/cost secondary. Control common ordered candidate stream, verifier, candidate limits and budgets. | Fixed depth, global sufficiency, HALT-style hop claims, source-verified coverage. Paired cluster bootstrap and one-sided predeclared noninferiority test; both endpoints required. |
| H3 / RQ3 | H0: targeted graph expansion does not improve complete-chain recall. H1: it improves it. | IV: graph expansion policy. DVs: complete-chain recall, hop coverage, F1, edge visits. Control graph snapshot, seed set, edge/candidate limits, online cost. | Iterative text vs fixed graph vs targeted graph. Paired cluster bootstrap; graph-free online budget matched. |
| H4 / RQ4 | H0: source-span verification does not improve joint correct-answer/complete-citation rate or reduce false links. H1: it does. | IV: evidence citation rule. DVs: joint outcome, citation precision/recall, invalid links. Control draft claims, candidates, evidence and corruption labels. | E6 vs E7 only for eligible matched replay. Paired binary test (McNemar) and paired cluster bootstrap; report coverage separately. |
| H5 / RQ5 | H0: cost-conditioned control does not improve the cost-quality frontier. H1: it improves at least one preregistered operating point without moving other controls. | IV: cost-aware routing. DVs: grounded-correct yield, coverage, latency, measured provider cost. Control generator, device/concurrency, budget grid, cache regime, usage volume. | Cost-unaware, cost-conditioned, classifier and static-depth variants; report nondominated points and paired intervals. |
| H6 / RQ6 | H0: validation-calibrated evidence gating does not reduce selective risk at matched coverage. H1: it does. | IV: evidence gate/threshold. DVs: risk-coverage, false acceptance/rejection, Brier only for meaningful probabilities. Control same drafts/context, paired original/perturbed labels; thresholds selected on validation only. | Evidence gate vs generator confidence / unconditional answer. Paired binary/categorical tests and intervals; held-out transfer is separate. |

Reject an alternative when its preregistered test and decision criterion are not met; state
inconclusive when the interval/sample does not distinguish the hypotheses. Statistical significance
alone is not practical importance. Paper-reported values are context, never project results.

## Systems and pairing

## Metric definitions and denominators

Use the approved Phase 1 definitions in [`research/evaluation_metrics.md`](../../research/evaluation_metrics.md)
and Phase 8 definitions in `answer_grounding_evaluation.md` / `citation_metrics.md` where defined.
The following implementation formulas make missingness explicit:

- **Exact match:** normalized prediction equals any normalized reference (lowercase, remove
  punctuation/articles, collapse whitespace); unavailable when no reference answer exists.
- **Token F1:** multiset token overlap, harmonic mean of token precision and recall, maximum across
  answer aliases; unavailable without a reference. Report alongside, not as a substitute for,
  evidence correctness.
- **Retrieval Recall@K / Precision@K / MRR / nDCG:** use existing
  `app.services.evaluation.evaluate_ranking`; recall denominator is number of gold relevant IDs,
  precision denominator is K, MRR uses first relevant rank, nDCG uses graded gain and ideal ranking.
  The existing helper returns numeric zero when no gold relevant IDs exist; Phase 9 reporting must
  surface the zero-support count and exclude those rows from recall denominators rather than
  presenting that value as observed recall.
- **Supporting-fact recall / evidence coverage:** retrieved gold support identifiers divided by all
  annotated gold support identifiers. Evidence precision is correct retrieved evidence divided by
  retrieved evidence; evidence F1 is their harmonic mean. Missing gold supports yield `null`.
- **Source-span validity / complete-witness rate:** valid spans / assessed spans and complete
  witnesses / assessed examples respectively; omit the metric (`null`) when the denominator is zero.
  Relation support precision/recall and contradiction precision/recall use the standard binary TP/FP/FN
  formulas against adjudicated labels only.
- **Citation precision/recall/coverage:** cited canonical references matching adjudicated gold
  references / all cited references; matching gold references / all gold references; and cited,
  supported references / all gold references. Unsupported claim rate is unsupported cited claims /
  cited claims. A citation's presence alone does not imply support. Claim-level correctness requires
  Phase 8 claim annotations; it cannot be inferred from citation IDs alone.
- **Abstention precision/recall/F1:** treat abstention as the positive class against annotated
  unanswerability. Answerable coverage is answered answerable examples / all answerable examples.
  Risk is incorrect answered examples / answered examples; plot risk against coverage only when a
  meaningful confidence or explicit acceptance ordering exists.
- **Efficiency:** retain raw counts of retrieval, graph, verification, and generation calls; report
  latency and measured provider cost/token totals only where instrumentation supplies them. No
  extrapolation or imputation; missing cost remains null. Aggregate count sums, latency p50/p95 and
  cost by the frozen run configuration.

Macro-average per-example metrics within a dataset/split first and report dataset-specific results;
pool only if the aggregation is preregistered. Report per-example denominators and missing counts.
Do not turn an unavailable metric into zero.

E1–E7 definitions, fidelity, and unavailability are in
[`phase_9_baseline_protocol.md`](phase_9_baseline_protocol.md). A1–A7 isolation rules are in
[`phase_9_ablation_protocol.md`](phase_9_ablation_protocol.md). E6/E7 uses Phase 7 paired replay;
only `candidate_stream_matched=true` records with matching snapshot, budgets, plan, candidate
references, and graph assertion IDs are eligible. Every attempted and excluded pair remains in the
raw artifact with a reason.

## Reproducibility and current readiness

The local adapter accepts configured files and does not download. It preserves raw examples, IDs,
answers and available supporting evidence, and emits hashes and deterministic sample IDs. No corpus
snapshot, source-span annotations, provider configuration, or benchmark data is currently present.
Therefore this phase can validate infrastructure with synthetic fixtures only; no RQ/H result can be
estimated until preregistration and data preparation are complete. See the readiness assessment and
[`phase_9_results.md`](phase_9_results.md).
