# Graph provenance

PostgreSQL remains authoritative for corpus snapshots, revisions, chunks, withdrawal state, graph assertions, mentions, and relation evidence. Neo4j contains only a derived projection. A graph result is eligible for release only when its source pointer resolves through `DocumentStore.resolve_span` and its original offsets reproduce the persisted exact excerpt.

## Canonical pointer and span alias

The canonical pointer is the Phase 4 tuple:

```text
(snapshot_revision, document_id, chunk_id, start_char, end_char)
```

`start_char` and `end_char` are half-open Unicode code-point offsets into the normalized chunk. Phase 5 `source_span_id` is a UUIDv5 alias derived from that full tuple using the existing `stable_id` convention. It is not an independent source key and does not replace PostgreSQL resolution.

Each mention and relation evidence record also stores `original_start_offset`, `original_end_offset`, and the exact substring from the original extracted text. These offsets use the concatenated extractor output coordinate system already recorded by Phase 4. They are not file byte offsets or PDF glyph coordinates. The Phase 4 grapheme map converts normalized code-point positions into the smallest covering original grapheme interval.

Before a mention is persisted, the builder checks the chunk-local normalized span and maps it through the canonical revision's original text. Before a relation is persisted, the configured relation rule must match both extracted mentions and retain a supporting sentence or clause from the same chunk. Returned graph evidence is resolved again against PostgreSQL and excluded when its source record is missing, withdrawn, outside the published snapshot, or inconsistent with the saved original excerpt.

The tuple follows [document and source-span provenance](document_provenance_model.md); interpretation and claim-level support remain separate Phase 2 verification work.
