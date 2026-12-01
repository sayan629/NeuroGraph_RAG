# Canonical source resolution

Phase 6 resolves source evidence through PostgreSQL. The canonical pointer remains the Phase 4 tuple:

```text
(snapshot_revision, document_id, chunk_id, start_char, end_char)
```

`start_char` and `end_char` are half-open Unicode code-point offsets relative to normalized chunk text. `source_span_id` is checked as the deterministic UUIDv5 alias for the complete tuple; it is never used as a lookup key. A graph `evidence_id` identifies which Phase 5 assertion-evidence row is being checked, and the resolver confirms that row matches the supplied assertion and tuple.

The resolver joins the graph evidence row to the relation assertion and then resolves the tuple through the published snapshot, document revision, document, and chunk. It checks chunk length and digest, the chunk slice in the immutable normalized document, the original-to-normalized mapping, alias identity, and exact agreement with Phase 5 original offsets and excerpt. It recomputes the grapheme-aware map with Phase 4 `mapped_normalization`; it does not rely on Neo4j, request text, or an evidence excerpt as source authority.

For normalized absolute interval `[document_start + start_char, document_start + end_char)`, the Phase 4 mapping returns the smallest covering original grapheme interval. These original offsets are half-open code-point offsets into the stored concatenated extracted text. They are not source-file byte offsets, PDF glyph offsets, or UTF-16 code units. Exact citation text is sliced from `document_revisions.original_text`; normalized text is never substituted into `exact_source_text`.

The resolver returns structured errors and never adjusts incorrect offsets:

| Code | Meaning |
|---|---|
| `evidence_not_found` | Evidence ID is missing. |
| `evidence_reference_mismatch` | Assertion, snapshot, document, chunk, span alias, or offsets disagree with the selected evidence row. |
| `source_span_alias_mismatch` | The alias does not match the canonical tuple. |
| `canonical_source_missing` | The canonical revision or chunk cannot be resolved. |
| `snapshot_unpublished` | The snapshot has not been published. |
| `canonical_chunk_invalid` | Chunk digest, code-point length, or interval bounds are invalid. |
| `canonical_chunk_mismatch` | Chunk text differs from its immutable normalized document slice. |
| `source_normalization_invalid` / `source_normalization_mismatch` | Original text cannot reproduce the stored normalized revision. |
| `source_excerpt_mismatch` | Stored or requested original offsets/text do not match the authoritative original slice. |

Published, non-withdrawn records resolve with status `active`. A withdrawn document remains historically resolvable with status `withdrawn`; its exact text is retained in the audit result, but it receives `SOURCE_UNAVAILABLE` and cannot add active support. Unpublished, missing, cross-document, and cross-snapshot references fail closed. Empty intervals are rejected by the typed contract. Punctuation, whitespace, CRLF, emoji, and composed/decomposed Unicode remain covered by the same offset rules.

When resolved, the service also returns a bounded surrounding context window from the same original extracted text. It includes the exact span and up to the configured number of normalized code points on each side, mapped back to original source text. The deterministic baseline currently ignores that context; it is recorded to make future context-aware verifiers reproducible.

See the [Phase 4 provenance model](document_provenance_model.md), [Phase 5 graph provenance](graph_provenance.md), and [Phase 6 design](phase_6_verification_design.md).
