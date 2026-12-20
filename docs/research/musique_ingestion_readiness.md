# MuSiQue Corpus Ingestion Readiness Audit

**Audit date:** 2026-12-01

**Workspace:** `D:\NeuroGraph-RAG`

**Scope:** Read-only architecture and prepared-artifact audit. No database, migration, dataset, API, or
application record was modified. This audit does not authorize ingestion or E6/E7 execution.

## Executive summary

**Dataset preparation is verified; corpus ingestion is NO-GO pending an approved importer and
reviewed annotations.** The local MuSiQue-Ans v1.0 development file matches the saved source
checksum. It contains 2,417 unique answerable examples with no invalid records. The deterministic
500-question sample and 20-question smoke subset verify, along with 6,858 deduplicated paragraph
records and their DB-free import manifest. The existing document/chunk/span records can represent
the resulting corpus without replacing Phase 4–8 canonical keys, but the existing upload interface
cannot import 6,858 separately keyed paragraphs in one snapshot, and its service conflates document
title with source key and assigns a source group per document.

The current model stores original and normalized text and has a grapheme-aware mapping back to
original offsets. For the 6,858 prepared paragraphs, the existing LF/NFC normalization changes
zero paragraph strings. The default chunker would produce 7,736 chunks, below the 10,000 chunk
snapshot limit. Exact offsets therefore look feasible if a dedicated importer preserves each
paragraph's exact UTF-8 text and validates its hash before publication. That feasibility has not
been demonstrated through a published database snapshot in this audit.

**E6/E7 is also NO-GO.** Phase 7 requires externally supplied validated plans; the MuSiQue
decomposition is not such a plan. There is no annotation/import bridge for reviewed relations and
sentence spans. Phase 8 rejects Mode A at more than one gate, so setting
`ANSWER_ALLOW_ABLATION_HANDOFF=true` alone does not enable an E6 answer arm. Do not change Phase 8
acceptance in this task. A separately designed and approved experiment-only adapter is required if
the target endpoint includes Phase 8 answer release.

## Verified prepared data

### Reconcile earlier readiness records

Some Phase 9 readiness/protocol files still say that no local MuSiQue file or prepared output exists
(`docs/research/musique_first_experiment_readiness.md`,
`docs/research/phase_9_dataset_protocol.md`, `docs/research/phase_9_results.md`, and
`docs/architecture/musique_preparation_validation.md`). Those statements reflect their earlier
inspection checkpoint. This audit has now verified the local raw file and prepared outputs listed
below; it does not modify those historical records. No experiment, published corpus snapshot, or
database import is thereby implied.

The read-only command

```powershell
.\apps\api\.venv\Scripts\python.exe .\apps\api\scripts\prepare_musique.py verify `
  --input .\research\datasets\raw\musique_ans_v1.0_dev.jsonl `
  --output-dir .\data\benchmarks\musique\v1.0
```

returned `status=verified`, `sample_size=500`, `smoke_size=20`, `smoke_is_subset=true`,
`paragraph_count=6858`, and `import_record_count=6858`.

| Artifact | Rows | Bytes | SHA-256 |
|---|---:|---:|---|
| Raw `musique_ans_v1.0_dev.jsonl` | 2,417 | 30,439,728 | `15fa63794d18a94ce12411aca6e2327e65b6e83b0b1490efab3f1962e48abf3b` |
| `manifests/dev_500.jsonl` | 500 | 6,416,061 | `65a6d86d639492f4b5f2a1e74c269b639a77d4f269b6889b94441e2e01ec3263` |
| `manifests/dev_smoke_20.jsonl` | 20 | 245,387 | `c1d1cf2371d8417edf4ab667e14a8be1583afa319b2119078fcb12965457a2c5` |
| `paragraphs/paragraphs.jsonl` | 6,858 | 8,848,557 | `30d584fc2c8886b84d04349b5e16709cc30ec6d1de573939054fd8512a16743f` |
| `import_manifest.jsonl` | 6,858 | 11,425,244 | `b71e358dd9f620e5abb92b5d0e54ad91b816addc040490b6fb96ba5af3bb783d` |
| `import_manifest_export.jsonl` | 6,858 | 11,425,244 | same as `import_manifest.jsonl` |

The two import manifests are byte-identical. The prepared directory occupies 38,671,743 bytes.
The 500-row metadata records v1.0, `dev`, seed 42, the SHA-256 rank policy, software version
`phase9-musique-preparation-v1`, Python 3.12.14, and the source path/hash. The full source report
records 2,417 eligible answerable rows, zero duplicate IDs, zero malformed/invalid records, and
2,417 available decomposition lists.

