# MuSiQue Staging Importer Specification

**Status:** Design frozen for implementation planning; no importer is implemented by this document.  
**Scope:** Phase 9.2 local research corpus staging and publication for MuSiQue answerable development data.  
**Out of scope:** E6/E7 compatibility, benchmark execution, annotation generation, Phase 8 answer-release changes, and Phase 10.

## 1. Frozen design decisions

1. The importer consumes the verified Phase 9.1 prepared paragraph artifacts and their manifests. It does not reinterpret raw question records as corpus documents.
2. One canonical document is created for each unique dataset paragraph within an isolated import cohort. Repeated paragraph occurrences across questions are recorded in evaluator-side artifacts and resolve to that same canonical document.
3. Dataset answer, aliases, decomposition answers, support flags, supporting paragraph indices, and question text are evaluation-only. None may enter PostgreSQL retrieval records, embedding input, Qdrant payloads, Neo4j graph records/outbox events, or prompts.
4. MuSiQue paragraph titles do not prove independent source origin. Until source-origin evidence is adjudicated, every document in one import cohort has one shared, stable `unknown_origin` source group. This is deliberately conservative for Phase 8 evidence-diversity checks. A stable normalized-title grouping key may be retained for audit only; it is not a source-independence assertion.
5. Canonical publication and experiment readiness are distinct. The importer stages PostgreSQL, Qdrant, and graph projections; publishes the canonical snapshot only after those projections reconcile; then runs the existing Phase 6 source verification. The import remains `published_pending_verification` and unavailable for experiment use until all readiness checks pass.
6. Existing Phase 4–8 readers gate on `corpus_snapshots.published_at`, not the import job state. The importer must withhold the snapshot identifier until `ready`; this is an operational release gate, not an API-enforced gate. Shared or externally accessible deployments must not use this design without separately approved snapshot-level access control.
7. Dataset withdrawal is logical by default: deactivate the cohort’s documents and clean their active vector and graph projections while retaining canonical history and citation resolution with a withdrawn status. Physical erasure is not supported by the current provenance model and requires a separate retention design.
8. E6/E7 stays no-go. No MuSiQue support label is a verified Phase 7 plan, graph annotation, or evidence judgment. Phase 8 gates remain unchanged.

## 2. Inputs and immutable dataset identity

### 2.1 Accepted input package

Use the verified local artifacts:

- Raw source: `research/datasets/raw/musique_ans_v1.0_dev.jsonl`
- Prepared artifact root: `data/benchmarks/musique/v1.0/`
- Deduplicated paragraph input: `paragraphs.jsonl`
- Import records and sample manifests: the matching Phase 9.1 generated files under the prepared artifact root.

The importer must require a manifest that binds the source dataset SHA-256, preparation protocol/version, split, sample selection, paragraph manifest, chunking profile, and importer contract version. The raw file SHA-256 verified in Phase 9.1 is `15fa63794d18a94ce12411aca6e2327e65b6e83b0b1490efab3f1962e48abf3b`. The importer must recompute all hashes; it must not trust filenames or manifest assertions alone.

The input parser accepts the prepared UTF-8 JSONL schema only. It rejects duplicate JSON keys, malformed lines, missing identity/text fields, unexpected evaluation-only fields in the import-record stream, invalid UTF-8, NUL characters, and manifest mismatches. It does not silently normalize source text before verifying its declared digest.

### 2.2 Import cohort and corpus identity

Every import is isolated by cohort. Examples:

- `musique-ans-v1-0-dev-smoke20`
- `musique-ans-v1-0-dev500`

The exact slug is part of the confirmation digest and immutable import manifest. Smoke and larger validation cohorts must not share corpus IDs because a withdrawal is cohort-scoped and because overlapping paragraphs must not create ambiguous ownership. If future storage deduplication is introduced across cohorts, it must preserve per-cohort withdrawal semantics and must be designed separately.

Persist dataset identity as:

```text
dataset_name = "musique_ans"
dataset_version = "1.0"
split = "dev"
cohort = <explicit slug>
source_sha256 = <raw dataset digest>
```

### 2.3 Stable paragraph identity and repeated references

