# MuSiQue Staging Importer Test Plan

**Status:** Design frozen; tests are future implementation work.  
**Companion:** `docs/architecture/musique_staging_importer_spec.md`

No tests or imports were run to produce this plan. Test execution begins only during a separately authorized implementation task. Tests must use synthetic fixtures or disposable local services and must not call Groq, download datasets, run E6/E7, or treat dataset support labels as verified evidence.

## 1. Test principles

- Test the importer contract independently of Phase 9 experiment execution.
- Use synthetic data by default. The verified 20-question smoke artifact may be used only for a read-only manifest/count acceptance check after implementation; it is not a statistically conclusive benchmark.
- Separate canonical retrieval storage assertions from evaluator artifact assertions.
- Assert exact text and offset equality, not merely matching lengths or repaired spans.
- Exercise retries and failures at every persistence/projection boundary.
- Do not change Phase 8 answer-release gates to make importer tests pass.
- Use a disposable PostgreSQL database and isolated Qdrant/Neo4j collections/databases for integration tests. Never point destructive cleanup tests at the user’s active services.

## 2. Unit tests

### 2.1 Input validation and immutable identity

Create synthetic prepared-package fixtures covering valid UTF-8 JSONL, malformed JSONL, duplicate JSON object keys, missing fields, invalid UTF-8, NUL characters, BOMs, manifest digest mismatch, source digest mismatch, and unexpected evaluator-only keys in the importer record stream.

Assert:

- Canonical paragraph IDs are deterministic for dataset/version/split/title/exact text digest.
- Identical paragraph ID and digest deduplicate to one source record.
- Repeated question occurrences resolve to one import-map identity without increasing the canonical document count.
- Same paragraph ID with different text hash fails as a conflict.
- Identical text with different titles is reported as a possible duplicate but is not silently merged.
- Document, snapshot, chunk, source-group, and source-span IDs remain deterministic under input-order changes where the manifest defines order-independent identity.
- A changed source/config digest changes the confirmation digest and cannot resume the prior job.
- No occurrence identifier or evaluation label affects canonical IDs or embeddings.

### 2.2 Exact text, offsets, and chunks

Fixtures must include ASCII, non-BMP characters, combining sequences, CRLF/CR, whitespace at both ends, and text that divides near a grapheme boundary. Test exact UTF-8 hashing and preservation of `original_text`; test the existing normalization mapping independently from the importer.

Assert:

- Exact original paragraph text can be recovered byte-for-byte from canonical UTF-8 representation and codepoint-for-codepoint from `original_text`.
- The recorded SHA-256 equals SHA-256 of exact original UTF-8 bytes.
- Every chunk range maps to the corresponding canonical original text through the stored normalization/grapheme map.
- A source-span lookup returns exactly the requested source slice and expected digest.
- Invalid, negative, reversed, out-of-bounds, mismatched, or unresolvable ranges fail closed.
- No resolver or importer path silently adjusts, clamps, expands, or repairs offsets.
- Full paragraph content is represented; any chunk-boundary condition that prevents required evidence resolution fails preflight or requires a new versioned chunking profile.
- BOM input is rejected rather than stripped by the existing UTF-8-SIG decoder.

### 2.3 Evaluation-label isolation

Use sentinel values for question text, answer, aliases, decomposition answer, support labels, and paragraph indices. Capture all persistence DTOs, serialized DB rows, embedding inputs, Qdrant payloads, Neo4j nodes/relationships, and outbox messages.

Assert none of those evaluation-only sentinel fields is transmitted or persisted by the importer. Do not assert merely that a common word is absent from the corpus, because it may occur naturally in source text. Assert field-level schemas and serialized object keys/values. The canonical map may include only source paragraph identity/text digest and canonical provenance metadata. The original evaluation manifest remains evaluator-only.

### 2.4 Source grouping and confirmation

Assert all documents in a cohort receive the same deterministic `unknown_origin` source group; title grouping keys do not generate multiple source groups. Assert a missing or stale confirmation digest, absent `--apply`, and malformed token fail before any write-capable dependency is called. `--dry-run` must not instantiate a database writer. `--check-db` must execute read-only statements only.

### 2.5 State machine and report

Test all permitted state transitions, including recovery after process interruption, transient failure, hard content conflict, publication pending Phase 6, readiness, withdrawal, and repeated withdrawal. Invalid transitions must be rejected. Reports must include hashes/counts/status/projection receipts and omit credentials/evaluation labels/raw questions.

