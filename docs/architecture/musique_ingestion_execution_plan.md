# MuSiQue Ingestion Execution Plan

**Status:** Proposed; not implemented or executed. This plan uses a controlled manual-annotation
pilot and preserves the Phase 4–8 canonical identity and release gates.

## Scope and corpus snapshots

Use two separate dataset-scoped immutable snapshots rather than mixing the smoke and later 500-row
validation corpora:

| Stage | Questions | Context paragraph identities | Default chunks | Use |
|---|---:|---:|---:|---|
| Smoke | 20 | 391 | 436 | Annotate and dry-run the first pipeline; results are not statistically conclusive. |
| Development validation | 500 | 6,858 | 7,736 | Later experiment only after the larger annotation and pairing requirements are complete. |

The smoke snapshot contains all 400 context occurrences for the 20 questions, deduplicated to 391
paragraphs. It excludes paragraph documents that occur only in the other 480 questions. This keeps
the smoke retrieval pool aligned with its questions and avoids graph annotations for one subset
while unannotated development paragraphs from the larger sample are also searchable. Use a separate
corpus slug and plan/snapshot binding for each stage. The 500-row manifest remains nested in the
smoke provenance; do not treat the smoke result as held-out or conclusive.

## Proposed import job and mapping records

Before implementation, define a durable, idempotent import job record (a new additive migration may
be appropriate; no migration was created in this audit):

```json
{
  "schema_version": "dataset-import-job-v1",
  "import_id": "<UUID>",
  "idempotency_key": "<SHA-256(dataset source + frozen subset + config + importer version)>",
  "dataset": "musique-ans",
  "dataset_version": "v1.0",
  "split": "dev",
  "source_dataset_sha256": "<raw JSONL checksum>",
  "question_manifest_sha256": "<frozen sample manifest checksum>",
  "paragraph_manifest_sha256": "<exact paragraph subset checksum>",
  "annotation_ledger_sha256": "<adjudicated annotation package checksum>",
  "corpus_id": "<dataset-scoped corpus slug>",
  "normalization_version": "lf-nfc-v1",
  "chunking_profile": {"version": "chunk-v1", "size": 800, "overlap": 120},
  "embedding_identity": {"model": "<pinned model>", "revision": "<pinned revision>"},
  "importer_version": "<version>",
  "snapshot_revision": "<canonical UUID or null until staged>",
  "state": "validated|staged|vectors_ready|graph_ready|published|failed|quarantined",
  "counts": {"questions": 20, "paragraphs": 391, "chunks": 436},
  "created_at": "<UTC>",
  "updated_at": "<UTC>",
  "failure_class": null
}
```

The job is an audit/control record, not a replacement for PostgreSQL canonical document records.
Keep a separate immutable paragraph-to-document/chunk mapping using the contract in
[canonical provenance mapping](musique_canonical_provenance_mapping.md). Either persist that mapping
in a dataset-scoped map table with composite foreign keys to canonical records or retain a
versioned, hashed sidecar and verify it against PostgreSQL on every run. Do not add dataset labels
to indexed text or Qdrant payloads.

## Repeatable execution sequence

### 0. Freeze inputs and configuration

- Verify the raw file, 500/20 manifests, paragraph manifest, and import manifest hashes. Keep the raw
  development file under the ignored `research/datasets/raw/` path and derived artifacts under
  ignored `data/benchmarks/musique/`.
- Select only the 391 paragraph IDs referenced by the 20 smoke questions for the first snapshot.
  Keep all 400 question/paragraph occurrences and support labels in the annotation/evaluation
  sidecar. Do not place answers, aliases, decomposition answers, support indices, or support flags
  in source content, indexed metadata, or model prompts.
- Freeze corpus slug, importer/schema version, source-key policy, title/source-group policy,
  normalizer/chunker versions, encoder/revision, graph annotation schema, plan condition, and
  annotation-ledger hash. Do not inspect or print secrets while recording configuration.

### 1. Dry-run validation, with no database connection

The future importer needs an explicit `dry-run` command. It should read the files and emit a report
without opening PostgreSQL, Qdrant, or Neo4j. Require:

- raw JSONL source hash matches the saved metadata; split is dev; row IDs are unique; sampled
  question rows exactly equal the source rows; smoke IDs equal the first 20 full-sample IDs;
