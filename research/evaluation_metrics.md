# Evaluation metrics

Score by dataset and macro-average over eligible queries. Lock answer normalization and evidence granularity. Deduplicate stable evidence IDs and report missing labels, denominators and judge disagreement.

| Metric | Definition and calculation | Limitation | Tool and human role |
|---|---|---|---|
| Exact match | Mean binary match to a normalized reference or accepted alias | Valid aliases may be absent | Official scorer, sampled human alias audit |
| Token F1 | Harmonic mean of precision and recall from multiset token overlap, maximize across allowed aliases | Can reward partial wrong answers | Official scorer, human audit of semantic mismatches |
| Recall@K | Unique relevant items retrieved in top K divided by gold relevant items | Incomplete judgments and granularity affect scores | trec_eval or ir_measures, human alternate-support audit |
| Precision@K | Relevant unique hits in first K divided by K, with unfilled ranks scoring zero | Valid unlabeled hits can be penalized | trec_eval or ir_measures, human audit of unjudged hits |
| MRR | Mean reciprocal rank of first relevant hit, zero if absent | Ignores remaining hops | trec_eval or ir_measures, reference labels sufficient |
| nDCG@K | Discounted gain through K divided by ideal discounted gain, using gain 2^grade minus 1 and log2(rank+1) discount | Relevance may be incomplete, conjunction is weakly represented | trec_eval or ir_measures, humans for new grades |
| Faithfulness | Supported atomic output claims divided by all assessed claims. Allow joint entailment | Decomposition and entailment errors, support differs from external truth | ALCE-style entailment or RAGAS diagnostic with blinded human audit |
| Citation accuracy | Support-bearing links divided by emitted links. Also report citation recall as claims fully supported by the cited set divided by claims requiring citations | One individually relevant link may leave a joint claim unsupported | ALCE-inspired scoring plus ID validation, human audit of joint support |
| Evidence coverage | Supported required hops divided by required hops. Complete-chain recall is share of eligible questions with all hops recovered | Alternative reasoning paths and noisy decomposition | Compare against labeled hops, triples or declared paragraph proxies, humans adjudicate alternatives |
| Retrieval latency | End-to-end wall time for retrieval control from first entry to final exit. Report p50 and p95, plus full-request latency | Cache, load, I/O and parallelism matter | Monotonic telemetry, no human scoring |
| Number of retrieval operations | Count backend requests by channel and report rounds, graph expansion actions and edge visits separately | Calls have unequal cost | Structured action logs, no human scoring |
| Token consumption | Sum input and output tokens by stage and model, with cached and billed counts separately | Tokenizers and provider charging conventions differ | Pinned tokenizer or API telemetry, no human scoring |
| Computational cost | CPU and accelerator time, memory, and billed usage. Report per-query online cost plus build cost divided by stated workload volumes | Pricing and amortization assumptions can change rankings | Host metrics and recorded rate sheet, no human scoring |
| Hallucination rate | Share of assessed claims unsupported or contradicted by study evidence, plus answered-query rate with any such claim. Report labels separately | Unsupported claims can be true, and abstention changes the denominator | FActScore-style decomposition with blinded human labels |
| Answer abstention quality | Coverage is answered/all. Selective risk is incorrect or unsupported among answered. Report risk–coverage and false acceptance or abstention by answerability | Zero coverage has undefined risk, artificial unanswerable mix affects rates | MuSiQue-Full labels and threshold sweep with human sufficiency audit |
| Evidence consistency | Share of assessed evidence sets free of unresolved contradictions about the same entity, date and scope | Sparse evidence can appear consistent, apparent contradictions can reflect scope | Span-linked contradiction scorer with human adjudication |

Track **grounded-correct yield** as correct, fully cited answers divided by all eligible questions. Citation precision is undefined when no links are emitted. Missing citations count against citation recall when required. For nDCG lock the convention for zero ideal gain. Use two independent blinded reviewers on a stratified sample, measure agreement before adjudication, report judge error by method and perturbation, and keep the runtime verifier separate from confirmatory outcome assessment. Report uncertainty and paired comparisons as specified in the [hypotheses](hypotheses.md).

[Official HotpotQA scorer](https://github.com/hotpotqa/hotpot) · [NIST trec_eval](https://github.com/usnistgov/trec_eval) · [ALCE paper](https://aclanthology.org/2023.emnlp-main.398/) · [Discounted cumulative gain](https://doi.org/10.1145/582415.582418)