### Record observations

- All 500 sampled question objects have the keys `id`, `paragraphs`, `question`,
  `question_decomposition`, `answer`, `answer_aliases`, and `answerable`. IDs are preserved as
  strings such as the original hop-prefixed IDs. `answer` is a string in all 500; there is no
  separate `answer_type` field.
- A representative row has 20 candidate paragraph records with `idx`, `title`, `paragraph_text`,
  and `is_supporting`. Its two support flags align with the decomposition's paragraph indexes. The
  decomposition includes subquestion, answer, and `paragraph_support_idx` fields; these are dataset
  annotations, not authenticated runtime plans.
- The 500 examples contain 9,997 question-to-paragraph occurrences. Deduplication produced 6,858
  paragraph identities; 1,501 identities are reused and 3,139 repeated occurrences are retained
  in occurrence references rather than duplicated in paragraph storage.
- Each of the 500 questions has 2–4 supporting paragraphs, 1,357 supporting occurrences total.
  All 500 are listed as having multiple supporting paragraphs. The 20-question smoke set has 55
  support occurrences; all 20 questions have 2–4 hops/support paragraphs. There are 391 distinct
  `(title, exact text)` paragraph pairs among its 400 context occurrences.
- Neither the raw schema nor the prepared report supplies verified supporting sentences, manual
  entity/relation annotations, or canonical NeuroGraph IDs. A paragraph support flag does not
  establish that the whole paragraph supports a particular claim.

## Architecture and contracts inspected

- [Phase 4 ingestion](../architecture/document_ingestion.md),
  [document provenance](../architecture/document_provenance_model.md),
  [chunking](../architecture/chunking_strategy.md), and
  [Phase 4 validation](../architecture/phase_4_validation.md).
- [Phase 5 graph design](../architecture/phase_5_graph_design.md),
  [graph provenance](../architecture/graph_provenance.md),
  [graph build pipeline](../architecture/graph_build_pipeline.md), and
  [Phase 5 validation](../architecture/phase_5_validation.md).
- [Phase 6 verification design](../architecture/phase_6_verification_design.md),
  [source resolution](../architecture/source_resolution.md),
  [evidence verification](../architecture/evidence_verification.md), and
  [Phase 6 validation](../architecture/phase_6_validation.md).
- [Phase 7 controller design](../architecture/phase_7_agra_controller_design.md),
  [Phase 7 validation](../architecture/phase_7_validation.md),
  [Phase 8 answer design](../architecture/phase_8_answer_generation_design.md),
  [Phase 8 compatibility](../architecture/phase_8_compatibility_assessment.md), and
  [Phase 8 validation](../architecture/phase_8_validation.md).
- Phase 9 preparation code and records: `apps/api/app/services/musique_preparation.py`,
  `apps/api/scripts/prepare_musique.py`, `docs/research/musique_preparation_protocol.md`,
  `docs/research/musique_annotation_readiness.md`, `docs/architecture/musique_provenance_mapping.md`,
  and `docs/architecture/musique_preparation_validation.md`.
- Static migration history: revisions `0001`–`0008` in
  `infrastructure/migrations/versions/`. Revision files show canonical documents/snapshots,
  graph/outbox, verification, AGRA, and answer persistence. **No database connection or current
  database-state query was performed.** The prior Phase 8 validation report records a development
  database at `0008`; this audit did not re-check that live state.

## Verified architecture facts and import blockers

1. **Canonical identity:** PostgreSQL owns snapshot, revision, and chunk text. The source pointer is
   `(snapshot_revision, document_id, chunk_id, start_char, end_char)` with half-open Unicode
   code-point offsets into normalized chunk text. Phase 5 `source_span_id` is a deterministic
   UUIDv5 alias, not a replacement key. Original offsets/excerpts are stored separately and checked
   via Phase 4 normalization mapping.
2. **Text changes:** the standard profile applies LF normalization and NFC. The original extracted
   text and raw-file checksum are retained. For these prepared paragraphs, inspection found no text
   changes under that profile. If a future paragraph does change, preserve the original text and
   use the existing grapheme map; map normalized chunk offsets back to original code-point offsets
   and verify the exact original slice. Never reuse prepared paragraph offsets as normalized chunk
   offsets without this mapping.
3. **Upload limits:** `/api/v1/documents/upload` defaults to 8 files/request (hard configuration
   maximum 32), 5,000,000 bytes/file, and 10,000,000 bytes/batch (hard maximums 20,000,000 and
   40,000,000). It cannot upload 6,858 paragraph documents in one request. Multiple requests would
   create distinct immutable snapshots, not append to one snapshot. A dedicated internal importer is
   needed; do not work around this by relabeling separate snapshots as one.
