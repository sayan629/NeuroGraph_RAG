# Retrieval architecture

```mermaid
flowchart LR
    API[Versioned API] --> S[Retrieval service]
    S --> P[(Canonical PostgreSQL)]
    S --> B[BM25S]
    S --> E[CPU encoder]
    E --> Q[(Qdrant projection)]
    B --> F[RRF]
    Q --> F
    P --> R[Canonical hit payload]
    F --> R
```

A search request selects a published snapshot, query and top_k. Dense search can apply a cosine score threshold. Each hit includes normalized text, original source fragments, a normalized citation pointer, retrieval scores, and rank. PostgreSQL supplies the response text. Qdrant payloads are checked against canonical identity and digest. All retrieval routes require PostgreSQL. The service does not require Neo4j or Redis to perform retrieval.

| Method | Path |
|---|---|
| Upload batch | POST /api/v1/documents/upload |
| List documents | GET /api/v1/documents |
| Read revision summary | GET /api/v1/documents/{document_id}?snapshot_revision=... |
| Withdraw document | DELETE /api/v1/documents/{document_id} |
| Search | POST /api/v1/retrieval/dense, /sparse, or /hybrid |
| Effective settings | GET /api/v1/retrieval/config |

```powershell
$base = 'http://127.0.0.1:8000/api/v1'
$body = @{ query = 'search terms'; snapshot_revision = $snapshot; top_k = 10 } | ConvertTo-Json
Invoke-RestMethod "$base/retrieval/sparse" -Method Post -ContentType 'application/json' -Body $body
```

Invalid options receive 422, unknown snapshots 404 and unavailable dense retrieval 503. Hybrid search returns `dense_unavailable` when it can serve sparse results after a known dense failure. Compare strict experiment arms only with empty warning lists. Responses carry `X-Request-ID` for log correlation.

Withdrawal commits the PostgreSQL tombstone and a durable cleanup record together. It makes all versions of the logical document ineligible for future search while retaining archived text. Qdrant points are then removed from Phase 4 encoder collections. If Qdrant is unavailable or another projection update holds the advisory lock, the API returns 202. Retry the same DELETE after the dependency recovers. A successful cleanup returns 204. Retrying a completed request is safe. Inspect `vector_projection_cleanup` in PostgreSQL for pending IDs. The advisory lock serializes projection writes and cleanup. Dense requests can be retried after contention.

Run `apps/api/.venv/Scripts/alembic.exe -c apps/api/alembic.ini upgrade head` before using retrieval routes. For 503, check API dependency readiness and model cache availability. The core-only API image supports ingestion and sparse search. Run the host API with the embedding extra for dense functionality. [Development setup](development_setup.md) · [Provenance](provenance_model.md)

## Example environment overrides

```dotenv
RETRIEVAL_MAX_FILE_BYTES=5000000
RETRIEVAL_MAX_BATCH_BYTES=10000000
RETRIEVAL_MAX_TOP_K=50
RETRIEVAL_CHUNKING__MODE=structural
RETRIEVAL_CHUNKING__SIZE=800
RETRIEVAL_CHUNKING__OVERLAP=120
RETRIEVAL_CHUNKING__MINIMUM=160
RETRIEVAL_CHUNKING__MAXIMUM=1000
RETRIEVAL_BM25_K1=1.2
RETRIEVAL_BM25_B=0.75
RETRIEVAL_CANDIDATE_DEPTH=30
RETRIEVAL_RRF_K=60
```

Set overrides in the root `.env` or the API process environment. Restart the API after changing configuration. Build a new snapshot after changing the chunking profile.