- every paragraph ID recomputes from dataset/release/split/title/text hash; every source record hash,
  occurrence, paragraph index, and support flag matches the sample; `import_manifest.jsonl` and
  `import_manifest_export.jsonl` are byte-identical;
- original text UTF-8 SHA-256 equals the manifest, offsets are exactly `0..len(text)`, and the
  current normalizer output and recorded normalization map are verified;
- source keys are unique and within 255 characters; titles fit the 255-character column; paragraph
  bytes/characters fit processor limits; no invalid UTF-8, NUL, empty paragraph, or unsupported
  source is silently repaired;
- the exact default chunker run fits `max_snapshot_chunks=10000`; all proposed evidence spans fit a
  canonical chunk and map back to exact original text;
- the snapshot manifest digest, document/chunk IDs, source-group assignments, expected index point
  IDs, graph annotation count, and import idempotency key are generated deterministically;
- no existing source key, snapshot manifest, or import key conflicts with different content.

Record all validation errors and warnings; fail the dry run on any unreconciled identity or offset.
No current import `dry-run` command exists. The existing `prepare_musique.py verify` command only
verifies prepared files and deterministic selection; it is not a DB importer preflight.

### 2. Stage canonical PostgreSQL records

Use a new dataset import service; do not make 858+ multipart upload requests or label their
snapshots as one corpus. Stage every source paragraph as a document using:

- `source_key=dataset:musique-ans:v1.0:dev:<source_paragraph_id>`;
- exact dataset title in the distinct canonical title field;
- a dataset paragraph URI in `source_locator`;
- original UTF-8 paragraph bytes/text and both original and normalized SHA-256 values;
- deterministic `document_id`, `snapshot_revision`, chunk IDs, and source-span aliases using the
  existing `stable_id` and complete snapshot manifest rules;
- a reviewed conservative source-group mapping (or explicit unknown-origin status), not the current
  automatic one-group-per-paragraph default for claims of multi-source independence.

The current `DocumentStore.publish()` marks a snapshot published in the same transaction that
stores its documents and chunks. The safe import path should stage the snapshot with `published_at`
unset, then expose it only after projections and provenance checks pass. This is a new service
behavior, not present in the current code. Keep ordinary `/documents/upload` semantics unchanged.

### 3. Verify canonical provenance while still unpublished

Re-read the staged revisions/chunks from PostgreSQL and reconcile 1:1 against the import map:

- exact raw text and hashes; normalized text hash; source key/title/locator; dataset/release/split;
- every paragraph source key resolves to its expected one document ID and revision;
- every chunk's document interval and text digest match its normalized document slice;
- all recorded original excerpts/offsets match the exact original-text slice after grapheme-map
  conversion;
- every reviewed sentence evidence interval maps to one fully containing chunk; no zero-width,
  out-of-bounds, stale, cross-document, or cross-snapshot spans;
- expected totals match: smoke 391 documents/436 chunks; full dev500 6,858/7,736 under the frozen
  default chunker, unless a different approved profile is explicitly recorded.

If any check fails, keep the snapshot unpublished and quarantine the import job. Do not repair text,
offsets, or labels in place.

### 4. Build and reconcile dense/sparse retrieval projections

- Embed the staged chunks with the pinned 384-dimensional CPU encoder. The encoder is local-files-only
  and will fail if the exact model revision is not cached. Use bounded batches and persist encoder
  identity/configuration with the import audit.
- Use deterministic Qdrant point IDs and canonical snapshot/document/chunk payloads. Qdrant upsert is
  idempotent, but there is no dataset import outbox or snapshot-level rollback helper. Record batch
  completion, retry failed batches, compare every expected ID/payload to Qdrant, and add exact-ID
  cleanup/reconciliation for abandoned unpublished snapshots. Do not drop a shared embedding
  collection.
- Explicitly finish indexing before publication. Today dense indexing occurs lazily during a dense
  or hybrid query; using that side effect is not an import readiness gate.
- Sparse BM25 has no persistent index; it is rebuilt from canonical chunks per search. After
  publication, verify the corpus can be loaded into the sparse retriever without changing its
  chunk/provenance set.

