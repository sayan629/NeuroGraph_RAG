# Infrastructure architecture

```mermaid
flowchart LR
    B[PowerShell or browser] --> W[Host web app]
    W --> A[Host API or optional container API]
    A --> P[(PostgreSQL)]
    A --> V[(Qdrant)]
    A --> N[(Neo4j)]
    A --> R[(Redis)]
    E[Future experiment client] -. tracking profile .-> M[MLflow]
    M --> S[(SQLite and artifact volume)]
```

Compose publishes ports only on 127.0.0.1. PostgreSQL, Qdrant, Neo4j and Redis have separate named volumes, readiness probes, bounded memory, and an unless-stopped restart policy. The optional container API waits for all four checks before startup. The normal host API can start independently and report each dependency's readiness. Optional MLflow uses a single local SQLite store with local artifact files on its own volume.

The API emits machine-readable lifecycle and probe-failure logs with a service identifier and exception type. Compose manages service output. Record dataset and corpus revisions, scorer/model versions, environment, seed and budget in versioned experiment configurations. Use the ignored results directory for generated benchmark records. Docker Desktop stores its Linux volumes and image layers in its own disk image. Configure the Docker Desktop disk image location on D: if local policy requires container storage there as well. [Windows setup](development_setup.md)