Use the Phase 9.1 paragraph identity rule: canonical JSON encoding of `["musique-ans", version, split, title, text_sha256]`, with UTF-8 and deterministic JSON separators, hashed with SHA-256 and prefixed `musique-paragraph-v1:`. The exact canonicalization must be shared with the prepared-artifact manifest; do not reimplement it differently in the importer.

The paragraph identity includes title and exact text digest. Same title and same exact text deduplicate. Same text with a different title remains a distinct source record because the dataset presents distinct paragraph identities; the importer must report this as a possible duplicate, not merge it. Same paragraph ID with a different text digest is a hard conflict and aborts before writes.

Each question-paragraph occurrence in the evaluation package resolves through `(dataset identity, cohort, source paragraph ID)` to one import-map row and one canonical document. Occurrences do not create duplicate documents. Occurrence-level question IDs, order, support status, and paragraph indices stay in evaluator-side data and are never included in retrieval storage.

## 3. Canonical source, snapshot, chunk, and span identity

### 3.1 Source grouping

For a cohort, compute one deterministic source-group UUID from the corpus/cohort and the versioned policy string `musique-unknown-origin-v1`. Assign it to all cohort documents. Persist a separate `title_group_key` derived from a documented normalized title solely for audit and future adjudication. It must not affect source diversity or be presented as a verified publisher/source identity.

### 3.2 Canonical document and snapshot

Use the existing `stable_id` UUIDv5 convention and existing canonical document tables:

```text
source_key = "dataset:musique-ans:v1.0:dev:<source_paragraph_id>"
document_id = stable_id("document", corpus_id, source_key)
```

The immutable snapshot manifest must bind dataset/source digests, import cohort, ordered paragraph IDs and text hashes, title hashes, source-group policy version, normalization version, chunking profile, embedding identity, importer schema/contract version, and relevant model/config digests. Its canonical serialized bytes are SHA-256 hashed; snapshot identity follows the repository convention `stable_id("snapshot", manifest_sha256)`.

An existing canonical document/source key with an identical content digest is an idempotent match. A key collision with a different title or text digest is a conflict; do not overwrite a historical revision. A changed input requires a new dataset/version/cohort or explicit new snapshot policy.

### 3.3 Original text and exact offsets

`paragraph_text` is the exact dataset paragraph string. Encode it as UTF-8 without a BOM for `original_file`; store the exact string in the canonical `original_text` field and verify SHA-256 over its UTF-8 bytes. Reject a BOM-bearing import representation because the existing UTF-8-SIG decoder can remove a leading BOM and break byte-exact provenance. Do not trim whitespace, normalize line endings, repair Unicode, or collapse spaces during import.

The Phase 4 processor applies CRLF/CR-to-LF and NFC normalization. Store original and normalized text using the existing document revision model and retain the normalization offset mapping. Source paragraph offsets are Python Unicode code-point, half-open intervals `[start,end)` over exact original text. Canonical chunk offsets follow the current normalized chunk convention. Every span conversion must use the stored grapheme-aware normalization map; it must prove that the returned original slice has the expected text and digest. Invalid bounds or non-identical mappings fail closed. There is no “best effort” offset correction.

Chunk IDs follow the existing stable identity convention using snapshot, document, and absolute normalized start/end. Source-span UUIDs remain deterministic aliases only; the authoritative provenance pointer is `(snapshot_revision, document_id, chunk_id, start_char, end_char)`. Chunking must preserve the complete paragraph. If any required evidence sentence crosses an unusable chunk boundary, preflight fails or the chunking profile is explicitly revised before the snapshot manifest is finalized; the importer must not truncate or reconstruct text.

## 4. Data separation and persistence model

### 4.1 Existing canonical tables

Use the current `corpus_snapshots`, `documents`, `document_revisions`, and `document_chunks` tables. A snapshot is inserted with `published_at = NULL`; unpublished snapshots remain unavailable through the existing active retrieval/source-resolution queries. Do not use `/api/v1/documents/upload`: its file-count and byte limits, filename identity, and publish-in-one-transaction behavior do not fit this corpus.

### 4.2 Additive importer ledger

An additive Alembic migration after static migration `0008` is justified. Proposed tables:

**`dataset_import_jobs`**