For scale, Qdrant's raw 384-d float32 vectors are about 0.64 MiB for the smoke 436 chunks and 11.33
MiB for 7,736 full development chunks, before Qdrant payload/HNSW/segment overhead. Index in
batches of 128 points; the encoder itself uses batch size 32 by default.

### 5. Promote reviewed graph annotations and sync Neo4j

- Do not use support labels to select graph assertions. For the smoke snapshot, annotate all 391
  context paragraphs under the same blind protocol, including distractors.
- Translate adjudicated entity/relation/evidence annotations through the verified source map. Insert
  only accepted manual assertions/evidence with `extractor_metadata` linking the immutable annotation
  record, reviewer/guideline version, adjudication, and annotation hash.
- In the same PostgreSQL transaction, create stable Phase 5 graph outbox events. Keep rejected,
  uncertain, and conflicting annotations in the annotation ledger, not as accepted assertions.
- Retry the Phase 5 outbox until every event for the snapshot is acknowledged. Compare Neo4j
  projection identities/counts with PostgreSQL. The current `GraphBuildService` is extractor-driven;
  it has no manual-review import operation and requires a published snapshot. The new staging
  annotation importer is therefore a required design component.
- Run Phase 6 verification on each promoted evidence/assertion with the frozen verifier settings.
  Require source status active and reconcile exact IDs/spans/results. No result is generated from a
  paragraph support flag.

### 6. Publish atomically and release the snapshot ID

Only after PostgreSQL provenance, dense vectors, reviewed graph rows/outbox, Neo4j, and Phase 6
checks reconcile should the importer set `published_at` and import state to `published` in one final
PostgreSQL transaction. Then write a signed/hashed `import_audit.json` containing input/config
hashes, canonical mapping checksum, expected/actual counts, projection reconciliation, job state,
and any nonfatal warnings. Give the snapshot ID to the experiment runner only after acceptance.

The import job should be the gate for the experiment runner. Existing APIs primarily gate on
`published_at` and do not have an import-readiness status, so the future runner must reject snapshots
whose import ledger is not `published` and checksummed. Do not imply that this job gate already
exists.

## Idempotence, rollback, and retry

- Repeating an exact import key returns the existing job and snapshot mapping; a source/config hash
  mismatch under an existing key is a hard conflict.
- PostgreSQL staging uses deterministic document/chunk/assertion identities and one transaction per
  controlled stage; a failed transaction is retried from its immutable inputs.
- Qdrant retries use deterministic point IDs and payload comparisons. Failed unpublished snapshots
  use an exact point-ID cleanup manifest; never delete by broad corpus filter in a shared collection.
- Neo4j retries use the existing stable Phase 5 outbox keys and projection `MERGE` behavior. An
  outbox failure leaves the snapshot unpublished.
- Before publication, quarantine and clean only records/projection points owned by the failed import
  job; log the cleanup. After publication, do not mutate or delete canonical evidence. Mark a bad
  snapshot ineligible in the import ledger and create a new immutable snapshot with a new manifest.
  Preserve old IDs for any recorded run/citation audit.

## Acceptance criteria

The import is eligible for the 20-question smoke only when all conditions pass:

1. Source/prepared hashes and the exact 20-question subset verify; no answers, aliases, support
   flags, or decomposition answers appear in searchable paragraph text or graph payloads.
2. All 391 paragraph identities map to exact original text and canonical documents; all 436 default
   chunks and every source-offset/hash check reconcile.
3. The title/source-key/source-group policies are recorded; no unreviewed source-diversity claim is
   enabled.
4. Every promoted graph edge has adjudicated reviewer provenance and exact sentence evidence; all
   Neo4j outbox events reconcile to PostgreSQL; Phase 6 resolution succeeds.
5. All 20 externally validated plans conform to the Phase 7 schema and match the snapshot. Every
   gold support occurrence remains in a separate evaluator-only file.
6. Import audit state is `published`; dense expected point IDs/payloads match; sparse canonical
   chunks load; the published snapshot is accepted by a separately approved integration fixture.
7. Phase 8 E6/E7 compatibility has separate documented approval and tests before answer arms are
   run. No Phase 10 work is included.

Only after the smoke passes should the team prepare a distinct 500-question snapshot and expand
annotations. The 20-item smoke is a pipeline check, not a conclusive benchmark.
