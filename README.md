# NeuroGraph-RAG

Research workspace for evaluating provenance-aware adaptive retrieval in multi-hop question answering. Phase 3 supplies a local infrastructure stack, a FastAPI health surface and a minimal Next.js connectivity page.

## Windows quick start

Use PowerShell from `D:\NeuroGraph-RAG` with Node 24 LTS, Python 3.12, pnpm 11.25.0, uv 0.13.10 and Docker Desktop running Linux containers. [Tool setup and troubleshooting](docs/architecture/development_setup.md)

```powershell
Set-Location D:\NeuroGraph-RAG
if (!(Test-Path .env)) { Copy-Item .env.example .env }
.\scripts\start-infrastructure.ps1
uv sync --project apps/api --locked --python 3.12
pnpm install --frozen-lockfile
```

Run the API and web commands in separate PowerShell terminals at the repository root.

```powershell
uv run --project apps/api --locked uvicorn app.main:app --app-dir apps/api --host 127.0.0.1 --port 8000
```

```powershell
pnpm dev:web
```

Open [the local status page](http://127.0.0.1:3000) and [API health](http://127.0.0.1:8000/api/v1/health). To stop the databases and retain their data, use `docker compose --profile "*" down`.

## Workspace

- `apps/web` and `apps/api` contain the frontend and API.
- `packages/` holds draft shared contracts and the shared UI workspace boundary.
- `infrastructure/` holds database, migration and observability scaffolding. Root Compose starts the backing services.
- `apps/api/tests/` contains isolated API tests. `tests/integration/` exercises a live API and live services.
- [Phase 1 research](docs/research/phase_1_summary.md) and [Phase 2 specification](docs/algorithm/agra_specification.md) record the research decisions.
- [System architecture](docs/architecture/system_architecture.md) · [Health API](docs/api/health_endpoints.md) · [Phase 3 validation](docs/architecture/phase_3_validation.md)

## Phase 4 retrieval

Start the database stack with the Windows quick start above, apply the canonical document migration, and restart the API using the updated lock.

```powershell
uv sync --project apps/api --locked --python 3.12
apps/api/.venv/Scripts/alembic.exe -c apps/api/alembic.ini upgrade head
```

Upload a batch to publish a snapshot. Pass that snapshot revision to sparse, dense or hybrid search. Sparse search uses the core environment. Dense search needs the optional CPU encoder and its model cache.

[Upload and ingestion](docs/architecture/document_ingestion.md) · [Retrieval routes and withdrawal](docs/architecture/retrieval_architecture.md) · [Embedding setup](docs/architecture/embedding_architecture.md) · [Experiment protocol](research/retrieval_experiment_protocol.md) · [Phase 4 validation](docs/architecture/phase_4_validation.md)
# Phase 5 graph construction

Phase 5 adds snapshot-scoped graph construction, source-linked entity mentions and relation evidence, PostgreSQL persistence with retryable Neo4j projection, bounded graph endpoints, and withdrawal deactivation. Apply the new Alembic migration before using graph routes:

```powershell
apps/api/.venv/Scripts/alembic.exe -c apps/api/alembic.ini upgrade head
```

The built-in extractor is a deterministic local rule baseline. Entity type patterns and explicit relation patterns are configurable through `GRAPH_ENTITY_TYPE_PATTERNS` and `GRAPH_RELATION_RULES` in `.env`; no paid model is required. Read the [Phase 5 design](docs/architecture/phase_5_graph_design.md), [graph schema](docs/architecture/graph_schema.md), [provenance](docs/architecture/graph_provenance.md), and [API guide](docs/architecture/graph_api.md). The current validation report is [Phase 5 validation](docs/architecture/phase_5_validation.md).

# Phase 6 source verification

Phase 6 resolves every relation evidence reference against the original extracted text in PostgreSQL and records independent passage results plus relation-level evidence assessments. The deterministic lexical verifier requires an explicit relation cue, records uncertain or unavailable evidence separately, and does not claim calibrated probability or factual truth. Apply the latest Alembic migration before using verification routes. Read the [verification design](docs/architecture/phase_6_verification_design.md), [source resolution](docs/architecture/source_resolution.md), [verification API](docs/architecture/verification_api.md), and [experiment protocol](research/verification_experiment_protocol.md).
