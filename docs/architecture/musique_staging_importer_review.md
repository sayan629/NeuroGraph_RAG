# MuSiQue Staging Importer — Independent Review

**Phase:** 9.4
**Review scope:** Phase 9.3 implementation against the frozen Phase 9.2 specification
**Decision:** GO for isolated integration testing only. This is not approval for live cohort ingestion.

## Review summary

The importer preserves exact source text in its planning path, checks the source digest, creates stable cohort-scoped document identities, maps repeated paragraph occurrences, and stages chunks through PostgreSQL and Qdrant without publishing a snapshot or inferring graph facts from support labels. Phase 9.3’s four tests were not treated as sufficient evidence; this review added tests for additional invariants and failure behavior.

The review found three safety defects and one recovery gap. The implementation and tests were updated in this phase:

1. **High — cohort identity was not unique in PostgreSQL.** The lock used the full manifest digest, so two different manifests for the same cohort could enter separate import jobs. Canonical document IDs are cohort scoped; such a second job could share and withdraw documents used by the first. Added a unique constraint over dataset, version, split, and cohort, and changed the advisory lock to that cohort identity. A different digest for an occupied cohort now raises a conflict.
2. **High — pre-readiness audit artifacts disclosed `snapshot_revision`.** The JSON report withheld it, but each canonical-map row included it and its document-revision key. Those fields are now null until the readiness flow explicitly releases them. The regression test checks the artifact itself.
3. **High — withdrawal could clear cleanup receipts after deleting only points in the configured collection.** The shared `QdrantStore.delete_document` contract deletes the exact document ID across every NeuroGraph chunk collection. Withdrawal now uses that path before clearing each pending cleanup receipt.
4. **Medium — a retry marked `staged` trusted ledger counts and skipped the PostgreSQL content checks.** Staged retries now replay the idempotent batch writes and compare the stored revisions, chunks, and paragraph mappings against the plan. This makes retry a reconciliation pass instead of trusting the status label.
5. **Medium — failure handling could regress terminal lifecycle states.** `mark_failure` now excludes `ready`, `withdrawn`, and `withdrawal_pending` jobs from failure updates.

## Specification comparison

### Identities, grouping, and occurrence mapping

- Dataset identity is fixed to `musique-ans`, `v1.0`, `dev`; cohort is supplied by the caller and becomes the corpus identity.
- Paragraph identity and the canonical document key are deterministic. The source key includes dataset/version/split and source paragraph identity; document ID is derived from corpus and source key.
- Duplicate records are collapsed after checking title and content identity. Repeated question/paragraph references become deterministic occurrence IDs and resolve to one paragraph/document in a plan.
- The new database uniqueness and cohort advisory lock prevent competing manifest identities from binding the same dataset split/cohort.
- Source group remains `musique-unknown-origin-v1` and is stable for that cohort.

### Provenance and source spans

- The input is rechecked against the audited raw-source SHA-256 and selected sample metadata. Paragraph text is compared exactly across raw source, paragraph manifest, and import manifest.
- Content hashes are SHA-256 of exact UTF-8 paragraph text. The importer does not normalize, truncate, or reconstruct text as an input repair.
- Chunk text is checked against normalized document offsets; original span slices are checked against the exact paragraph string. Python string offsets are Unicode code-point offsets, including for non-ASCII text.
- The importer retains exact original text and hashes in canonical revision rows; chunk records carry source spans. A mismatch raises an error.
- The preparation subsystem maps offsets; the staging importer validates rather than silently repairing them. Existing regression coverage exercises combining characters, emoji, CRLF, Unicode line separators, and spans over multiple chunks.
- Limitation: no isolated PostgreSQL-backed round-trip has yet recovered persisted source text and chunks through the production resolver. That remains part of the isolated integration test.

### Database and retry behavior

