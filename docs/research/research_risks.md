# Research risks

| Risk | Mitigation | Evidence to record |
|---|---|---|
| Insufficient novelty or overlap with GraphRAG, Adaptive-RAG, HALT and PropRAG | Expand citation search, compare directly and narrow claim to measured contribution of source-span verification | Overlap matrix with exact method distinctions, report negative effects |
| Dataset and label leakage | Freeze corpus, exclude QA labels and gold triples from graph inputs, keep same-document or entity-family groups together when possible | Hash index inputs and splits. Check near duplicates and run closed-book diagnostic |
| Test contamination in pretrained models | Document training cutoff and model version when known, stratify closed-book correct vs incorrect | Report overlap probes and residual uncertainty |
| Evaluation bias and weak evidence scores | Calibrate on development, blind two independent assessors and use an independent outcome verifier | Label guide, agreement, confidence intervals and model-judge errors by stratum |
| Retrieval latency | Exercise hard caps and measure cold and warm p50/p95 under specified concurrency | Time by stage, include verifier and retry latency |
| Graph construction errors | Require reversible edge-to-span mappings, audit linkage and retain text fallbacks | Edge error rates by relation, entity linking failures, source-only recovery |
| Hallucinated citations | Resolve citation IDs and verify cited spans jointly support the claim | Invalid IDs, misleading citations and missing citation rates |
| Computational costs | Prefer simple rules for initial trials. Account for index build, prompts, verification and runtime resources | Workload sensitivity and budget overruns |
| Reproducibility | Version corpus, graph, prompts, models and scripts in the experimental phase, pin vendor versions where possible | Immutable run manifests, environment notes and query traces |
| Benchmark evidence incompleteness | Preserve official results and adjudicate alternative chains on a stratified sample | Gold-label defects, adjusted sensitivity analysis and denominator changes |
| Underpowered attribution or selective reporting | Lock primary endpoints and power, run paired ablations and report all budget settings | Preregistered contrasts and intervals, timeout and failed-run accounting |
| Scope and license drift | Freeze evidence permissions and log release/archive terms | Corpus provenance and approval for redistribution where needed |
