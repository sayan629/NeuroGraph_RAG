# Phase 9.2 Readiness — MuSiQue Staging Importer Design Freeze

**Date:** 2026-12-01  
**Workspace:** `D:\NeuroGraph-RAG`  
**Status:** Design deliverables complete; importer not implemented.

## Executive decision

The staging importer design is frozen in [the importer specification](../architecture/musique_staging_importer_spec.md), with future validation gates in [the test plan](../architecture/musique_staging_importer_test_plan.md). The Phase 9.1 ingestion audit remains **NO-GO for ingestion and E6/E7 execution until blockers are resolved**. This task did not change that audit decision.

**Implementation recommendation:** GO for a separately authorized, bounded local importer implementation under the frozen design, after the implementation preflight verifies the live PostgreSQL migration head, database-volume capacity, effective graph configuration, prepared input manifests, and licensing/retention conditions. This is not approval to run migrations or write database records.

**Real ingestion/readiness recommendation:** NO-GO today. No reviewed graph annotation package is available, Phase 6 verification must run after publication, and existing Phase 4–8 APIs do not enforce the importer job’s `ready` state. Keep use local/restricted and withhold the snapshot ID until ready. If shared access cannot be prevented, importer implementation/publication must wait for a separately approved API-level snapshot access gate. E6/E7 remains NO-GO; do not change Phase 8 answer-release gates.

## Review findings and conflicts resolved

1. **Phase 6 ordering:** the execution plan’s pre-publication Phase 6 sequence conflicts with the resolver implementation, which requires `published_at IS NOT NULL`. The frozen sequence uses importer-owned exact provenance checks before publication, then publishes after PostgreSQL/Qdrant/Neo4j reconciliation, then runs actual Phase 6 verification. The job remains `published_pending_verification` and cannot become ready until Phase 6 passes.
2. **Published snapshot versus import status:** current retrieval and provenance APIs key visibility off `published_at` and do not consult a Phase 9 importer ledger. The importer’s ready state is therefore only an operational gate unless separately enforced at API access. Do not expose the snapshot identifier before readiness; do not use this approach on a shared/public service without a hard-gate design.
3. **Source grouping:** paragraph titles are not proof of common origin or independent sources. Freeze one stable `unknown_origin` group per cohort; retain normalized title grouping only as audit metadata. This may undercount source diversity, but cannot overstate independence.
4. **Repeated paragraphs:** deduplicate by stable dataset paragraph identity within an isolated cohort. Repeated question occurrences resolve to one canonical paragraph/document through a map; they do not create duplicate source documents.
5. **Labels and graph facts:** answer text, aliases, decomposition, support flags, and question metadata remain evaluator-only. MuSiQue support annotations cannot be treated as Phase 7 plans, verified claims, or graph relations. A separate adjudicated annotation package is needed for graph-grounded import readiness.
6. **Withdrawal:** freeze logical cohort withdrawal and preserve historical citation resolution. Existing architecture does not provide the physical-erasure guarantees some data-license scenarios may require; resolve license/retention requirements before implementation.

## Dataset and storage basis

The Phase 9.1 verified source is `research/datasets/raw/musique_ans_v1.0_dev.jsonl`, with SHA-256 `15fa63794d18a94ce12411aca6e2327e65b6e83b0b1490efab3f1962e48abf3b`. Prepared artifacts are in `data/benchmarks/musique/v1.0/`.

Verified local artifact values from the Phase 9.1 audit:

| Measure | Value | Classification |
|---|---:|---|
| Answerable development questions | 2,417 | Measured |
| Deterministic validation sample | 500 questions | Measured |
| Smoke subset | 20 questions | Measured |
| Unique paragraph/import records | 6,858 | Measured |
| Smoke unique paragraphs/chunks | 391 / 436 | Measured |
| Full sample chunks | 7,736 | Measured |
| Raw dataset size | 30,439,728 bytes (~29.03 MiB) | Measured |
| Prepared directory size | 38,671,743 bytes (~36.88 MiB) | Measured |
| Canonical full paragraph text | 3,398,153 UTF-8 bytes | Measured |
| Full chunk text with overlap | 3,503,667 bytes | Measured |
| Raw 384-dimensional float32 vectors | ~11.33 MiB for 7,736 chunks | Calculated lower bound |
| PostgreSQL text/blob footprint | ~16.4 MiB | Calculated lower bound; excludes database overhead |
| D: free space | 188.37 GiB at Phase 9.1 audit check | Measured then; must recheck |

Prior estimates do not measure database page/index/WAL growth, Qdrant payload/index overhead, Neo4j growth, backups, or Docker volume capacity. Require measurement on the actual database volumes before any apply. The pinned local embedding configuration uses CPU and 384 dimensions; no GPU assumption is needed. Actual model availability and local disk use still need a read-only preflight.

## Frozen importer model

