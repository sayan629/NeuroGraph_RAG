# Phase 9.5 — Isolated MuSiQue Staging Integration Test

## Purpose and boundary

This run tested the Phase 9.3 importer against disposable PostgreSQL, Qdrant, and Neo4j services using the verified 20-question smoke cohort only. It did not connect to the running NeuroGraph development services or publish the MuSiQue snapshot. No Groq/paid provider, Phase 6 readiness operation, E6/E7 experiment, or Phase 10 work was run.

The required `docs/architecture/musique_staging_importer_implementation.md` was not present in the workspace. The importer implementation was reviewed directly in source alongside the frozen Phase 9.2 spec, test plan, and Phase 9.4 review. This missing implementation record remains a documentation item before future importer changes or ingestion.

## Isolation inspection and environment

Before startup, Docker showed the existing Compose projects `neurograph-rag` (running), `agentic-ai-calendar` (exited), and `skillforge` (exited). The running NeuroGraph containers were left untouched. The existing host ports 5432, 6333, 7474, and 7687 were not reused; alternate ports 15432, 16333, 17474, and 17687 had no listener at preflight.

The isolated project was `ng-musique95-ba34ad7d7e7c4320bf4564f0f15e57a1`. Compose created a project-scoped network and named volumes. Services bound only to `127.0.0.1`; credentials were randomly generated for this run and were not reused from any project. The credential file was cleared after shutdown.

| Service | Container ID | Image | Runtime version | Host port |
|---|---|---|---|---:|
| PostgreSQL | `4ec0ed95ca8c1ffee6beaa6bef9ba59d5949a106e8c71daaf1d5a4fed69347e1` | `postgres:17-alpine` | PostgreSQL 17.12 | 15432 |
| Qdrant | `23ff5a89ca0ff215f5777f234c6ce0bb1eed4160fd1683ebfe6fa86163bf2dd3` | `qdrant/qdrant:v1.17.0` | 1.17.0 | 16333 |
| Neo4j | `d27652b883f6b6cb30d2c785ae9ead5bd9add873d88e55b11ca3a2a441697770` | `neo4j:5.26-community` | 5.26.34 | 17474 HTTP, 17687 Bolt |

Docker Engine was 29.8.0 with Compose v5.5.1. All service images were already local and Compose used `--pull never`. The isolated Compose manifest, container metadata, service logs, and machine-readable results are preserved under `reports/phase_9_5_isolated/`.

## Input validation and embedding

The test used `data/benchmarks/musique/v1.0/` and the verified raw development file. The source SHA-256 was `15fa63794d18a94ce12411aca6e2327e65b6e83b0b1490efab3f1962e48abf3b`. The deterministic plan produced exactly 391 unique paragraphs, 400 paragraph occurrences, and 436 chunks for cohort `musique-ans-v1-0-dev-smoke20`.

The configured embedding was `sentence-transformers/all-MiniLM-L6-v2`, pinned revision `c9745ed1d9f207416be6d2e6f8de32d1f16199bf`, dimension 384, cosine distance. It ran on CPU. The existing local model cache was incomplete, so the pinned model files were fetched to the Phase 9.5 report cache (91,578,757 bytes); no dataset or package was downloaded/installed. The implementation used ordinary HTTP because the optional `hf_xet` package was absent.

## Executed integration cases

### PostgreSQL and migration 0009

- Upgraded the isolated empty database through Alembic head `0009`.
- Downgraded online to `0008`, confirmed the revision, then upgraded to `0009` again.
- Confirmed primary/foreign-key and status/count checks, unique idempotency key, and unique dataset/version/split/cohort constraint.
- Confirmed evaluation-only fields are absent from the paragraph-map schema.
- Installed a test-only trigger that failed the third paragraph during a two-row batch. The failed batch rolled back; the first two rows remained committed and the failed paragraph had no canonical document row.
- Removed the trigger and retried. Staging resumed to 391 documents, 391 revisions, 391 map rows, and 436 chunks.
- Ran two concurrent same-manifest retries and confirmed both returned the same import ID without duplicate rows.
- Ran a concurrent conflicting-manifest attempt for the same cohort and confirmed it was rejected.
- Rechecked exact stored original text and hashes against the prepared input; all 436 chunk normalized offsets and original source spans mapped to the correct strings.

### Qdrant

- Initialized the collection using the existing collection/payload identity contract.
- Injected an embedding interruption on the second 128-point batch. The first 128 points were present; retry reconciled the existing points and completed 436.
- Verified all deterministic point IDs and payloads, 384-dimensional vectors, cosine collection configuration, label-free payloads, zero points for a different snapshot filter, and no duplicate points after a second indexing pass.
- After explicit cohort withdrawal, the isolated collection contained zero points for the MuSiQue snapshot.