- Import UUID primary key and unique idempotency key.
- Dataset name/version/split/cohort, corpus ID, source SHA-256, prepared manifest SHA-256, paragraph manifest SHA-256, canonical map digest, annotation package digest when supplied, and importer contract version.
- Snapshot UUID nullable until reserved.
- State, expected/actual unique paragraph and chunk counts, phase timestamps, retry count, safe failure category, and withdrawal status.
- No raw question text, answer, aliases, decomposition, support flags, API secrets, or provider responses.

**`dataset_paragraph_map`**

- Import UUID, stable source paragraph ID, source key, exact text SHA-256, title hash/title grouping key, original character length, canonical snapshot/document IDs, source-group ID and policy version.
- Uniqueness on `(import_id, source_paragraph_id)` and `(import_id, document_id)`; canonical composite foreign keys to the document revision.
- No question ID, occurrence ordinal, support flag, answer, or decomposition field.
- Chunk mapping is derived from canonical document chunk rows and exact offsets; a generated local canonical-map artifact may record chunk IDs/ranges for audit, but is not evaluation data.

These records support idempotency, auditing, recovery, and cohort withdrawal without expanding Phase 4–8 APIs. Migration `0009` must be additive, have a tested downgrade that removes only importer-owned objects, and must not alter old Phase 1–8 records or gate semantics.

### 4.3 Evaluation-only artifacts

Keep original question rows and support annotations in the local evaluator artifact area. If an occurrence sidecar is needed, it may contain question ID, paragraph ID, original paragraph index, and source record digest, but must omit any support label. Support labels remain only in the original evaluation manifest. Neither sidecar is an importer input to database persistence, embedding, retrieval, graph construction, or answer generation.

## 5. Importer command and confirmation contract

The exact CLI interface is to be implemented later; freeze this interface:

```powershell
uv run python -m app.scripts.import_musique preflight `
  --input data/benchmarks/musique/v1.0/import `
  --cohort musique-ans-v1-0-dev-smoke20 `
  --dry-run

uv run python -m app.scripts.import_musique preflight `
  --input data/benchmarks/musique/v1.0/import `
  --cohort musique-ans-v1-0-dev-smoke20 `
  --dry-run --check-db

uv run python -m app.scripts.import_musique import `
  --input data/benchmarks/musique/v1.0/import `
  --cohort musique-ans-v1-0-dev-smoke20 `
  --apply --confirm-import <exact-confirmation-digest>
```

The CLI must print a confirmation digest based on all inputs, cohort, config, and planned record counts. Plain `--dry-run` performs local parsing, hash, schema, identity, chunking, and resource checks without connecting to a database. Optional `--check-db` uses read-only queries to report database head, existing idempotency key, and source-key collisions. It performs no writes.

`--apply` requires both the explicit flag and the exact digest. At apply time, the CLI recomputes the manifest and all local checks, then repeats database collision and state checks under a transaction-scoped advisory lock. Missing/stale confirmation fails before writes. The confirmation is not an authorization to run experiments or call model providers.

## 6. State machine, transactions, and external projections

### 6.1 States

```text
validated -> staging -> staged -> vectors_ready -> graph_synced
          -> published_pending_verification -> ready
