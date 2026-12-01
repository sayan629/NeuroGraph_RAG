# Phase 5 validation

Validated on Windows in `D:\NeuroGraph-RAG` on 2026-12-01. Existing Phase 1–4 research content was left in place. No dependency versions were added or changed.

## Implemented

- Typed Pydantic contracts for entities, mentions, relation assertions, evidence, extraction results, build jobs/status, and bounded traversal results.
- Additive PostgreSQL graph tables in Alembic revision `0002`, with composite foreign keys back to canonical document chunks and a retryable Neo4j outbox.
- Deterministic configurable entity candidate and explicit relation-pattern interfaces; exact normalized-name/type entity resolution is separated and auditable.
- Unicode-aware source mapping that retains the canonical normalized pointer and original extracted-text offsets/excerpt.
- Idempotent, batched Neo4j projection with uniqueness constraints and indexes. PostgreSQL remains authoritative.
- Snapshot build/retry status, chunk error records, evidence-backed graph queries, bounded traversal, graph health, and withdrawal deactivation.
- Graph API and architecture documentation, plus unit and Docker-backed integration coverage.

## Files

Created:

- `apps/api/app/api/graph.py`
- `apps/api/app/core/graph_config.py`
- `apps/api/app/db/graph_store.py`
- `apps/api/app/schemas/graph.py`
- `apps/api/app/services/entity_resolution.py`
- `apps/api/app/services/graph.py`
- `apps/api/app/services/graph_extraction.py`
- `apps/api/app/services/graph_queries.py`
- `apps/api/tests/test_graph_core.py`
- `tests/integration/test_graph_live.py`
- `infrastructure/migrations/versions/0002_add_provenance_graph.py`
- `docs/architecture/phase_5_graph_design.md`, `graph_schema.md`, `graph_provenance.md`, `entity_extraction.md`, `entity_resolution.md`, `relation_extraction.md`, `graph_build_pipeline.md`, `graph_api.md`, and this validation report.

Modified:

- `.env.example`, `README.md`
- `apps/api/app/api/retrieval.py`, `apps/api/app/db/connections.py`, `apps/api/app/db/document_store.py`, `apps/api/app/main.py`, and `apps/api/app/models/documents.py`

## Schema and provenance

Canonical source identity remains `(snapshot_revision, document_id, chunk_id)`. A canonical source span is `(snapshot_revision, document_id, chunk_id, start_char, end_char)` with normalized chunk-relative half-open code-point offsets. `source_span_id` is only a deterministic UUIDv5 alias derived from that tuple. Phase 5 adds original extracted-text offsets and exact source text to mentions and relation evidence without changing Phase 4 citation identity.

PostgreSQL stores build jobs, snapshot-scoped entities, mentions, assertions, evidence and outbox events. Neo4j projects `Entity`, `DocumentSnapshot`, `Chunk`, `EntityMention`, `RelationAssertion`, and `RelationEvidence` nodes. Assertion qualifiers are part of assertion identity; each independent evidence passage has its own record and projection node. No document body is copied into Neo4j.

## Extraction and resolution

The default local extractor identifies configurable regex spans and proper-name candidates labeled `OTHER`. It leaves confidence unset because the baseline is not calibrated. Relation extraction requires a configured explicit cue pattern with exact subject and object mention matches in the same sentence. Co-occurrence alone does not create a relation. Assertions describe extraction output, not verified facts.

Resolution normalizes with Unicode NFC, whitespace collapse and casefolding. Exact name/type matches merge only within one snapshot. It uses no fuzzy similarity or cross-snapshot coreference. Same-name same-type homonyms can merge; this is a known baseline limitation. Resolution method and scope are stored with mention metadata.

## Lifecycle and API

The canonical chunk composite key has foreign keys from every source-bearing graph row. Each chunk's graph writes and projection events commit together in PostgreSQL. Neo4j writes are idempotent and batched in a separate transaction. A job reports success only when all active chunks complete and all projection events are acknowledged. Partial/failed jobs can be retried by posting the same snapshot build request.