4. **Service seam:** `DocumentStore.publish()` accepts an internal list and can stage up to 10,000
   chunks by default, but it uses `ExtractedDocument.filename` both as `documents.source_key` and
   `document_revisions.title`; it also sets each source group to a document-scoped stable ID and
   does not fill `source_locator`. The schema already has separate `source_key`, `title`, and
   `source_locator` columns; an import-specific publishing record/service can use them without
   changing the public API. The import service must also support a conservative source-group map.
5. **Chunk/index capacity:** applying the current default chunker in memory to the actual 6,858
   paragraphs yields 7,736 chunks (800 target, 120 overlap, 160 minimum, 1,000 maximum), below the
   configured 10,000 chunk cap. 762 paragraphs split into multiple chunks. Qdrant dense indexing is
   currently triggered lazily by dense/hybrid retrieval; `QdrantDenseRetriever.index()` checks and
   upserts idempotent batches. Sparse BM25 is rebuilt in memory on each retrieval request; there is
   no persisted sparse index. Ingestion needs an explicit dense-index reconciliation step before
   releasing the snapshot for the experiment.
6. **Graph:** Phase 5 writes entity mentions, assertions, evidence, and outbox events to PostgreSQL;
   Neo4j is a projection. Its build job is idempotent by snapshot/extractor configuration and can
   retry partial work; outbox records retry failed projection events. The current graph build runs
   configured extractors, not human annotation review. No public manual-annotation import route or
   reviewer/adjudication ledger was found. `GraphSettings` defaults to empty entity patterns and
   relation rules; the effective local `.env` graph configuration was not inspected, so no claim is
   made about the active extractor configuration.
7. **Source groups:** the existing publisher creates one group per logical document. The dataset
   has 5,818 distinct titles among 6,858 paragraph identities, with 426 titles covering multiple
   distinct paragraphs (up to 18). A one-paragraph-per-document import would make related passages
   appear as separate source groups unless the importer groups them. MuSiQue provides titles but no
   source URLs here. Until source identity is reviewed, do not interpret UUID group counts across
   different titles as proven source independence, and do not set multi-source evidence requirements
   based on paragraph count.
8. **Plans and answer release:** Phase 7 accepts a structurally valid external `AGRAQueryPlan` bound
   to the target snapshot; it does not convert MuSiQue decomposition fields into plans. Phase 8
   requires the complete plan/witness, persisted canonical handoff, source references, and its own
   claim/citation release checks.

## Storage and processing estimate

Observed D: free space was **188.37 GiB** at this audit. The raw JSONL is 29.03 MiB; prepared
artifacts occupy 36.88 MiB. The unique paragraph text totals 3,398,153 UTF-8 bytes. With the current
chunker, chunk text including overlap totals 3,503,667 UTF-8 bytes. As a lower bound on PostgreSQL
text/blob payload, original file bytes + original text + normalized text + chunk text + per-chunk
original excerpt total about **16.4 MiB**; row, JSONB, index, WAL, and backup overhead are additional
and not measured.

The configured encoder is pinned `sentence-transformers/all-MiniLM-L6-v2`, 384 dimensions, CPU,
local-files-only. 7,736 uncompressed float32 vectors require about **11.33 MiB** before Qdrant
payload, HNSW, segment, and storage overhead. Sparse BM25 is in-memory per request. Graph row and
Neo4j sizes cannot be estimated until reviewed assertions are defined; no graph facts are invented.
The actual Docker/PostgreSQL/Qdrant volume path and its free space were not inspected. These figures
are planning bounds, not a storage guarantee.

## Go/no-go recommendation

**NO-GO for import today.** The source and prepared artifacts are internally verified, but the
import service must first separate source key/title, preserve source-group semantics, stage and
reconcile dense/graph projections, and emit a canonical ID mapping and import audit. The 20-question
annotation pilot must then create reviewed plans and span-backed graph annotations with gold labels
held outside runtime inputs. Only after those records pass the acceptance gates in
[the execution plan](../architecture/musique_ingestion_execution_plan.md) should a separately
authorized ingestion run proceed. E6/E7 remains independently blocked as analyzed in
[the blocker report](musique_e6_e7_blocker_analysis.md).

## Audit trail: inspected files and executed commands

### Dataset and prepared artifacts inspected

