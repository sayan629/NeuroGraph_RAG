# Document and source-span provenance model

## Canonical records

PostgreSQL owns corpus snapshot identity, document revisions and immutable chunk text. Neo4j stores graph relations and source pointers. Qdrant stores embeddings and the corresponding pointer metadata. Redis may cache results using snapshot-qualified keys. The existing snake_case wire fields and opaque string IDs remain the public contract. UUIDs are assigned at storage boundaries and serialized as strings.

| Record | Identity and fields |
|---|---|
| Corpus snapshot | Globally unique `snapshot_revision`, corpus identifier, source manifest SHA-256, normalization version, chunking profile version, and publication state. Publishing freezes the manifest and the canonical records it names. |
| Document | Stable `document_id` belongs to one corpus and maps to a unique source-system key within it. A title or URL change does not reassign identity. |
| Document revision | Key `(snapshot_revision, document_id)`. Stores title, normalized source text, normalized UTF-8 SHA-256 digest, source group, and source locator when available. Preserve the source artifact or its immutable reference and checksum when the release provides it. |
| Document chunk | Key `(snapshot_revision, document_id, chunk_id)`, with a foreign key to the document revision. Store a nonnegative ordinal unique within the revision, normalized text and its SHA-256 digest, code-point length, and half-open document offsets. Text must match the corresponding slice of the normalized document. |
| Source span | Value reference using `(snapshot_revision, document_id, chunk_id, start_char, end_char)`. The offsets are relative to the chunk. The public type needs no separately allocated span ID. A persisted reference uses the full chunk key as its foreign key when stored in PostgreSQL. |

The first normalization profile converts CRLF and CR to LF and applies Unicode NFC. It preserves all other whitespace and keeps casing. Reject invalid Unicode or U+0000 at admission rather than silently changing it. Compute digests on the resulting UTF-8 without a byte-order mark. Raw source offsets are separate coordinates if ever supported. Chunking is performed on the frozen normalized text. Use a new snapshot revision for changes to source membership, source text, source groups, normalization, or chunking. A changed chunk is assigned a new ID. Exact snapshot re-imports must compare the manifest and content hashes and be idempotent. Do not merge conflicting records under an existing snapshot key.

A source group is a snapshot-scoped origin identifier, not a content hash. Group known mirrors or copies together when metadata supports it. When origin is unknown, use a stable document-scoped group and retain the unknown-origin status. Equal content hashes are useful for duplicate detection, but neither matching hashes nor different groups establish source independence.

## Span resolution and release

1. Select the published corpus snapshot and its allowed evidence pool for the request. Reject a pointer outside either before reading text.
2. Resolve by the full pointer key. An existing chunk ID in another document or revision does not satisfy the reference. Missing records fail closed.
3. For explicit offsets, require integer code-point indices with `0 <= start_char < end_char <= chunk_codepoint_length`. For missing offsets, require both values to be null. Resolve the entire chunk only where the frozen track permits whole-passage citations.
4. Slice the normalized canonical text. For example, the span `[1,2)` over `A😀B` resolves to `😀` in both clients. JavaScript must convert code-point boundaries before using a UTF-16 slice.
5. Keep resolution and evidence judgment separate. A valid reference establishes what text was supplied. Claim-level support and contradiction judgments remain versioned outcomes under the Phase 2 verification rules.

The storage boundary enforces composite keys, foreign keys and basic interval checks. Validate slice equality, digests and span upper bounds at ingestion or reference creation, and recheck pointer eligibility when resolving for an answer. A new snapshot must be staged before publication. Derived indexes are keyed by snapshot, written idempotently, and marked usable only after their manifests are reconciled against PostgreSQL. A missing or stale projection can reduce retrieval coverage. It cannot confer positive provenance. Keep immutable snapshots available for recorded citations, and make any later retirement an explicit retention operation.

## Implementation acceptance cases

Verify same-snapshot resolution, cross-document and cross-snapshot rejection, a missing chunk, mixed null offsets, zero-width and out-of-bounds intervals, and whole-chunk policy enabled and disabled. Exercise emoji, decomposed Unicode normalized at ingestion, CRLF, overlapping chunks, exact re-import, conflicting attempted re-import, and a stale Neo4j or Qdrant pointer. Preserve the independent distinction between resolved source text and supported claims.

[Database architecture](database_architecture.md) · [Phase 2 provenance model](../../research/provenance_verification_model.md) · [Phase 4 preflight](phase_4_preflight.md)
