# Baseline methods

Use a shared versioned corpus and passage ID space per dataset track. The controlled comparison shares the reader, answer and citation prompt, reranking option, context cap and evidence permissions. Report published systems reproduced with native models in a separate reference panel and disclose every difference. A fixed strategy can compete at several depths.

| Arm | Method and source | Configuration to record | Fair comparison |
|---|---|---|---|
| N0 Naive RAG | One-shot dense retrieve-then-generate, operational definition inspired by Lewis et al. | Shared frozen dense index, unmodified question, top-k raw ordering, no reranker | Same reader and cap. If the controlled dense baseline has no reranker, collapse identical arms and label the alias |
| D1 Dense RAG | DPR-style dense passage retrieval | Checkpoint, tokenizer, chunking, normalization, metric, ANN parameters or exact search, top-k and shared reranker | AGRA uses the same dense channel and reranker where enabled |
| S1 BM25 RAG | Robertson–Zaragoza scoring, Lucene/Pyserini reference | Analyzer, title fields, k1, b, tie-breaking, top-k and shared reranker | Identical corpus and sparse index used in AGRA |
| H1 Hybrid RAG | Dense and BM25 with RRF | Channel depths, fusion constant, duplicate IDs, rerank depth, candidate/context caps | Charge both search calls, measure parallel elapsed time |
| G1 Fixed graph RAG | HippoRAG-style associative graph with fixed expansion or PPR | Snapshot, extraction and entity linking, traversal limits, seeds, scoring and top-k | Share graph and source spans with AGRA. Production-like HippoRAG 2 and PropRAG are secondary comparisons |
| A1 Adaptive RAG | Jeong et al. classifier routes to zero, single or iterative search | Training labels and checkpoint, route counts, maximum rounds, text query rewrite and cap | Reuse same action inventory for causal routing ablation. Also report text-only published-style route |
| A2 AGRA | Evidence-conditioned hybrid retrieval and graph expansion with provenance-aware stop | Features, thresholds, calibration split, graph limits, citation verifier, fallback and resource caps | Compare across a development-locked grid and report all variants |
| T1 Iterative text | IRCoT-style multi-step retrieval | Rewrite prompt, model, rounds, evidence merge rule | Same budget and passage pool, isolates the graph |
| T2 Stopping controls | Fixed depth, FLARE-inspired confidence, global sufficiency, HALT-style generated hop claims | Same candidate stream, verifier model/token limits, adjudication and hard caps | Replay candidates for stopping only, then perform live evaluation |
| X1 Reference methods | IndexRAG, MBA-RAG, SAFE, EfficientRAG, Self-RAG, Corrective RAG, ReAct and Search-R1 | Native checkpoints and index build, model and evidence differences, eligibility | Prioritize IndexRAG and MBA-RAG. Report native differences and keep external web arms separate |

D1 may be defined as the shared dense ranker plus reranking, with a matched reranking ablation across all retrieval families. Include closed-book and gold-evidence reader diagnostics. The latter sets a reader-side reference ceiling under benchmark evidence and never provides test evidence to ordinary retrieval arms.

## Reproducibility and comparison protocol

- Freeze document manifests, train/dev/test IDs, index inputs and hashes, graph snapshot and provenance schema, preprocessing and ranker settings, checkpoints, prompts and API model revisions where exposed.
- Development-tune depths, fusion, scores and thresholds with comparable search budgets. Lock test before evaluating. Track data splits, parameter grids, seeds and per-question traces with model outputs, candidate IDs, costs and failure outcomes.
- Evaluate native distractor and open-corpus tracks separately. Standardize answerability rules and charge verifier, reranker and rewrite usage across systems. Report warm and cold runs, cache policy, parallelism and index amortization at predefined volumes.
- Start with matched replay on a common candidate stream. Cross evidence representation and stopping while holding candidate order fixed, then measure live interactions and wall time. Change routing, graph expansion and provenance one at a time for attribution.

See the [paper records](literature_review.md) and [hypotheses](hypotheses.md).