### Neo4j, lifecycle, and withdrawal

- Neo4j began with zero nodes. No MuSiQue support label or annotation was converted to a graph fact; after cohort withdrawal it still had zero nodes.
- Before withdrawal, the import job reached `vectors_ready`, `phase6_status` remained `pending`, and the benchmark snapshot `published_at` remained null. No publish or Phase 6 operation was invoked.
- Explicit test withdrawal set the job to `withdrawn`, marked all 391 documents withdrawn, emitted 391 document-deactivation outbox events, and completed all 391 events in Neo4j. No event remained pending.
- PostgreSQL retained all 391 MuSiQue paragraph mappings, revisions, and 436 chunks after withdrawal. A source-span pointer still matched its original text slice.
- To exercise the application’s historical citation resolver without publishing the benchmark snapshot, a separate synthetic non-MuSiQue document was published in the isolated database and then withdrawn. Active resolution returned no text after withdrawal; `include_withdrawn=True` resolved the exact historical text. The synthetic fixture created no Neo4j nodes. This tests the shared resolver behavior; the unpublished MuSiQue snapshot itself was intentionally not passed through that resolver.

## Results and counts

| Measure | Result |
|---|---:|
| MuSiQue unique paragraphs/documents/revisions | 391 |
| MuSiQue paragraph occurrences | 400 |
| MuSiQue canonical chunks | 436 |
| Qdrant points before withdrawal | 436 |
| Qdrant points after withdrawal | 0 |
| MuSiQue graph facts/nodes | 0 |
| MuSiQue outbox deactivation events | 391 completed, 0 pending |
| MuSiQue snapshot publication | None; `published_at` stayed null |
| Import state before withdrawal | `vectors_ready` |
| Import state after explicit test withdrawal | `withdrawn` |
| Synthetic historical citation fixture | 1 exact citation resolved after withdrawal with `include_withdrawn=True` |

All assertions passed. The machine-readable case list is in `reports/phase_9_5_isolated/integration_results.json`; the post-withdrawal service audit and citation check are in `service_audit.json` and `historical_pointer_audit.json`.

## Resource measurements

- D: free space was 202,243,301,376 bytes before setup and 201,837,264,896 bytes after the run, a decrease of 406,036,480 bytes (about 387 MiB).
- Host memory was 31.28 GiB total with 9.44 GiB available before startup. Docker reported 16,385,232,896 bytes available to its VM.
- Service memory limits were PostgreSQL 512 MiB, Qdrant 768 MiB, and Neo4j 1 GiB (2.25 GiB combined). The highest observed service readings during the run were approximately 44 MiB, 91 MiB, and 661 MiB respectively; this does not include the separately running Python embedding process.
- Measured service data directories before the synthetic citation fixture were PostgreSQL 50.8 MiB, Qdrant 2.7 MiB, and Neo4j 517 MiB. The pinned model cache used about 91.6 MB.
- Docker reported 4.443 GB of existing local images before and after; no images were pulled. Docker volume usage increased from 977.1 MB before to 2.21 GB after, including the retained test volumes.

## Cleanup and retained test state

Only containers labeled with the Phase 9.5 project were stopped. The first default-timeout stop ended PostgreSQL with exit 0, Qdrant with exit 143 after SIGTERM, and Neo4j with exit 137. Neo4j was restarted, the synthetic citation check completed, and a final stop with a 90-second grace period ended PostgreSQL and Neo4j with exit 0. Qdrant remained stopped from the first stop. No OOM kill was reported.

All three disposable named volumes and the isolated project network were retained for audit; nothing was removed and `docker compose down -v` was not run. The running `neurograph-rag` containers remained healthy and unchanged. The retained volumes contain only this Phase 9.5 database, vectors, and Neo4j test state. The MuSiQue test import is withdrawn; the only published snapshot in this isolated database is the explicitly synthetic citation fixture, whose document is also withdrawn.

## Known limits and blockers

- The required implementation document is missing and should be authored before further importer changes or any live ingestion.
- The smoke snapshot was not published, as required. Its historical source rows and exact span data were retained, but application citation resolution for that unpublished snapshot is correctly unavailable. A separate synthetic published fixture verified post-withdrawal resolver behavior.
- No annotation package was supplied. No annotation-readiness assessment, graph-fact import, Phase 6 readiness operation, E6/E7 experiment, or live benchmark ingestion was performed.
- These results authorize only the next controlled annotation-readiness step. They do not authorize live cohort ingestion.
