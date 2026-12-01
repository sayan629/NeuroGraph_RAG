# Graph build pipeline

```text
published snapshot
  -> canonical active chunks from PostgreSQL
  -> deterministic entity candidate extraction
  -> exact name/type resolution
  -> configured explicit relation extraction
  -> normalized and original span validation
  -> PostgreSQL graph records and outbox in one transaction per chunk
  -> idempotent Neo4j projection
  -> job status
```

Build identity combines the snapshot, graph schema version, and extractor configuration digest. Repeating a successful build returns the same job. Repeating a partial or failed build reprocesses chunks idempotently. Chunk errors are recorded by chunk ID and exception class. A build succeeds only when every active canonical chunk completed and all its Neo4j projection events are acknowledged.

PostgreSQL and Neo4j do not share an atomic transaction. Each chunk's graph rows and outbox events commit together in PostgreSQL. Neo4j applies outbox records using parameterized Cypher and stable IDs. Failed projections retain their attempt count and error class for retry. Database unavailability does not turn partial work into a successful build.

Document withdrawal retains historical PostgreSQL provenance and graph rows. The existing PostgreSQL tombstone makes graph query endpoints exclude all evidence for that document immediately. The same transaction queues Neo4j deactivation events; the existing document-delete route retries them and returns 202 while vector or graph cleanup remains pending. New snapshots use distinct graph entity IDs and never replace older snapshot records.

Batch construction is exposed by `GraphBuildService.build_many`; build status is persisted per snapshot job. Retry a job by posting the same snapshot build request. The graph projection outbox can also be retried when another graph build or document withdrawal invokes synchronization.