## 3. PostgreSQL integration tests

Use a disposable PostgreSQL instance and the repository migration chain through `0009`.

1. Upgrade from `0008` to `0009`; verify only importer-owned objects are added. Exercise downgrade against an empty disposable DB and prove unrelated Phase 1–8 tables remain.
2. Insert an import job, unpublished snapshot, canonical documents/revisions/chunks, and paragraph map in bounded transactions. Verify composite foreign keys, uniqueness, digest checks, and expected counts.
3. Prove `active_chunks`, published source resolution, and current retrieval selectors do not expose the snapshot while `published_at` is null.
4. Commit one batch, simulate interruption, retry same idempotency key, and verify exactly one canonical row per paragraph with receipts advanced once.
5. Retry identical complete import and verify idempotent result. Retry same source key with changed content and verify quarantine with no overwrite.
6. Race two workers on the same idempotency key and source keys; verify advisory lock/unique constraints produce one job and deterministic conflict handling.
7. Force batch transaction failure halfway through a document/map write and verify the batch fully rolls back while earlier committed batches remain recoverable.
8. Verify all question/answer/support fields are absent from importer tables and JSON metadata.
9. Publish only after all required prepublish reconciliation marks pass; failed reconciliation must leave `published_at` null.
10. After publication, run the existing Phase 6 resolver on exact synthetic spans; verify Phase 6 status is recorded separately and job cannot become `ready` before pass.

## 4. Qdrant projection tests

### Unit/fake-client tests

- Stable point IDs derive from the canonical snapshot/document/chunk tuple.
- Vector dimensions match configured embedding identity; malformed/missing vectors fail the batch.
- Payload schema contains only canonical identity, source group, text digest, and allowed span fields.
- Repeated upsert is idempotent; existing matching points are accepted; mismatched payload/text digest is repaired only for exact point ID and then re-verified.
- Partial batch failure records incomplete receipts and retries only missing points.
- Cleanup deletes exact snapshot-owned point IDs and cannot drop a collection or delete another snapshot’s points.
- Embedding input consists only of canonical chunk text.

### Service integration tests

Use an isolated Qdrant collection and deterministic fake embedding provider for projection mechanics. Separately test the configured local embedding adapter only if its model is already available; do not download model weights as part of tests. Verify actual dimensions, point counts, payload reconciliation, retry, and exact-ID cleanup.

## 5. Neo4j/outbox integration tests

Use synthetic reviewed annotations, never MuSiQue support flags.

1. Graph evidence rows and stable outbox events commit atomically in PostgreSQL.
2. Neo4j projection uses existing idempotent merge/event-key behavior.
3. Duplicate event delivery creates no duplicate nodes/edges.
4. Neo4j outage leaves outbox events pending and retry reconciles them without duplicate graph facts.
5. Graph projection failure prevents publication/readiness.
6. Outbox payload schemas contain no question ID, question text, answer, alias, support flag, or decomposition.
7. Withdrawal deactivation events are retried and reconcile only the withdrawn cohort’s graph facts.

## 6. Phase 6 provenance acceptance tests

These tests are mandatory before any real experiment cohort is marked `ready`.

- Recover each selected original paragraph exactly from its canonical document/snapshot.
- Recompute source and paragraph SHA-256 digests and compare to prepared manifests.
- For each chunk, prove normalized chunk offsets map back to exact canonical original text.
- Resolve known source spans using the stored normalization map and compare exact text/digest.
- Corrupt offsets or normalization map in a fixture and verify failure; assert no silent correction, clamping, nearest-match search, or substring relocation occurs.
- Resolve repeated paragraph occurrences from distinct question records and verify every occurrence maps to the same intended canonical paragraph/document, with no label leakage.
- Verify missing paragraph IDs and title/text collisions are reported as conflicts or unresolved references, never redirected by fuzzy matching.
- Historical citation test: cite a canonical pointer, withdraw its cohort, then resolve the historical citation with exact text and explicit withdrawn state; verify it cannot be returned as active retrieval evidence.

The existing Phase 6 resolver requires a published snapshot. Therefore the integration test order is: importer-owned prepublication integrity checks → projection reconciliation → canonical publish → Phase 6 exact source-span checks → ready. Prepublication checks must not be reported as Phase 6 results.