Withdrawal keeps historical records, commits a source tombstone and graph-deactivation event, and excludes the document from active graph reads immediately. Neo4j marks affected projected evidence inactive when the retryable event applies. The document delete route returns 202 while vector or graph cleanup remains pending. A new snapshot creates separate graph identities.

Routes are documented in [graph API](graph_api.md): build/status, entity list/detail/mentions, relation list/detail, bounded traversal, and graph health. Lists are paginated; traversal depth is capped and every returned relation is resolved through PostgreSQL.

## Validation results

| Validation | Result |
|---|---|
| Backend unit and integration suite | **PASSED** — 35 passed, 1 skipped. The skipped case requires the optional cached CPU encoder. |
| Docker-backed graph integration | **PASSED** — live PostgreSQL and Neo4j build, duplicate/retry behavior, contradictory qualifiers, multiple evidence passages, bounded traversal, source validation, and withdrawal deactivation. |
| Ruff | **PASSED** — `ruff check apps/api/app apps/api/tests tests/integration/test_graph_live.py` |
| mypy | **PASSED** — `mypy apps/api/app` |
| Alembic | **PASSED** — revision `0002` applied; `alembic check` reported no schema drift. |
| Docker API image | **PASSED** — rebuilt with the core dependency set; all five local services were healthy, and `/api/v1/graph/health` returned `{"status":"healthy"}`. Port 8000 was already in use, so the container API was tested on port 8001. |
| Frontend lint, TypeScript, build and format | **PASSED** — `pnpm lint:web`, `pnpm typecheck:web`, `pnpm build:web`, and `pnpm format:check`. |
| Windows/Python compatibility | **PASSED** — validation ran in the existing Python 3.12 Windows environment. |
| Browser-rendered connectivity | **PENDING MANUAL CHECK** — this is the existing Phase 3 browser-verification item. |
| Git metadata and hosted CI | **PENDING** — the workspace has no Git metadata or configured remote. |
| Optional MLflow/AI extras | **NOT TESTED** — the Phase 4 optional real-encoder integration case was skipped because its optional cached encoder was not enabled. |

## Commands run

From `D:\NeuroGraph-RAG`:

```powershell
apps/api/.venv/Scripts/alembic.exe -c apps/api/alembic.ini upgrade head
apps/api/.venv/Scripts/alembic.exe -c apps/api/alembic.ini check
apps/api/.venv/Scripts/ruff.exe check apps/api/app apps/api/tests tests/integration/test_graph_live.py
apps/api/.venv/Scripts/mypy.exe apps/api/app
$env:NEUROGRAPH_LIVE_API_URL = 'http://127.0.0.1:8001'
apps/api/.venv/Scripts/python.exe -m pytest -q apps/api/tests tests/integration
$env:API_PORT = '8001'
docker compose --profile container-api up -d --build api
pnpm lint:web
pnpm typecheck:web
pnpm build:web
pnpm format:check
```

The graph integration test requires local PostgreSQL and Neo4j. Health and retrieval integration checks also require the API, Qdrant, and Redis. The optional encoder test requires the embedding extra and warmed model cache.

## Known limits and deferred work

The default regex baseline is not general-purpose NER. Exact-match resolution has homonym risk. Relation rules require local configuration and have no calibrated confidence. Build operations run synchronously in the request process; there is no separate queue worker. Projection retries occur on repeat build or withdrawal requests, not through a scheduled background worker. No graph extraction quality benchmark was run. Source-span verification judgments, AGRA control, adaptive graph expansion, answer generation and citation verification remain deferred.

## Recommended Phase 6 scope

Define and audit versioned source-span verification judgments for extracted relations. Use canonical PostgreSQL resolution, exact claim/span inputs, independent support and contradiction labels, and explicit abstention reasons. Validate against human-reviewed natural examples and controlled pointer, direction, negation, time, and scope defects before connecting verifier outcomes to adaptive retrieval or answer release.
