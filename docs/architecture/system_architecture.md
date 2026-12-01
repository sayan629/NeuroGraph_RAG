# System architecture

```mermaid
flowchart TD
    R[NeuroGraph-RAG workspace] --> A[Applications]
    R --> P[Shared packages]
    R --> I[Infrastructure and scripts]
    R --> H[Research and documentation]
    R --> T[Tests and CI]
    A --> W[Next.js web app]
    A --> B[FastAPI application]
    P --> S[TypeScript contracts]
    P --> U[Shared UI workspace boundary]
    T --> L[Live integration suite]
    T --> X[Isolated API suite]
    W --> S
    B --> X
```

The web app owns the page and browser API client. It uses TanStack Query for health state, a Zod response parser, and Tailwind with shadcn/ui configuration and a local card component. React Flow and Recharts are installed foundations for future views.

The API separates settings, lifecycle-managed database clients, health routing and draft schema models. Shared TypeScript and Pydantic foundations name documents, chunks, graph entities and relations, provenance spans, retrieval decisions and experimental records. Offsets are half-open Unicode code-point indices over the frozen normalized passage. JavaScript clients must account for UTF-16 code units when translating offsets to string slices. The schemas are interface proposals with no persistence mapping. Research and benchmark areas retain Phase 1 and 2 source files in place. [AGRA specification](../algorithm/agra_specification.md)
