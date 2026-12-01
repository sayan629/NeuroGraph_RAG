# Phase 6 Validation Report

## Architecture review

Reviewed the Phase 1 research foundation and hypotheses, Phase 2 AGRA formulation, Phase 3 infrastructure, Phase 4 retrieval and canonical provenance, and Phase 5 graph schema, extraction, evidence, and validation records. PostgreSQL remains authoritative for document snapshots, original extracted text, graph assertions, source evidence, and verification history. Neo4j remains a graph projection. Phase 4 canonical source lookup uses the snapshot, document, chunk, and half-open character-offset tuple; Phase 5 `source_span_id` remains a deterministic alias. No blocking contract conflict was found. No Phase 1–5 research content was edited.

## Implemented components

- Typed verification and evaluation contracts, source resolver, deterministic verifier interface and baseline, per-passage orchestration, relation aggregation, PostgreSQL store, FastAPI routes, and manual-annotation evaluation utilities.
- New Alembic migrations `0003_add_evidence_verification` and `0004_add_verification_context` add immutable run/result/assessment/event records and stored source context.
- New configuration is documented in `.env.example`. README points to the design and API materials.
- Design and operating documentation: `phase_6_verification_design.md`, `source_resolution.md`, `evidence_verification.md`, `relation_verification.md`, `evidence_assessment.md`, `verification_api.md`, and `verification_experiment_protocol.md` under both the existing `research/` convention and the requested `docs/research/` path. A TOML evaluation example and empty annotation template are provided; they contain no benchmark findings.

Files created or modified:

- Modified: `.env.example`, `README.md`, `apps/api/app/main.py`, `apps/api/app/models/documents.py`, and `apps/api/tests/test_health.py`.
- API implementation: `apps/api/app/api/verification.py`, `apps/api/app/core/verification_config.py`, `apps/api/app/db/verification_store.py`, `apps/api/app/schemas/verification.py`, `apps/api/app/schemas/verification_evaluation.py`, and services `evidence_assessment.py`, `evidence_verification.py`, `source_resolution.py`, `verification.py`, and `verification_evaluation.py` under `apps/api/app/services/`.
- Migrations: `infrastructure/migrations/versions/0003_add_evidence_verification.py` and `0004_add_verification_context.py`.
- Tests: `apps/api/tests/test_verification_core.py` and `tests/integration/test_verification_live.py`.
- Architecture docs: `docs/architecture/phase_6_verification_design.md`, `source_resolution.md`, `evidence_verification.md`, `relation_verification.md`, `evidence_assessment.md`, `verification_api.md`, and this report.
- Research materials: `research/verification_experiment_protocol.md`, `docs/research/verification_experiment_protocol.md`, `research/experiments/verification.example.toml`, and `research/experiments/verification_annotations.template.jsonl`.

## Source resolution

The resolver locates PostgreSQL records from the canonical tuple, checks evidence and assertion membership, snapshot and chunk ownership, published snapshot state, stored chunk digest and length, normalized span, and the Phase 4 normalization map back to original extracted text. Offsets are half-open Unicode code-point offsets. It returns the exact original-text slice and optional surrounding context. It never substitutes normalized retrieval text or another passage, repairs offsets, or fabricates text. Missing, stale, malformed, mismatched, unpublished, empty, and withdrawn references produce structured outcomes. Historical withdrawn source text remains traceable but is marked inactive and cannot support an active aggregate.

## Verification and classification

The selected baseline is deterministic lexical and structural checking. It checks entity boundaries, predicate cues, relation direction, explicit negation, recognized passive constructions, and configured temporal qualifiers. Entity co-occurrence alone is insufficient. Outcomes include `SUPPORTED`, `CONTRADICTED`, `INSUFFICIENT`, `UNCERTAIN`, and `SOURCE_UNAVAILABLE`; result records preserve method, method version, configuration version and digest, timestamp, source text, and error or retry status. Scores are not emitted as calibrated probabilities. The verifier interface allows additional implementations, but no NLI or LLM adapter is enabled in this phase.

## Aggregation, contradiction, and uncertainty

