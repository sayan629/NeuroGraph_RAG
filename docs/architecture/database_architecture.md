# Database architecture

| Service | Intended ownership | Phase 3 readiness check |
|---|---|---|
| PostgreSQL | Document metadata, users, experiment registrations and execution records | SQLAlchemy pooled connection and `SELECT 1` using configured credentials |
| Qdrant | Passage embeddings and stable passage metadata | Container `/readyz` plus authenticated collection-list request from API |
| Neo4j | Entities, relations and provenance pointers to source passages | Authenticated Bolt driver connectivity, container Cypher shell probe |
| Redis | Cache, job infrastructure and temporary execution state | Authenticated `PING` |

The Alembic environment resolves its URL from the same settings as the API. Its revision directory and SQLAlchemy metadata are empty pending a reviewed data model. The Qdrant collection placeholder has no name, metric or embedding size assigned. Confirm the encoder and requirements before provisioning. Stable source identity combines document ID, chunk ID and snapshot revision, with offsets when available. Graph and vector indexes should remain traceable to the same corpus snapshot. [Phase 2 provenance model](../../research/provenance_verification_model.md)
