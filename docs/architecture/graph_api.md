# Graph API

All endpoints are under `/api/v1/graph`. UUIDs and snake_case fields follow the existing API convention. Lists support bounded `limit` and `offset`; snapshot and document filters scope graph evidence. Responses include source spans and original excerpts for every relation.

| Method | Path | Purpose |
|---|---|---|
| POST | `/graph/build/{snapshot_id}` | Build or retry one published snapshot |
| GET | `/graph/build/{job_id}` | Read build status and failed chunks |
| GET | `/graph/entities` | List active entities, optionally by snapshot/type |
| GET | `/graph/entities/{entity_id}` | Read an entity |
| GET | `/graph/entities/{entity_id}/mentions` | Read source-validated mentions |
| GET | `/graph/relations` | List evidence-backed assertions, optionally by snapshot/document/predicate |
| GET | `/graph/relations/{relation_id}` | Read one assertion and all resolvable evidence |
| GET | `/graph/traverse/{entity_id}` | Bounded graph traversal with configured depth (default 1–3, hard maximum 5) and evidence |
| GET | `/graph/health` | Report Neo4j connectivity without exposing credentials |

Unknown snapshots, jobs, and entities return 404. Graph data operations require PostgreSQL and return 503 when it is unavailable. The health route reports an unavailable graph connection in its response; traversal returns 503 when Neo4j is unavailable, and builds remain partial with retryable projection work. Traversal cannot exceed configured `GRAPH_MAX_TRAVERSAL_DEPTH` or page size. It follows active projection nodes, then re-resolves each returned relation's evidence through PostgreSQL. See [retrieval architecture](retrieval_architecture.md) for the source retrieval API.

PowerShell example:

```powershell
$base = 'http://127.0.0.1:8000/api/v1/graph'
$job = Invoke-RestMethod "$base/build/$snapshot" -Method Post
Invoke-RestMethod "$base/build/$($job.job_id)"
Invoke-RestMethod "$base/entities?snapshot_revision=$snapshot&limit=25&offset=0"
```