- **Input:** only the hashed Phase 9.1 prepared import stream plus its immutable manifests; no raw question rows as corpus source.
- **Identity:** dataset `musique_ans`, version `1.0`, split `dev`, explicit isolated cohort; one canonical document per unique paragraph in that cohort.
- **Provenance:** preserve exact original paragraph text/hash and existing original/normalized text plus offset-map model. Chunk/source spans use canonical half-open offsets and fail closed; no silent repairs.
- **Evaluation separation:** question and paragraph occurrences, answers, aliases, decomposition, and support flags remain evaluator-side. They do not enter retrieval indexes, embeddings, graph events, or prompts.
- **Persistence:** retain existing canonical tables; add only an importer job ledger and paragraph-to-canonical mapping in an additive migration after `0008`.
- **Projection:** Qdrant uses deterministic point IDs and exact-snapshot reconciliation; Neo4j synchronization follows existing PostgreSQL outbox semantics and requires reviewed annotations.
- **Safety:** offline dry-run, optional read-only DB preflight, and exact confirmation digest required before apply; bounded PostgreSQL transactions and resumable states.
- **Readiness:** projections reconcile → publish → Phase 6 verification → `ready`. No E6/E7 compatibility or Phase 8 gate changes.
- **Withdrawal:** logical, cohort-scoped, idempotent; preserve historical citations and source text with withdrawn status. Physical erasure remains a separate design question.

## Unresolved questions before actual ingestion

1. Does the dataset license and project retention policy permit retaining canonical text and historical citation data after logical withdrawal? If physical deletion is required, the current design is not sufficient.
2. Can the target environment guarantee local/restricted access until `ready`? The existing APIs do not enforce the Phase 9 import ledger. If not, a separately approved hard access gate is required before publication.
3. Which adjudicated graph annotation package and review procedure will be used? The importer must not infer those annotations from MuSiQue support labels.
4. What are the live PostgreSQL migration head, database volume locations/free space, and effective graph extraction configuration? These were not queried or changed in this design task and must be checked during implementation preflight.
5. Confirm cohort naming and whether smoke and 500-question validation cohorts will be imported independently. The design requires isolated cohort identity and withdrawal scope.

## Implementation milestones

1. Add importer contract, job/map models, and additive migration `0009`; prove upgrade/downgrade on disposable PostgreSQL.
2. Implement offline parser, deterministic manifests, dry-run, and exact confirmation digest; no database writer in dry-run path.
3. Implement PostgreSQL bounded staging, provenance map, idempotency, collision quarantine, recovery, and unpublished visibility tests.
4. Implement deterministic Qdrant projection receipts, verification, retry, and exact point cleanup.
5. Add reviewed annotation ingestion into Phase 5 PostgreSQL graph/outbox contracts and test idempotent Neo4j projection with synthetic annotations.
6. Implement publish-after-reconciliation, post-publication Phase 6 verification, ready gate, audit report, and cohort withdrawal tests.

Expected new files and test gates are itemized in the companion test plan. No code or migration is created as part of Phase 9.2.

## Exact files inspected

### Phase 9.1 audit documents

- `docs/research/musique_ingestion_readiness.md`
- `docs/research/musique_annotation_protocol.md`
- `docs/architecture/musique_canonical_provenance_mapping.md`
- `docs/research/musique_e6_e7_blocker_analysis.md`
- `docs/architecture/musique_ingestion_execution_plan.md`

### Relevant implementation and migration files

- `apps/api/app/models/documents.py`
- `apps/api/app/db/document_store.py`
- `apps/api/app/db/vector_store.py`
- `apps/api/app/db/graph_store.py`
- `apps/api/app/services/documents.py`
- `apps/api/app/services/chunking.py`
- `apps/api/app/services/retrievers.py`
- `apps/api/app/services/embeddings.py`
- `apps/api/app/services/graph.py`
- `apps/api/app/services/graph_queries.py`
- `apps/api/app/services/source_resolution.py`
- `apps/api/app/services/answer_pipeline.py`
- `apps/api/app/services/answer_execution.py`
- `apps/api/app/core/retrieval_config.py`
- `apps/api/app/core/graph_config.py`
- `apps/api/app/core/answer_config.py`
- `apps/api/app/schemas/agra.py`
- `apps/api/app/schemas/graph.py`
- `apps/api/app/schemas/answers.py`
- `apps/api/app/api/retrieval.py`
- `apps/api/app/api/graph.py`
- `infrastructure/migrations/versions/0001_create_canonical_document_snapshots.py`
- `infrastructure/migrations/versions/0002_add_provenance_graph.py`
- `infrastructure/migrations/versions/0003_add_evidence_verification.py`
- `infrastructure/migrations/versions/0004_add_verification_context.py`
- `infrastructure/migrations/versions/0005_add_agra_runs.py`
- `infrastructure/migrations/versions/0006_add_answer_engine.py`
- `infrastructure/migrations/versions/0007_enforce_answer_tenant_links.py`
- `infrastructure/migrations/versions/0008_scope_answer_evidence_ids.py`

The inspected Phase 4–8 contracts establish canonical snapshot/document/chunk storage, unpublished snapshot behavior, Qdrant’s deterministic point contract, PostgreSQL-owned graph/outbox state, published-snapshot requirement in Phase 6 resolution, Phase 7 plan requirements, and Phase 8 release gates. Their research content and implementation were not edited.

## Worktree and boundary confirmation

Created only the three requested documentation files:

- `docs/architecture/musique_staging_importer_spec.md`
- `docs/architecture/musique_staging_importer_test_plan.md`
- `docs/research/phase_9_2_readiness.md`

No application source code, migrations, tests, database records, vectors, graph records, Phase 1–8 files, experiment configuration, or Phase 10 artifacts were modified. No packages were installed, no database migrations or imports were run, no provider was called, and no benchmark experiment was executed. Pre-existing worktree changes were preserved.
