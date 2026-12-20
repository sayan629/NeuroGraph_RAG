# Phase 9 Compatibility and Experiment-Readiness Assessment

**Prepared:** 2026-12-01  
**Repository:** `D:\NeuroGraph-RAG`  
**Reviewed commit:** `0d12d41260a5ffeaa41f3e08f4286605f4e4a318`  
**Assessment status:** Ready for bounded Phase 9 implementation; no benchmark outcomes available.

## Repository and phase state

The repository was clean at the reviewed commit (`git status --short` returned no changes). The
database migration head is `0008_scope_answer_evidence_ids`. The existing Phase 8 work is therefore
committed and does not need isolation. Phase 1–8 research, APIs, and implementations remain the
source of truth and are outside the scope of this phase's changes.

## Source-of-truth and naming conventions

The Phase 9 brief lists several Phase 1 artifacts under `docs/research/`, but their authoritative
versions are in the repository's top-level `research/` directory: `research_questions.md`,
`hypotheses.md`, `dataset_analysis.md`, `baseline_methods.md`, and `evaluation_metrics.md`.
`docs/research/research_foundation.md` indexes this foundation. Phase 9 must link to those files,
not create duplicate copies or revise their approved content.

The Phase 2 mathematical model is in `research/mathematical_formulation.md` and its supporting
state, objective, and stopping documents. Phase 9 is evaluation-only: no equation, information
boundary, action, terminal decision, or production AGRA policy change is implied.

## Existing architecture relevant to evaluation

- Phase 4 exposes dense, sparse, and hybrid retrieval and `app.services.evaluation.evaluate_ranking`
  (Recall@K, Precision@K, MRR, nDCG). `app.services.benchmark` already reads a TOML configuration,
  calls the retrieval API, and creates JSON output with exclusive-create semantics.
- Phase 5 maintains snapshot-scoped graph relations and evidence provenance.
- Phase 6 provides relation-level source-span verification and classification, calibration, and
  operational metric helpers in `app.services.verification_evaluation`. Its scores are not a
  substitute for answer or citation correctness.
- Phase 7's production controller and paired-replay endpoint are present. The approved ablation
  protocol requires the replay output's `candidate_stream_matched=true`; verification is rerun under
  the recorded verifier configuration. The live paired path has not been exercised end to end.
- Phase 8 generates and verifies final answers. Its validation records no configured generation
  provider and no end-to-end Phase 7-to-8 benchmark fixture. Therefore answer-generation comparisons
  are not presently runnable as scientific experiments.
- Existing experiment artifacts are templates (`agra_default.yaml` and
  `agra_manifest_template.json`), not data or completed runs. The current database stores product
  document, graph, verification, AGRA, and answer records; it has no experiment-run schema.

## Compatibility and schema findings

No schema conflict was found with the existing snapshot, evidence, verification, AGRA, or answer
records. Those schemas have distinct product/runtime responsibilities. Adding experiment tables to
them would couple reproducibility artifacts to runtime rows and require an unnecessary migration.
The Phase 9 experiment store should instead use versioned, self-describing filesystem artifacts,
with unique run IDs, atomic create-only writes, retained per-example rows, and explicit status. This
follows the existing benchmark runner's non-overwrite behavior and needs no database or migration.

The Phase 7 replay contract is narrower than a full benchmark runner: it can replay recorded
observations and determine candidate-stream eligibility, but it is not currently an adapter that
runs every E1–E7 baseline against live services. Any Phase 9 harness must represent baseline fidelity
and unavailable execution explicitly. It must not synthesize missing candidates, labels, answers,
spans, or replay eligibility.

## Dataset and corpus readiness

No benchmark dataset files are present in the project dataset directory. Available D: volume space
was inspected; no benchmark archive or corpus was downloaded during this assessment. The official
MuSiQue repository documents JSONL train/dev/test data and CC BY 4.0 terms, plus a warning about
possible leakage through its seed datasets. The 2Wiki author README documents Hotpot-style JSON
examples with question/answer/context/supporting facts/evidence fields, but its test labels are
withheld and the repository README does not establish dataset licensing. HotpotQA's official site
documents CC BY-SA 4.0, separates distractor and fullwiki settings, and directs test evaluation to
its official submission route. The exact upstream release, split, file digest, and applicable data
terms must be frozen in a manifest before any real run.

The project has no benchmark-specific canonical question-to-source-span annotation set, source
corpus snapshot, chunk/embedding/graph manifest, or adjudicated answer/citation labels. Dataset
answer and supporting-fact annotations alone cannot establish Phase 6 relation-span validity or
Phase 8 claim-citation correctness. Thus corpus preparation and empirical benchmark runs are blocked
by absent data and annotations, not by an implementation assumption. Small synthetic fixtures may
exercise parsing and integrity checks only and must never be counted as benchmark results.

## Research and experiment readiness

The approved RQs and H1–H6 are preserved verbatim by reference to `research/research_questions.md`
and `research/hypotheses.md`. The existing shared analysis plan already calls for paired 95%
cluster-bootstrap intervals, preregistered noninferiority where applicable, and Holm correction.
Phase 9 documents will map the brief's E1–E7 and A1–A7 labels to those approved questions without
replacing them. The answer and citation metric definitions in Phase 8 remain the source for those
outcomes; evidence sufficiency and answer correctness will be reported separately.

Implementation can safely provide local dataset parsers, integrity/manifests, explicit baseline and
ablation specifications, metric functions, paired replay eligibility accounting, reproducible
paired analysis, calibration protocol, and immutable export/run artifacts. It cannot claim faithful
live baseline integration or execute research comparisons without real datasets, corpus snapshots,
complete source-span annotations, and (for final-answer outcomes) an available Phase 8 generation
configuration.

## Readiness decision and boundaries

Proceed with Phase 9 infrastructure and synthetic-fixture validation. Do not download datasets,
query a hosted evaluation service, generate answers with an unconfigured provider, or report
benchmark results as part of this readiness assessment. Keep unavailable integrations as explicit
pending items. Do not modify Phase 1–8 research content, Phase 2 mathematics, Phase 7 controller
semantics, or Phase 8 release semantics. Stop after Phase 9 validation; Phase 10 is excluded.