- `research/datasets/raw/musique_ans_v1.0_dev.jsonl`
- `data/benchmarks/musique/v1.0/manifests/dev_500.jsonl`
- `data/benchmarks/musique/v1.0/manifests/dev_500.metadata.json`
- `data/benchmarks/musique/v1.0/manifests/dev_smoke_20.jsonl`
- `data/benchmarks/musique/v1.0/manifests/dev_smoke_20.metadata.json`
- `data/benchmarks/musique/v1.0/paragraphs/paragraphs.jsonl`
- `data/benchmarks/musique/v1.0/import_manifest.jsonl`
- `data/benchmarks/musique/v1.0/import_manifest_export.jsonl`
- `data/benchmarks/musique/v1.0/reports/validation_report.json`
- `data/benchmarks/musique/v1.0/reports/annotation_readiness.json`

The JSONL files were counted and hashed; representative question, paragraph, and import records
were parsed in memory. No record was written.

### Research and architecture documents inspected

- `docs/architecture/document_ingestion.md`
- `docs/architecture/document_provenance_model.md`
- `docs/architecture/chunking_strategy.md`
- `docs/architecture/phase_4_validation.md`
- `docs/architecture/phase_5_graph_design.md`
- `docs/architecture/graph_provenance.md`
- `docs/architecture/graph_build_pipeline.md`
- `docs/architecture/phase_5_validation.md`
- `docs/architecture/phase_6_verification_design.md`
- `docs/architecture/source_resolution.md`
- `docs/architecture/evidence_verification.md`
- `docs/architecture/phase_6_validation.md`
- `docs/architecture/phase_7_agra_controller_design.md`
- `docs/architecture/phase_7_validation.md`
- `docs/architecture/phase_8_answer_generation_design.md`
- `docs/architecture/phase_8_compatibility_assessment.md`
- `docs/architecture/phase_8_validation.md`
- `docs/architecture/phase_9_validation.md`
- `docs/architecture/musique_provenance_mapping.md`
- `docs/architecture/musique_preparation_validation.md`
- `docs/research/musique_first_experiment_readiness.md`
- `docs/research/musique_preparation_protocol.md`
- `docs/research/musique_annotation_readiness.md`
- `docs/research/phase_9_dataset_protocol.md`
- `docs/research/phase_9_experiment_design.md`
- `docs/research/phase_9_baseline_protocol.md`
- `docs/research/phase_9_results.md`

### Application contracts and migration files inspected

- `apps/api/app/models/documents.py`
- `apps/api/app/db/document_store.py`
- `apps/api/app/db/vector_store.py`
- `apps/api/app/db/graph_store.py`
- `apps/api/app/services/documents.py`
- `apps/api/app/services/chunking.py`
- `apps/api/app/services/retrieval.py`
- `apps/api/app/services/retrievers.py`
- `apps/api/app/services/embeddings.py`
- `apps/api/app/services/graph.py`
- `apps/api/app/services/graph_queries.py`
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

### Commands executed

From `D:\NeuroGraph-RAG`:

```powershell
Get-Content 'C:\Users\KIIT\.codex\attachments\674142a3-b3dc-449d-872f-bde6af74822c\Pasted text.txt' -Raw
Get-ChildItem data/benchmarks/musique/v1.0 -Recurse -File | Select-Object FullName,Length
Get-ChildItem research/datasets/raw -File -ErrorAction SilentlyContinue | Select-Object Name,Length
rg --files docs apps/api infrastructure | rg "(phase_[45678]|document|snapshot|chunk|source_span|evidence|citation|graph|outbox|qdrant|neo4j|migration|musique|ingestion)"
Get-PSDrive D | Select-Object Name,@{N='FreeGiB';E={[math]::Round($_.Free/1GB,2)}},@{N='UsedGiB';E={[math]::Round($_.Used/1GB,2)}}
git status --short
git diff --check
```

Read-only `rg -n` searches located contract fields and implementation branches. Inline Python commands
using `@' ... '@ | & .\apps\api\.venv\Scripts\python.exe -` parsed the representative rows,
computed file SHA-256/counts, and ran the existing chunker in memory for storage/capacity estimates.
The prepared-artifact verifier was run exactly as follows:

```powershell
& .\apps\api\.venv\Scripts\python.exe .\apps\api\scripts\prepare_musique.py verify `
  --input .\research\datasets\raw\musique_ans_v1.0_dev.jsonl `
  --output-dir .\data\benchmarks\musique\v1.0
```

No database URL was used, no database or migration command was run, no application API was called,
and no network/download, package installation, provider call, benchmark, or experiment was run.
Only the five audit documents named in this deliverable were created; existing source, prepared
data, and prior research records were left unchanged.
