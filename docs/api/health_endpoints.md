# Health endpoints

```mermaid
sequenceDiagram
    participant W as Next.js browser client
    participant A as FastAPI
    participant S as Database service
    W->>A: GET /api/v1/health
    A-->>W: 200 API liveness
    Note over A,S: A separate readiness request selects one dependency
    W->>A: GET /api/v1/health/{service}
    A->>S: Minimal authenticated connectivity probe
    S-->>A: Success or failure
    A-->>W: 200 or 503 with bounded status fields
```

Readiness calls in the diagram describe the API surface. The Phase 3 page calls API liveness only.

| GET path | Service field | Check |
|---|---|---|
| `/health` | `api` | Liveness |
| `/health/database` | `database` | PostgreSQL `SELECT 1` |
| `/health/vector-db` | `vector-db` | Qdrant collection-list API |
| `/health/graph-db` | `graph-db` | Neo4j Bolt connectivity |
| `/health/cache` | `cache` | Redis `PING` |

Prefix any path with `/api/v1` to use its versioned equivalent. A successful probe returns HTTP 200 with `status: ok` and the service field. Dependency failure returns HTTP 503 with `status: unavailable` and reason `not_configured` or `connection_failed`.

```powershell
$base = 'http://127.0.0.1:8000/api/v1/health'
Invoke-RestMethod $base
'database','vector-db','graph-db','cache' | ForEach-Object { Invoke-RestMethod "$base/$_" }
```
