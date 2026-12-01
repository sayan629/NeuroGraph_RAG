# Answer grounding evaluation protocol

This document defines a reproducible protocol and reports no benchmark results.

## Automated measures

- Claim support precision = supported generated factual claims / all generated factual claims.
- Claim support recall = supported required plan claims / all required plan claims.
- Unsupported claim rate = unsupported or partially supported factual claims / all generated claims.
- Evidence coverage = required plan relations with at least the required eligible passage and source-group counts / all required relations.
- Abstention accuracy = correct abstentions plus correct releases / all annotated examples, where correct release requires every gold critical claim supported.
- Answer completeness = required gold relations expressed in released claims / all required gold relations.

Report per-query results and macro averages; do not pool claims as independent samples.
Include Phase 7 plan status, source verification mode, verifier/provider version, thresholds,
snapshot, and outcome. Mark lexical verifier scores as uncalibrated.

## Human annotation

Annotators must label required atomic relations, source-span entailment, contradiction,
uncertainty, citation correctness, and whether abstention was warranted. Use two independent
annotators and adjudicate disagreements before computing semantic quality metrics. Dataset
selection, annotation, and full benchmark execution are outside Phase 8.

## Reproduction

Pin dataset and snapshot identifiers, prompts, provider/model/config versions, decoding
parameters, verifier version, and environment. Record unavailable provider and timeout
rates. Never infer cost when token pricing or provider billing data is absent.
