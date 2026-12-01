# Phase 4 validation

| Check | Result |
|---|---|
| PDF, TXT and Markdown ingestion | **PASSED**. In-memory two-page PDF extraction, valid uploads, and rejection of invalid, blank and oversized files were exercised. |
| Chunking and provenance | **PASSED**. Tests covered overlap, heading and page boundaries, repeated text, Unicode normalization, original excerpts, canonical lookup, scope checks, and offsets beyond a chunk. |
| CPU embedding | **PASSED**. The pinned all-MiniLM-L6-v2 revision produced 384-dimensional batch and query vectors. The real encoder was mounted in the API integration test with the warmed model cache. |
| PostgreSQL and Qdrant | **PASSED**. Migration 0001 applied, Alembic detected no schema drift, and real Qdrant accepted and searched the projection. The integration test checked repeated ingestion, vector reuse, and physical vector removal after a retried withdrawal. |
| Dense, BM25 and hybrid | **PASSED**. API tests exercised all three routes, preservation of component scores and IDs, and source metadata after fusion. |
| RRF and evaluation functions | **PASSED**. Isolated tests covered duplicate handling, one-based rank arithmetic, empty results and metrics on toy labels. |
| API image and health | **PASSED**. The rebuilt core API image started against Docker services and returned HTTP 200 for retrieval configuration. |
| Backend quality | **PASSED**. Ruff lint and formatting, mypy, and 19 unit tests. |
| Docker-backed integration | **PASSED**. Five health checks and two retrieval scenarios, one with a deterministic encoder and one with the cached real CPU model. |
| Research benchmark | **NOT TESTED**. The CLI and configuration are available. No benchmark dataset was evaluated and no effectiveness result is claimed. |

The initial Windows CPU integration run passed assertions but emitted native access-violation diagnostics. A single-threaded OpenMP and MKL run completed cleanly. The encoder now supplies those defaults on Windows and retains explicit operator overrides. The final seven-test integration run passed with both environment overrides unset and produced no native access-violation diagnostics.

## Verification commands

```powershell
Set-Location D:\NeuroGraph-RAG
apps/api/.venv/Scripts/alembic.exe -c apps/api/alembic.ini upgrade head
apps/api/.venv/Scripts/alembic.exe -c apps/api/alembic.ini check
$env:NEUROGRAPH_LIVE_API_URL = 'http://127.0.0.1:8000'
$env:HF_HOME = "$PWD/.local/huggingface"
$env:NEUROGRAPH_TEST_REAL_ENCODER = '1'
Set-Location apps/api
.venv/Scripts/python.exe -m pytest -q
.venv/Scripts/python.exe -m pytest -q ../../tests/integration
```

Live tests require the running API and Docker-backed dependencies. The real encoder variant additionally requires the embedding extra and model cached at HF_HOME. Run the live tests without NEUROGRAPH_TEST_REAL_ENCODER to exercise the deterministic test encoder independently.

## Changed workspace areas

The API contains a new retrieval router, settings, typed schemas, ingestion/chunking/embedding/retrieval/evaluation services, persistence adapters and document tables. The existing API lifecycle exposes managed connections to the new services. Dependencies are locked in the API project. Infrastructure contains Alembic revision 0001. The test suites contain the core and live retrieval tests. README, architecture and algorithm documents, and the experiment protocol describe the new paths. Existing Phase 1–3 research and algorithm records are preserved.

## Limitations and Phase 5 preparation

PDF validation supports extracted digital text and page numbers, with OCR deferred. Chunking uses structural heuristics and leaves token counts unset. The sparse reference rebuilds per search, and dense queries reconcile a bounded snapshot against Qdrant. Withdrawal preserves historical evidence and requires an explicit retry if vector cleanup is pending. See the [retrieval architecture](retrieval_architecture.md) and [provenance model](provenance_model.md).

After approval, define graph entity, relation and extractor-version contracts referencing the canonical source keys, then audit source resolution on a frozen development snapshot. Phase 5 is awaiting approval.