## 7. Withdrawal and recovery acceptance

- Inject failures separately during PostgreSQL staging, Qdrant upsert, graph outbox synchronization, publication, Phase 6, and withdrawal cleanup.
- At every failure point, restart the importer and verify recovery from persisted state/receipts without duplicate documents, chunks, vectors, graph facts, or status transitions.
- Verify prepublication abort cleanup is exact and FK-safe; if it cannot prove ownership/dependency safety, it quarantines rather than broadly deletes.
- Verify a published snapshot is never removed by rollback; logical withdrawal preserves historical source resolution while disabling active use.
- Verify withdrawal of the smoke cohort does not withdraw a separate 500-question cohort.
- Verify physical erase is not claimed by logical withdrawal and no acceptance criterion assumes it.

## 8. Read-only dataset acceptance fixture

Once implementation exists, perform a read-only validation over the current prepared artifacts. Required expected counts from Phase 9.1:

| Artifact | Expected |
|---|---:|
| Raw source SHA-256 | `15fa63794d18a94ce12411aca6e2327e65b6e83b0b1490efab3f1962e48abf3b` |
| Answerable development questions | 2,417 |
| Deterministic sample questions | 500 |
| Smoke questions | 20 |
| Unique paragraph records | 6,858 |
| Import records | 6,858 |
| Smoke unique context paragraphs | 391 |
| Smoke chunks under current chunk profile | 436 |
| Full sample chunks under current chunk profile | 7,736 |

This validates input preparation and importer determinism only. It does not run retrieval, answer generation, E6/E7, or statistical evaluation.

## 9. Future implementation milestones and test gates

| Milestone | Expected files | Test gate | Acceptance criteria | Rollback |
|---|---|---|---|---|
| A. Contract, ledger schema, migration | `apps/api/app/models/dataset_imports.py`; `infrastructure/migrations/versions/0009_add_dataset_staging_imports.py`; migration metadata registration only if needed | Model/unit tests; disposable migration upgrade/downgrade | Additive job/map schema, uniqueness/FKs, no Phase 1–8 table or policy changes | Downgrade only new objects in disposable DB; no live migration without separate authorization |
| B. Offline parser and dry-run CLI | `apps/api/app/schemas/dataset_import.py`; `apps/api/app/services/dataset_import.py`; `apps/api/scripts/import_musique.py` | Synthetic input/unit tests | Deterministic hashes, schema validation, exact text checks, confirmation digest, dry-run without DB connection | Remove only new importer modules if unreleased |
| C. PostgreSQL staging and recovery | `apps/api/app/db/dataset_import_store.py` plus staging adapter | PostgreSQL integration suite | Bounded atomic batches, maps, idempotency, conflict quarantine, unpublished reads hidden | Exact cleanup of owned unpublished records; quarantine if unsafe |
| D. Qdrant adapter | Importer projection adapter, likely under `apps/api/app/db/` or service layer | Fake-client then isolated Qdrant suite | Deterministic points/payloads, reconciliation, retry, exact cleanup | Delete only exact snapshot point IDs; no collection drop |
| E. Reviewed graph annotation and outbox projection | Importer annotation adapter, no automatic label conversion | Synthetic annotation and Neo4j/outbox suite | Same-transaction PG outbox; idempotent projection; labels excluded | Retry/deactivate exact event scope; preserve audit history |
| F. Publication, Phase 6, readiness, withdrawal | Orchestrator/CLI and focused integration tests | PostgreSQL + Qdrant + Neo4j + Phase 6 suite | Publish after reconciliation; ready only after Phase 6; historical citation after withdrawal | Never delete published snapshot; logical withdrawal; explicit quarantine |

Expected tests: `apps/api/tests/test_dataset_import_*.py` and `apps/api/tests/integration/test_dataset_import_*.py`. The importer should remain a local CLI/service rather than adding public API routes unless an access-gate review demonstrates a route is necessary. No source files are changed by this plan.

## 10. Release gate

The implementation is acceptable for a real local staging import only when all unit and integration gates pass, the exact input hashes/counts match, effective database head and volume capacity have been checked, a reviewed annotation package is supplied for graph-grounded experiments, and the explicit apply confirmation is provided at execution time. A cohort is not experiment-ready until the Phase 6 and projection checks pass. These tests do not authorize E6/E7 or a benchmark run.
