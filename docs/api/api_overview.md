# API overview

The FastAPI development server exposes OpenAPI at `/openapi.json` and Swagger at `/docs`. The stable health namespace is `/api/v1/health`. Its unversioned equivalent is provided for infrastructure probes.

Browser CORS allows configured origins. The sample permits `http://localhost:3000` and `http://127.0.0.1:3000`. The API lifespan opens managed client objects and closes them on shutdown. Health services connect lazily on request, so liveness is independent of database readiness. Unhandled application errors return a generic HTTP 500 body. Probe responses omit connection details and credentials. [Health endpoints](health_endpoints.md)
