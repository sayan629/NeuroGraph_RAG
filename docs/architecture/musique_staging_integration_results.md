# Phase 9.5 — Isolated Integration Results

## Decision

**GO for the next controlled annotation-readiness step.** Live benchmark ingestion is not authorized.

## Outcome

The isolated integration run passed PostgreSQL migration/recovery checks, Qdrant indexing/retry/withdrawal checks, Neo4j outbox compatibility checks, and the `vectors_ready` lifecycle gate for the verified 20-question smoke cohort. Counts matched the prepared manifest: **391 unique paragraphs, 400 occurrences, 436 chunks**. The snapshot remained unpublished and was explicitly withdrawn after the staging assertions.

| Check | Result |
|---|---|
| Migration 0009 upgrade, downgrade to 0008, re-upgrade | Passed on disposable PostgreSQL |
| PostgreSQL constraint/schema checks | Passed |
| PostgreSQL controlled batch rollback and recovery | Passed |
| Duplicate import and concurrent conflict handling | Passed; one import/job and no duplicate canonical rows |
| Exact source text/hash and offsets | Passed; 391 documents/revisions and 436 chunks matched |
| Qdrant payload/dimension/isolation checks | Passed; 384-dimensional vectors, 436 points reconciled |
| Qdrant partial-index failure and retry | Passed; 128 points survived the injected failure, retry reached 436 without duplicates |
| Neo4j isolation | Passed; zero graph nodes/facts; 391 deactivation outbox events completed on withdrawal |
| Staging lifecycle | Passed; MuSiQue import reached `vectors_ready`, stayed unpublished, then was withdrawn |
| Vector cleanup | Passed; zero MuSiQue points after withdrawal |
| Historical citation retention | Passed with a separate synthetic published fixture; exact text remained resolvable with `include_withdrawn=True` |

The test-only synthetic snapshot was not MuSiQue data. The MuSiQue snapshot itself remained unpublished, so the Phase 6 resolver was not run against it.

## Isolation and cleanup

The run used Compose project `ng-musique95-ba34ad7d7e7c4320bf4564f0f15e57a1` and three dedicated containers, project network, and named volumes. The exact container IDs, image tags, versions, ports, and volume names are recorded in [the detailed integration report](musique_staging_integration_test.md). All images were local; no image was pulled.

The Phase 9.5 containers are stopped. Their three named volumes and network were retained for audit. The existing NeuroGraph containers remained running and healthy. No existing Docker volume/container was removed or modified.

Resource measurements: D drive free space decreased by about 387 MiB during the run and remained at about 201.84 GB free. Peak observed service container usage was below the configured 2.25 GiB combined limit. The pinned CPU embedding model cache used about 91.6 MB.

## Remaining items

- `docs/architecture/musique_staging_importer_implementation.md`, required by the Phase 9.5 checklist, is absent. The implementation was reviewed directly; create this record before future importer changes or live ingestion.
- Annotation package creation and review remain outstanding. No support flag was treated as evidence.
- The integration tests did not publish MuSiQue, run Phase 6 readiness, execute E6/E7, call Groq/paid APIs, or start Phase 10.
- Phase 9.5 grants no live import authorization. Keep the smoke cohort isolated and withdrawn pending a separate controlled decision.

Detailed test cases, service identifiers, measured resource values, and preserved artifact locations are in [musique_staging_integration_test.md](musique_staging_integration_test.md).