Passages are persisted and returned independently. Relation assessment does not replace individual results or use majority voting. A relation is marked mixed when valid active passages contain both support and contradiction; any contradiction remains visible in the contradiction component even when there is no supporting passage. Uncertainty and source unavailability remain separate from contradiction. Counts and normalized features are computed only from the applicable resolved active evidence set; unavailable and withdrawn references remain visible in provenance and coverage. Support, contradiction, uncertainty, coverage, provenance validity, and source-group diversity components are exposed. Scores are interpretable deterministic features, not probabilities.

## Persistence and API

PostgreSQL stores idempotent verification runs, immutable per-evidence results, relation assessments, and run events. Request retries with the same idempotency key and payload reuse a run; key reuse with a different payload is rejected. New runs retain method/configuration provenance. Neo4j is not used as the authoritative verification store.

Implemented endpoints:

- `POST /api/v1/verification/evidence`
- `POST /api/v1/verification/relations/{relation_id}`
- `POST /api/v1/verification/batch`
- `GET /api/v1/verification/{verification_id}`
- `GET /api/v1/verification/relations/{relation_id}`
- `GET /api/v1/verification/health`
- `GET /api/v1/verification/config`

History supports pagination; batch and relation evidence processing have configured limits. Timeouts and verifier failures are recorded as retryable uncertain outcomes. No authentication middleware existed in the reviewed API, so existing application authentication patterns were not available to apply.

## Evaluation framework

Manual annotation loading and split filtering support classification accuracy, precision, recall, F1, confusion matrices, contradiction and uncertainty metrics, optional Brier score and expected calibration error, source-validity metrics, latency percentiles, and measured cost fields. The protocol separates source-resolution validation, passage-level classification, and aggregate assessment evaluation. It describes additional relation-to-span annotation needed for multi-hop datasets and makes no synthetic performance claims. The example TOML and JSONL template make the setup reproducible.

## Validation executed

All commands ran on Windows PowerShell with the repository Python 3.12 virtual environment and configured local PostgreSQL service.

- `apps/api/.venv/Scripts/ruff.exe check app tests ../../infrastructure/migrations ../../tests/integration` — passed.
- `apps/api/.venv/Scripts/ruff.exe format --check app tests ../../infrastructure/migrations ../../tests/integration` — passed; 57 files formatted.
- `apps/api/.venv/Scripts/mypy.exe app` — passed; 44 source files.
- `apps/api/.venv/Scripts/alembic.exe -c alembic.ini upgrade head` — passed.
- `apps/api/.venv/Scripts/alembic.exe -c alembic.ini check` — passed, no new upgrade operations detected.
- `apps/api/.venv/Scripts/pytest.exe -q` — passed, 37 tests.
- `git diff --check` — passed for tracked changes.

The pytest suite includes the verification API integration against the local PostgreSQL-backed schema, including source recovery, withdrawn and invalid references, idempotency, history, batching, limits, and relation aggregation. Browser-rendered connectivity and hosted GitHub CI have not been manually revalidated in this phase. Optional MLflow, NLI, and LLM integrations remain untested and are not required by the deterministic baseline.

## Known limitations and deferred questions

- The lexical baseline is not a factuality judge and may miss paraphrases, implicit relations, coreference, nuanced scope, and context-dependent claims. It must be evaluated against human labels before research conclusions.
- No probabilistic score is produced, so calibration metrics are available to evaluate future probabilistic implementations but have no baseline values.
- Authentication and authorization are absent in the existing API foundation. Production exposure needs a project-wide authentication design.
- Source diversity currently counts distinct source groups; this is a descriptive feature, not a measure of source independence or credibility.
- Evaluation requires human relation-to-span labels, including support, contradiction, insufficient, ambiguity, and source availability. Existing QA datasets do not automatically provide these labels.
- Verification is synchronous and bounded. Large relations above the configured cap are rejected rather than partially assessed.

## Recommended Phase 7 scope

After explicit approval, use held-out human annotations to compare the deterministic baseline with optional entailment-based verifiers, test calibration where scores exist, and evaluate whether verified evidence features improve retrieval decisions. Keep the adaptive controller out of Phase 6 and pre-register any controller policy and stopping criteria before implementation.

Phase 6 is complete. Work stops here pending explicit approval for Phase 7.
