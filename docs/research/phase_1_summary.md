# Phase 1 report

## Research overview

NeuroGraph-RAG studies how to gather enough evidence for reliable multi-hop QA while limiting retrieval effort. The Phase 1 [literature review](../../research/literature_review.md) covers 31 works and records publication status, source dates, reported results and limitations. This phase establishes hypotheses and evaluation designs.

## Existing work and recommended contribution

- **HALT** already stops when the accumulated text supports each expected hop claim. Its generated-claim condition is the relevant comparison. [HALT](https://aclanthology.org/2026.findings-emnlp.343/)
- **SAFE** already uses passage-verified, KG-grounded reasoning units during generation. It provides a close reference for the provenance check in AGRA. [SAFE](https://aclanthology.org/2026.emnlp-main.853/)
- **PropRAG and HippoRAG 2** connect cross-document evidence through graphs. IndexRAG precomputes bridging facts and illustrates a competing point in the online versus offline cost trade-off. [PropRAG](https://aclanthology.org/2025.emnlp-main.317/) · [HippoRAG 2](https://proceedings.mlr.press/v267/gutierrez25a.html) · [IndexRAG](https://aclanthology.org/2026.findings-aacl.175/)
- **Adaptive-RAG, MBA-RAG and Self-RAG** demonstrate complexity routing, cost-sensitive routing and support-aware retrieval. ALCE and Sufficient Context supply reference designs for citation and answerability evaluation. [Adaptive-RAG](https://aclanthology.org/2024.naacl-long.389/) · [MBA-RAG](https://aclanthology.org/2025.coling-main.218/) · [ALCE](https://aclanthology.org/2023.emnlp-main.398/)

Fixed dense, BM25 and hybrid systems provide one-round controls. Graph retrieval connects related passages, while agentic search can change its actions as evidence arrives. Verification and stopping mechanisms already exist. The strongest remaining question is whether **checking graph relations against original source spans improves the quality and cost of hop-aware stopping**. Test this with matched candidates, a generated-claim HALT-style comparison and natural plus controlled evidence errors. The [comparison matrix](../../research/related_work_comparison.md) and [gap prioritization](../../research/research_gap_analysis.md) cover the seven candidate directions.

## Questions and hypotheses

| Question | Hypothesized effect |
|---|---|
| Does query-adaptive routing improve QA under a matched budget? | Higher answer F1 than a globally fixed allocation |
| Can source-verified hop stopping reduce retrieval with preserved answer quality? | Fewer calls at a locked F1 noninferiority margin. Incremental benefit versus HALT primarily where graph-to-text disagreement occurs |
| Does gap-targeted graph expansion recover more complete chains? | Higher complete-chain recall than fixed expansion at matched edge visits |
| Does graph-to-source verification improve attribution? | Higher correct-answer and complete-citation yield than edge-only or endpoint citations |
| Does cost-conditioned control improve the frontier? | Better grounded-correct yield at some budgets after charging verification and index work |
| Does calibrated abstention transfer under evidence defects? | Lower selective risk at matched answer coverage, with measurable transfer degradation |

See the [full research questions](../../research/research_questions.md) and [experimental hypotheses](../../research/hypotheses.md) for controls, dependencies and analysis.

## Datasets, baselines and evaluation

Use MuSiQue-Ans for multi-hop coverage and MuSiQue-Full for abstention within the supplied evidence pool. Use 2WikiMultiHopQA to audit relation-to-span mappings and HotpotQA fullwiki to test open-corpus transfer. Treat Bamboogle as a small optional challenge set. Keep native candidate settings distinct from open retrieval. [Dataset matrix](../../research/dataset_analysis.md)

Compare naive, dense, BM25, hybrid, fixed graph, Adaptive-RAG-style routing and AGRA with a shared generator and evidence permissions. Add iterative text retrieval, fixed depth, global sufficiency and HALT-style hop verification for mechanism tests. Measure EM/F1, ranked retrieval, evidence completeness, attribution and faithfulness, abstention, latency, calls, token usage and amortized cost. Use blinded human review for citation support and disagreement, paired uncertainty intervals, and locked test thresholds. [Baselines](../../research/baseline_methods.md) · [Metrics](../../research/evaluation_metrics.md)

## Architecture and design

The conceptual system routes the question to dense, sparse, and bounded graph retrieval. It fuses and reranks evidence while retaining provenance, checks hop coverage and contradictions, then continues, answers with verified citations, or abstains. An interpretable rule-based policy is the first experimental treatment. Supervised calibration and a contextual bandit are options if replay and labeling support them. Sequential RL requires evidence that long-term credit assignment adds value. [Architecture](../../research/proposed_architecture.md) · [AGRA design](../../research/agra_research_design.md)

## Scientific risks and unresolved decisions

The central risks are overlap with prior stopping and path search, incomplete gold evidence, graph extraction errors, shared evaluator bias and cost undercounting. [Risk register](research_risks.md)

| Unresolved decision | Evidence needed |
|---|---|
| Scope of the paper's contribution | Broader forward and backward citation search around provenance-aware graph retrieval and verification-aware stopping |
| Official test access and archive terms | Inspect frozen releases, evaluation mechanism and redistribution terms for each corpus |
| Corpus, graph extractor and edge schema | Pilot source mapping accuracy, evidence coverage, construction time and allowable licenses |
| Generated hop requirements and verifier | Development audit of missing hops, supported alternatives, contradictions and calibration transfer |
| Effect size and budget | Pilot variance, practical F1 noninferiority margin, latency caps and index amortization volumes |
| Generator and reference model revisions | Stable versioned models, hardware capacity and a comparable context limit |
| Citation adjudication protocol | Define support, contradiction, alternatives and sample strata, recruit independent raters |
| Phase 2 policy scope | Decide whether rule-based and supervised controls suffice based on calibration and graph audits |

## Phase 2 recommendations

After human approval, formalize observable state, actions, costs, sufficiency and stopping constraints. Resolve corpus access and define reproducible evaluation tracks before locking a protocol. Specify a factorial provenance-by-stop experiment, primary endpoints, sample size and thresholds. Prioritize matched replay and a small live pilot before committing resources to training a policy.

Phase 1 contains documentation and study proposals. It reports no AGRA experimental results or priority claim.
