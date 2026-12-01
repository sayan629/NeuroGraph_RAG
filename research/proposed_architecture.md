# Proposed NeuroGraph-RAG architecture

| Component | Classification | Role |
|---|---|---|
| Query understanding | Existing technique | Normalize question and identify entity mentions and constraints |
| Query complexity estimator | Experimental research component | Predict initial routing features and compare with fixed routes |
| Adaptive retrieval controller | Proposed AGRA component | Select next action based on uncovered requirements and budget |
| Dense retriever | Existing technique | Find semantically related source passages |
| Sparse retriever | Existing technique | Find lexical and entity-name matches |
| Knowledge graph retriever | Existing technique | Link seeds and expand bounded neighborhoods over a source-derived graph |
| Evidence fusion | Existing technique | Merge ranks and deduplicate stable IDs while retaining lineage |
| Evidence reranking | Existing technique | Rank candidate passages or paths for query and hop relevance |
| Evidence quality evaluator | Experimental research component | Estimate hop support, contradictions and uncertainty from spans |
| Adaptive stopping controller | Proposed AGRA component | Choose continue, answer or abstain using evidence and budget |
| Grounded answer generator | Existing technique | Produce answer and claim-level citations from selected evidence |
| Citation verification | Experimental research component | Check IDs and cross-span entailment, return failure reasons |

```mermaid
flowchart TD
  Q[Question] --> U[Query understanding]
  U --> C[Query complexity estimator]
  C --> A[Adaptive retrieval controller]
  A --> D[Dense retriever]
  A --> S[Sparse retriever]
  A --> G[Knowledge graph retriever]
  I[Source passages and span-linked graph] --> G
  I --> D
  I --> S
  D --> F[Evidence fusion]
  S --> F
  G --> F
  F --> R[Evidence reranking]
  R --> E[Evidence quality evaluator]
  E --> T{Adaptive stopping controller}
  T -->|Continue| A
  T -->|Enough support| L[Grounded answer generator]
  T -->|Budget or unresolved evidence| X[Abstain]
  L --> V{Citation verification}
  V -->|Verified| O[Answer with citations]
  V -->|Failed and resources remain| A
  V -->|Failed at budget limit| X
```

Offline, derive passage IDs, indexes and graph edges from the same frozen corpus. Record extractor version, relation, source passage and span offsets. Online, predict requirements from the question and seed candidates with routed retrieval. Merge and rank hits while preserving origin. Expand around a supported seed if a neighboring passage can help resolve an uncovered requirement. Check proposed relations against source spans. The controller receives coverage, contradictions, remaining budget and any citation-verification failures. Continue only while a permitted action remains, produce a cited answer when support is sufficient, or abstain with a reason. During evaluation, record timeouts, budget exhaustion and citation failures. Each return to the controller consumes a bounded retry or retrieval allocation.
