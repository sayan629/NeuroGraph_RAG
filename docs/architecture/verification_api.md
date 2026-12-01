# Verification API

The API is under `/api/v1/verification`. PostgreSQL is required; Neo4j and vector search are not. Requests use Pydantic v2 typed contracts, UUID identities, canonical source references, bounded batch/page sizes, and generic backend errors. The service currently exposes only `deterministic-lexical` version `1`; its scores are uncalibrated (the baseline emits none).

## Routes

| Method and path | Purpose |
|---|---|
| `POST /api/v1/verification/evidence` | Verify one graph evidence passage against its assertion. |
| `POST /api/v1/verification/relations/{relation_id}` | Verify every stored passage for an assertion and return its aggregate assessment. Optional `Idempotency-Key` header. Configured maximum is 1,000 passages; over-limit assertions are rejected without a partial assessment. |
| `POST /api/v1/verification/batch` | Verify up to the configured maximum (default 50, hard maximum 100) evidence requests independently. Partial item errors do not erase successful results. |
| `GET /api/v1/verification/{verification_id}` | Read one immutable individual result. |
| `GET /api/v1/verification/relations/{relation_id}?limit=50&offset=0` | Read latest aggregate and paginated individual verification history. |
| `GET /api/v1/verification/health` | Report verifier and PostgreSQL availability. |
| `GET /api/v1/verification/config` | Report method/config versions and request limits, without secrets. |

## Evidence request

The direct evidence request must include the graph assertion ID and the selected Phase 5 evidence ID plus its canonical source tuple. Offsets are half-open. The optional `expected_exact_text` is only checked against canonical source and is never used as a replacement.

```json
{
  "assertion_id": "<assertion-uuid>",
  "source": {
    "evidence_id": "<graph-evidence-uuid>",
    "snapshot_revision": "<snapshot-uuid>",
    "document_id": "<document-uuid>",
    "chunk_id": "<chunk-uuid>",
    "source_span_id": "<phase-5-span-alias-uuid>",
    "start_char": 12,
    "end_char": 42,
    "original_start_offset": 14,
    "original_end_offset": 44,
    "expected_exact_text": "optional expected source excerpt"
  }
}
```

Responses preserve assertion/document/snapshot/chunk/evidence/span IDs, normalized and original offsets, exact original source text when resolvable, bounded surrounding context, method/model/configuration identity, classification, execution time, latency, and safe error information. The result keeps classification and `support_kind` distinct. A result score is optional and is never presented as a calibrated probability without calibration metadata.

## Errors and retry

- `404`: assertion, evidence, or verification result does not exist.
- `409`: idempotency key was reused with a different request.
- `422`: malformed offsets/inputs, exceeded batch/page limits, or unsupported configuration.
- `503`: PostgreSQL or the selected verifier is unavailable.

Resolvable but invalid or withdrawn source references produce stored `SOURCE_UNAVAILABLE` results with structured error codes. Verifier timeouts/failures produce uncertain retryable results without a fabricated judgment. Retry by submitting a new run; prior results are immutable. A relation request's idempotency key returns its previous run when the request digest matches.

The app currently has no authentication middleware. Existing deployment controls must protect these routes as they protect other API routes.
