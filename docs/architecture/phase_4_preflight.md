# Phase 4 preflight

Phase 3 is approved. The review covered the existing system and database architecture, Phase 2 provenance and budget contracts, the Python and TypeScript interface drafts, the Alembic environment, and the Qdrant payload placeholder. Existing phase files remain the record of their respective phases.

## Outstanding validation

| Item | Status and completion criterion |
|---|---|
| Browser-rendered connectivity | Pending manual verification. Open the status page with the API running and confirm that the rendered Backend status changes to Connected. The prior page HTTP and API CORS checks passed independently. |
| Git metadata and hosted CI | Pending. Once the project has its intended Git metadata and remote, identify the branch and confirm the checked-in workflow completes on GitHub Actions. |
| Optional MLflow and AI extras | Untested at runtime. Exercise the tracking profile and only the dependency groups needed for the first experiment that uses them. |

These checks are non-blocking for Phase 4.

## Schema conflicts to address in implementation

| Finding | Phase 4 resolution |
|---|---|
| The API and TypeScript drafts expose `snapshot_revision` without a persisted snapshot scope. A document ID alone cannot identify a version. | Make the snapshot revision globally unique and explicitly qualify document revisions and chunks. Preserve the existing three-field public pointer. |
| `SourceSpan` validates offset shape in Python and represents it in TypeScript, but neither verifies that the chunk belongs to its document and snapshot or that the end offset fits the text. JavaScript string indexing uses UTF-16 code units. | Resolve the full key in PostgreSQL and enforce Unicode code-point bounds against frozen text. Convert explicitly for JavaScript rendering. |
| The draft relation and citation types carry pointers, while source group, digest, chunk ordering, and normalization versions have no authoritative storage. | Add these as persistence metadata and keep pointers compact. Resolve metadata server-side. |
| Neo4j and Qdrant lack relational foreign keys to PostgreSQL and can lag the canonical snapshot. | Treat their records as derived and validate their identity against canonical storage before admitting evidence. |
| Phase 3 Alembic uses empty metadata. | Register reviewed SQLAlchemy tables and create an explicit initial migration when schema implementation begins. There is no existing application table to migrate. |

The [document and source-span model](document_provenance_model.md) defines the persistence and resolution contract. Schema changes, migrations, and retrieval behavior are outside this preflight.