- Migration `0009` adds a job ledger and per-import paragraph map with primary keys, foreign keys, uniqueness, status/count checks, and lookup indexes. It follows `0008` and is the sole head in offline Alembic history.
- Import staging uses bounded per-batch transactions. The cohort-scoped advisory lock serializes retries and competing manifests; row-level locks protect the import job and canonical document row. `ON CONFLICT DO NOTHING` is followed by content comparison for canonical revisions, chunks, and mappings.
- A partial batch rolls back as a transaction; earlier committed batches are replayed and verified on retry.
- The added cohort constraint is migration-time enforcement; this phase only generated offline SQL. Constraint behavior, real concurrent transactions, and interruption recovery have not been exercised against PostgreSQL.
- The audit ledger still has aggregate vector counts rather than durable per-batch vector receipts. Qdrant retry reconciles deterministic point IDs and payloads, but granular progress history would improve operational diagnosis.

### Qdrant, graph, and publication lifecycle

- Qdrant collection identity is derived from the configured embedding identity. Point IDs derive from collection, snapshot, document, and chunk identities. Each batch checks existing payloads, embeds only missing or mismatched chunks, upserts, then rechecks payloads.
- Payloads contain snapshot/document/chunk IDs, source group, hashes, and source spans; answer, question text, support flags, and answer labels are not copied into payloads. The fake Qdrant tests cover a failed first upsert followed by successful retry and payload isolation.
- Staging ends at `vectors_ready`. The import CLI does not call graph synchronization, snapshot publication, Phase 6 verification, or experiment execution. No automatic graph facts are inferred from support labels.
- The canonical map artifact no longer releases the snapshot ID before the later readiness flow. No Phase 8 answer-release gate was changed.
- Withdrawal is logical: document revisions, snapshots, source text, and citations remain stored. Vector cleanup is by canonical document ID across all NeuroGraph collections; graph deactivation follows the established PostgreSQL outbox.
- Limitation: Qdrant and graph behavior are not tested against isolated service instances in this phase. The mocked Qdrant API validates the code’s payload and retry contract, not Qdrant server semantics.

### Evaluation-data isolation

- Support labels and answers are allowlisted out during parsing and are not represented in persistence models, vector payloads, graph events, or generated artifacts.
- The occurrence sidecar includes question and paragraph occurrence identifiers needed for audit mapping, but excludes question text, answers, and support status.
- Automated tests check label-bearing input markers do not appear in generated artifacts or Qdrant payloads.

## Remaining findings and boundaries

- **Isolated PostgreSQL integration is still needed** for migration upgrade/downgrade execution, foreign-key and uniqueness behavior, concurrent same-cohort attempts, transaction rollback, interrupted batches, and idempotent retries.
- **Isolated Qdrant integration is still needed** to verify actual point deletion and partial-upsert behavior against the configured Qdrant version.
- **Graph outbox integration is still needed** to prove withdrawal deactivation and retry against an isolated Neo4j instance and PostgreSQL outbox.
- Migration `0009` remains unapplied. No live database, Qdrant, or Neo4j was accessed or modified.
- This review does not authorize dataset ingestion, publication, Phase 6 verification, E6/E7 experiments, or Phase 10.

## Files inspected

- Phase 9.2: `docs/architecture/musique_staging_importer_spec.md`, `docs/architecture/musique_staging_importer_test_plan.md`, `docs/research/phase_9_2_readiness.md`, `docs/architecture/musique_canonical_provenance_mapping.md`, `docs/research/musique_ingestion_readiness.md`.
- Import implementation: `apps/api/app/services/dataset_import.py`, `apps/api/scripts/import_musique.py`, `apps/api/app/models/dataset_imports.py`, `apps/api/app/schemas/dataset_import.py`, `apps/api/tests/test_dataset_import.py`.
- Persistence and migrations: `infrastructure/migrations/env.py`, `infrastructure/migrations/versions/0008*`, `infrastructure/migrations/versions/0009_add_dataset_staging_imports.py`, `apps/api/app/models/documents.py`.
- Provenance and storage contracts: `apps/api/app/services/musique_preparation.py`, `apps/api/app/services/chunking.py`, `apps/api/app/services/documents.py`, `apps/api/app/db/document_store.py`, `apps/api/app/db/vector_store.py`, `apps/api/app/db/graph_store.py`, `apps/api/app/services/retrieval.py`, `apps/api/app/services/retrievers.py`, `apps/api/app/schemas/retrieval.py`.

## Recommendation

**GO for isolated integration testing.** Resolve and validate the PostgreSQL, Qdrant, and graph integration cases in disposable infrastructure before considering any live cohort import. Live cohort ingestion is not authorized by this review.