Any pre-ready state -> failed (resumable) or quarantined (conflict)
ready -> withdrawal_pending -> withdrawn
```

`ready` means the canonical source is published, Qdrant and Neo4j projections reconcile, Phase 6 source checks pass, counts/hashes match, and the import report is complete. It does not mean E6/E7 is enabled or that MuSiQue labels were verified as evidence.

### 6.2 PostgreSQL

Reserve job identity and snapshot in a short transaction. Stage paragraph documents and chunks in bounded, idempotent batches (initial implementation target: 128 documents or a configured byte ceiling, whichever comes first). Each batch verifies existing rows against exact digests and writes the import map in the same transaction. Do not hold a single transaction open across all 6,858 documents or external service calls. Checkpoint state and batch receipts after each committed batch. A content mismatch transitions to `quarantined`; it is never overwritten.

### 6.3 Qdrant

After canonical PostgreSQL staging, encode only canonical chunk text using the pinned local embedding configuration. Never encode question text, answers, aliases, labels, or evaluator metadata. Use deterministic point IDs and payloads matching the existing Qdrant schema: canonical IDs, source-group ID, text hash, and source-span metadata only. Validate vector dimension, count, IDs, and payload hashes after each batch. Upsert is idempotent; retry only missing or verified mismatched points for the exact snapshot. Persist projection receipts in the job audit state. No collection drop or broad delete is permitted.

The current implementation indexes lazily during retrieval and has no per-snapshot rollback helper. The importer therefore needs a dedicated projection adapter using the existing point identity/payload contract and exact-point cleanup. Sparse BM25 remains built in memory from canonical chunks; there is no permanent sparse index to import.

### 6.4 Neo4j via PostgreSQL outbox

Only reviewed, adjudicated annotations may create graph entities, mentions, assertions, and evidence. Dataset support flags are not annotations. Write graph records and stable outbox events in the same PostgreSQL transaction, following Phase 5 event contracts. Retry projection until every event is applied and graph projection checksums/counts reconcile. Graph event payloads must not contain question IDs, answers, support labels, or dataset decomposition. Existing `GraphBuildService` requires a published snapshot and runs configured extractors; it is not a substitute for reviewed graph evidence and must not be invoked to manufacture gold labels.

The current graph configuration and local effective extraction rules must be inspected during implementation. Until adjudicated annotation records exist, graph synchronization may be tested with synthetic fixtures, but a real MuSiQue import cannot become experiment-ready for graph-grounded use.

### 6.5 Publication and Phase 6 sequencing

Before publication, run importer-owned integrity checks over exact stored text, source hashes, all chunk offsets, PostgreSQL counts, Qdrant receipts, and completed graph outbox events. These are staging checks, not Phase 6 verification results.

Then set `published_at` in a small PostgreSQL transaction and mark `published_pending_verification`. Only now run the existing Phase 6 resolver/verification path: current resolver methods explicitly select published snapshots. If Phase 6 fails, keep the job out of `ready`, preserve the published snapshot for diagnosis, record failure details, and quarantine it from experiment orchestration. Do not unpublish or rewrite canonical history to make the check pass. The experiment CLI must require `dataset_import_jobs.status = ready`; current Phase 9 runner must be assessed for this check before execution.

Because Phase 4–8 APIs do not inspect importer job state, the snapshot is technically addressable after `published_at` even while verification is pending. The CLI must not reveal its ID until ready, and the deployment must be local/restricted. If this cannot be guaranteed, do not publish under this design; obtain approval for a hard API access gate before implementation.

### 6.6 Retry, rollback, and recovery

- Retrying the same idempotency key and identical manifest resumes from verified batch receipts.
- Retrying the key with any changed source/config digest is a conflict and quarantines the attempt.
- A transient Qdrant or Neo4j failure leaves PostgreSQL state and receipts intact and retries only incomplete projection work.
- Pre-publication abort removes only exact snapshot-owned vector point IDs, emits graph deactivation/cleanup events for that snapshot, waits for projection cleanup, then deletes only importer-owned unpublished PostgreSQL rows in dependency order if no audit references exist. If dependency-safe deletion cannot be proven, quarantine rather than delete.
- Never delete a published snapshot as ordinary rollback. Preserve the snapshot and audit history; withdraw logically if it must no longer be used.
- Recovery must be possible after process termination between any two batches or projection steps.

### 6.7 Import report

Persist and export a machine-readable audit report with import/job IDs, source and manifest digests, cohort, schema/config versions, counts, chunk profile, source-group policy, duplicate/conflict summaries, PostgreSQL/Qdrant/Neo4j reconciliation, Phase 6 results, status transitions, timestamps, safe errors, retry/withdrawal receipts, and final readiness decision. It must contain no credentials and no evaluation labels. The local evaluator report may join by opaque question and paragraph IDs outside canonical indexes.

## 7. Withdrawal

Withdrawal is by import cohort. Resolve all unique documents through `dataset_paragraph_map`, invoke the existing logical document-withdrawal semantics once per document, retry Qdrant exact-point cleanup and Neo4j outbox deactivation until reconciled, then mark the job `withdrawn`. Retain immutable PostgreSQL revisions and historical citation pointers; historical resolution must report withdrawn status and must not make the source eligible as active evidence. Withdrawal is idempotent and leaves its audit record.

If a license or user decision requires physical erasure, stop: the current history-preserving design cannot satisfy that requirement. A separately reviewed retention/purge design must account for citations, shared references, WAL/backups, vectors, graph copies, and experiment artifacts.

## 8. Resource estimates and assumptions

### Measured from the verified local preparation artifacts

| Quantity | Observed value |
|---|---:|
| Raw development JSONL | 30,439,728 bytes (about 29.03 MiB) |
| Prepared artifact directory | 38,671,743 bytes (about 36.88 MiB) |
| Prepared unique paragraphs | 6,858 |
| 500-question sample question-paragraph occurrences | 9,997 |
| 500-question unique sample paragraphs | 6,858 |
| Smoke unique paragraphs | 391 |
| Smoke chunks under current profile | 436 |
| Full sample chunks under current profile | 7,736 |
| Full sample paragraph text UTF-8 | 3,398,153 bytes |
| Full sample chunk text including overlap | 3,503,667 bytes |
| Smoke paragraph text UTF-8 | 189,151 bytes |
| Smoke float32 dense vectors at 384 dimensions | about 0.639 MiB raw |
| Full sample float32 dense vectors at 384 dimensions | about 11.33 MiB raw |
| D: free space at prior audit check | 188.37 GiB |

The prepared sample’s paragraph texts had no LF/NFC changes under the observed normalization check. The current embedding configuration is `sentence-transformers/all-MiniLM-L6-v2`, pinned revision, 384 dimensions, CPU, local-files-only, batch size 32.

### Estimates and limits

PostgreSQL text/blob lower bound measured from artifact lengths is approximately 17,201,793 bytes (about 16.4 MiB), before JSONB, row/page overhead, indexes, WAL, migration overhead, and backups. Qdrant raw vector lower bound is approximately 11.33 MiB for 7,736 chunks; actual collection storage includes payload and index overhead. These are storage lower bounds, not measured database growth. No actual Postgres, Qdrant, Neo4j, Docker volume, WAL, or backup growth was measured for this import. No GPU is assumed or required by the pinned CPU embedding configuration.

Prior audit observed 188.37 GiB free on D:, which is ample relative to raw/prepared data but does not establish free space in Docker volumes or the database host. Before applying, measure the actual volume hosting PostgreSQL, Qdrant, Neo4j, WAL, and backups; reserve at least twice the measured expected import growth on each database volume, plus existing operational headroom. Replace that multiplier with measured staging growth after the first synthetic integration import. Do not interpret this recommendation as a precise capacity measurement.

## 9. Known architecture conflicts and their resolution

| Existing behavior or recommendation | Conflict | Frozen resolution |
|---|---|---|
| Phase 6 resolver reads only published snapshots | Earlier execution ordering proposed Phase 6 before publish | Run importer-owned exact integrity checks before publish; run Phase 6 after publish; keep job pending and not experiment-ready until Phase 6 passes |
| Existing `publish()` stages and publishes in one transaction | Large corpus, external projection failures, no resumable job ledger | Dedicated importer uses nullable `published_at`, bounded idempotent batches, separate projection receipts and final publication |
| Existing API eligibility is keyed by `published_at` only | Import job can be pending Phase 6 while snapshot is technically addressable | Local/restricted operational gate; no snapshot ID until ready; shared deployment requires separately approved API-level gate |
| MuSiQue titles look like source names | Titles do not establish independent source origin; Phase 8 uses source-group diversity | One shared unknown-origin group per cohort; title grouping is audit metadata only |
| Dataset provides support flags and decomposition | Labels could leak into retrieval or be mistaken for a verified plan | Keep evaluator-only; only separately adjudicated annotation package enters graph/evidence storage |
| Existing withdrawal is logical and history preserving | Physical removal may be required by license | Logical withdrawal frozen as default; physical erasure remains unsupported and requires separate design |

## 10. Frozen implementation boundaries

The importer may add a dedicated local CLI and service, ledger models/store, additive migration, and focused tests. It must not modify Phases 1–8, change Phase 8 release gates, change document upload semantics, change dataset labels, implement E6/E7, or begin Phase 10. The implementation must first verify the live database migration head, effective graph configuration, actual database-volume capacity, and the exact prepared input manifest. This document does not authorize writes, migrations, or ingestion.
