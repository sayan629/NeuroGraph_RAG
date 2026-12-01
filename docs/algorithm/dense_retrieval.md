# Dense retrieval

`QdrantDenseRetriever` implements the `DenseRetriever` interface. An active PostgreSQL chunk list is projected to an encoder-specific Qdrant collection. Collection metadata and vector configuration must match exactly. Stable embedding point IDs and payload checks skip already indexed matching chunks. Missing or mismatched records are upserted in batches using wait-for-completion semantics.

Exact cosine query results are filtered by snapshot and eligible point IDs. The result payload is checked against the canonical chunk before an API hit is built. The default threshold is unset. Invalid input shapes or unavailable dependency calls are distinguished from an empty result. An empty active snapshot does not trigger encoder loading. If the collection is missing, the next nonempty request rebuilds the expected projection. Fixed snapshot size limits bound the first request's work. [Embedding architecture](../architecture/embedding_architecture.md)
