# Phase 3 validation report

Validated on Windows on 2026-11-30 in `D:\NeuroGraph-RAG`. All 28 existing Phase 1 and Phase 2 files matched their pre-change SHA-256 hashes.

| Check | Result | Evidence |
|---|---|---|
| Node and Python | **PASSED** | Node 24.13.0, pnpm 11.25.0, uv 0.13.10, Python 3.12.14 in the project virtual environment. The Windows launcher separately reports Python 3.12.10. |
| Dependency locks | **PASSED** | Frozen pnpm install, checked uv lock and locked core environment sync. |
| Frontend lint, format, TypeScript and build | **PASSED** | ESLint, Prettier and strict TypeScript succeeded. Next.js built the App Router status page. The production server returned HTTP 200 and the page contained the expected identity. |
| Browser API origin | **PASSED** | A request with the frontend origin received HTTP 200 with the matching CORS header. |
| Browser DOM connectivity status | **BLOCKED** | The execution environment rejected the headless browser launch. Page HTTP and API CORS checks ran independently. |
| Backend startup and checks | **PASSED** | FastAPI lifecycle started on Windows and in Docker. Ruff lint and format, mypy and seven isolated tests passed. The isolated suite uses in-process HTTP, and injects one failure probe. |
| Docker Desktop and Compose | **PASSED** | Started Docker Desktop 4.92.0, verified Linux Engine 29.8.0 and Compose 5.5.1. Compose configuration passed with all profiles enabled. The infrastructure startup script completed. |
| PostgreSQL, Qdrant, Neo4j, Redis | **PASSED** | All four containers reported healthy. Live endpoint checks exercised their actual credentials and connections. |
| API health endpoints | **PASSED** | All five unversioned paths returned HTTP 200 on the host API. Five versioned integration tests passed on the host API and again on the container API. |
| Container API | **PASSED** | Image built and the optional profile reached healthy status on localhost port 8001 during concurrent testing. |
| Alembic | **PASSED** | `alembic current` connected successfully against live PostgreSQL with an empty revision directory. |
| Optional MLflow and AI extras | **NOT TESTED** | MLflow image manifest and profile configuration verified. The MLflow container and optional research dependencies were kept out of the default runtime verification. |
| Git branch and remote GitHub Actions | **BLOCKED** | This workspace has no Git metadata. Workflow checks ran locally. |

## Resolved stack

- Web lock includes Next.js 16.4.6, React 19.3.1, Tailwind 4.3.5, TypeScript 5.9.3, ESLint 9.39.5, TanStack Query 5.108.4, React Flow 12.12.1, Recharts 3.11.3, Lucide 0.548.0 and Zod 4.6.7. The shadcn/ui scaffold uses source components and configuration.
- API lock includes FastAPI 0.165.0, Pydantic 2.14.4, Pydantic Settings 2.16.3, SQLAlchemy 2.0.58, Alembic 1.20.1, Uvicorn 0.55.0, psycopg 3.3.9, HTTPX 0.29.0, Neo4j driver 5.28.8, Redis client 6.4.0, pytest 9.2.0, Ruff 0.17.6 and mypy 1.20.2.
- Tested services were PostgreSQL 17.12, Qdrant 1.17.0, Neo4j 5.26.34 Community and Redis 7.4.12. Compose follows the configured PostgreSQL, Neo4j and Redis tag lines. MLflow has an explicit optional image tag of 3.10.1.
- The frontend lock retains the deprecated ESLint 9 release line used for this scaffold. Review plugin compatibility before a major upgrade. A license grant remains an owner decision. The root license notice records that status.

## Phase 4 preparation

After approval, freeze corpus and snapshot identifiers, decide the document and provenance model, then review the first SQL migration and index schema. Use the Phase 2 trace and budget contracts to define the experimental interfaces before adding retrieval. [Windows setup](development_setup.md) · [Phase 2 specification](../algorithm/agra_specification.md)
