# Phase 5 graph design

## Audit scope

This design follows the existing Phase 1 research files, Phase 2 mathematical and provenance contracts, Phase 3 infrastructure and validation records, and Phase 4 implementation and validation. The current API is FastAPI with Pydantic v2, SQLAlchemy Core and Alembic. PostgreSQL is the canonical store; Qdrant is a derived vector projection. Neo4j and the Neo4j Python driver are already configured and included in Compose, but the current API uses Neo4j only for readiness checks. No graph models, tables, routes, or build service exist yet. The workspace has no Git metadata.

Phase 1 frames graph retrieval as bounded, source-linked evidence and identifies extraction error and graph-to-source disagreement as research risks. Phase 2 treats extraction confidence separately from evidence support and defines source pointers over snapshot-normalized text. Phase 3 establishes the Neo4j service, credentials, and lifecycle-managed connection. Phase 4 implements the canonical snapshot, revision, chunk, and source mapping described below. Phase 1–4 records are inputs to this design and are not modified by it.

## Existing canonical keys and fields

PostgreSQL currently defines:

| Record | Canonical key | Existing fields used by graph construction |
|---|---|---|
| Corpus snapshot | `snapshot_revision` (UUID) | `corpus_id`, `manifest_sha256`, `normalization_version`, `chunking_profile`, `published_at` |
| Logical document | `document_id` (UUID) | `corpus_id`, `source_key`, `withdrawn_at` |
| Document revision | `(snapshot_revision, document_id)` | `source_group`, `original_text`, `normalized_text`, digests, title and media type |
| Chunk | `(snapshot_revision, document_id, chunk_id)` | normalized `text`, `text_sha256`, code-point length, `document_start`, `document_end`, ordered `chunk_index`, `sources` |
| Normalized source pointer | `(snapshot_revision, document_id, chunk_id, start_char, end_char)` | offsets are half-open Unicode code-point offsets relative to normalized chunk text |

IDs are UUIDs. Existing `stable_id` uses UUIDv5. `DocumentStore.active_chunks(snapshot)` returns only published-snapshot chunks whose logical documents are not withdrawn. `DocumentStore.resolve_span` checks the complete source key, published state, interval bounds, and withdrawal eligibility; historical lookup requires an explicit `include_withdrawn=True`. `OriginalSource` retains the extracted source excerpt and its half-open code-point interval in the concatenated extracted text. Its current `source_span_id` is a deterministic convenience ID for the full-chunk pointer, not a replacement for the source pointer.

Normalization is LF plus NFC. Chunk and pointer offsets use normalized Python Unicode code points. The grapheme map in chunking relates normalized chunk positions to original extracted-text positions. Extracted-text offsets are not file-byte offsets or PDF glyph positions. A graph mention must carry both coordinate systems when it has a precise subspan. The normalized pointer remains the key used for canonical resolution.

## Contract decisions

The requested Phase 5 `source_span_id` is a deterministic alias generated with the existing UUIDv5 `stable_id` convention from the complete canonical pointer. For fine-grained spans it is derived from snapshot, document, chunk, and normalized start/end offsets. It is useful for APIs and audit records, but every lookup and validation still uses the full pointer tuple. No source-span table or new canonical ID is introduced.

Entity mentions and relation evidence store normalized pointer offsets, the derived span alias, original extracted-text offsets, and the exact original excerpt. Both representations are validated against the canonical chunk and its saved source mapping before persistence. This preserves the Phase 2 normalized evidence coordinate and the Phase 5 original-text requirement.

This reconciles the Phase 5 request with Phase 4’s statement that source-span identity is the compound pointer. It does not change any existing document, chunk, retrieval, or citation contract and is not a blocking schema conflict.

## Proposed graph schema

PostgreSQL remains authoritative for graph build status, entity/relation assertions, mention/evidence records, resolution decisions, and projection synchronization. Additive tables are planned in a new Alembic revision:

| Table | Purpose and identity |
|---|---|
| `graph_build_jobs` | UUID job, snapshot, deterministic build key, status, schema/extractor versions, timestamps, counters, failure summary; unique idempotency key per snapshot and extraction configuration |
| `graph_entities` | Stable UUID, corpus and snapshot scope, canonical/normalized name, type, optional description, aliases, extraction metadata, timestamps; unique normalized name/type in the selected resolution scope |
| `graph_entity_mentions` | Stable mention ID and entity ID plus full canonical chunk key, normalized pointer offsets, derived span ID, original offsets/text, confidence and extractor metadata; unique over mention identity |
| `graph_relation_assertions` | Stable assertion ID, snapshot-scoped subject/object entity IDs, predicate, relation type, qualifiers (including polarity/time/scope when extracted), confidence, metadata; assertions remain distinct when direction or qualifiers differ |
| `graph_relation_evidence` | Stable evidence ID and assertion ID plus full canonical chunk key, normalized pointer offsets, derived span ID, original offsets/text, confidence and extractor metadata; unique evidence identity permits multiple passages per assertion |
| `graph_projection_outbox` | Retryable Neo4j projection/deactivation work with stable event key, payload version, attempts, last error class and completion time |

All source-bearing rows have composite foreign keys to `document_chunks(snapshot_revision, document_id, chunk_id)`. The database also references graph jobs and graph entities with foreign keys. Entity types and predicates are validated configurable strings, not closed enums. JSON metadata contains versioned extractor/configuration data, never source document bodies.

Neo4j is a projection:

```text
(:Entity {entity_id, corpus_id, snapshot_revision, canonical_name,
          normalized_name, entity_type, active})
(:DocumentSnapshot {snapshot_revision, corpus_id, active})
(:Chunk {snapshot_revision, document_id, chunk_id, active})
(:Entity)-[:HAS_MENTION]->(:EntityMention)-[:IN_CHUNK]->(:Chunk)
(:Entity)-[:IN_SNAPSHOT]->(:DocumentSnapshot)
(:Entity)-[:SUBJECT_OF]->(:RelationAssertion)-[:OBJECT]->(:Entity)
(:RelationAssertion)-[:IN_SNAPSHOT]->(:DocumentSnapshot)
(:RelationAssertion)-[:SUPPORTED_BY]->(:RelationEvidence)-[:IN_CHUNK]->(:Chunk)
(:RelationEvidence {evidence_id, assertion_id, snapshot_revision, document_id,
                    chunk_id, source_span_id, start_char, end_char,
                    original_start_offset, original_end_offset,
                    exact_text, confidence, active})
```

The projection uses an explicit `RelationAssertion` node so direction and qualifiers remain explicit. Each entity mention has a stable `EntityMention` node, and each supporting passage has a separate `RelationEvidence` node. Multiple evidence records never overwrite one another. Evidence nodes carry only references and bounded excerpts needed for graph responses; PostgreSQL resolves and validates canonical source text before evidence is returned. No full document or chunk body is copied.

Uniqueness constraints are planned for entity ID, snapshot ID, chunk composite identity, mention ID, assertion ID, evidence ID, and outbox event key. Indexes cover snapshot/activity, entity normalized name/type, entity type, assertion predicate, and evidence source keys. Constraints and indexes are versioned with the graph schema. Neo4j transactions use parameterized Cypher and `MERGE` keyed by stable IDs.

## Resolution and extraction strategy

Extraction consumes only chunks loaded from a published snapshot through the canonical document store. An `EntityExtractor` protocol returns exact chunk-local normalized offsets, surface text, configurable type, optional description/aliases, extractor identity/version/configuration, and an optional score. The initial implementation will be a deterministic, configurable rule-based baseline with no remote service or paid credential. The baseline reports only spans recognized by its configured patterns; it does not claim general-purpose NER coverage. Confidence is optional unless an extractor has a documented score. Rule matches are not treated as factual validation.

Entity resolution is a separate deterministic service. It normalizes with Unicode NFC, whitespace collapse, and casefolding while preserving extracted canonical spelling. The initial resolver merges exact normalized-name and entity-type matches within the same corpus snapshot, records the method and scope with each mention, and does not use fuzzy similarity. Cross-snapshot identity is not inferred. This baseline has no homonym disambiguator, so same-name same-type homonyms in one snapshot can merge and should be reviewed before high-stakes use. Aliases are evidence-bearing surface forms and do not create implicit fuzzy merges.

A separate `RelationExtractor` accepts validated entity mentions and chunk text. The initial implementation recognizes only configured predicate patterns that include explicit lexical relation cues and ordered subject/object captures. Mere co-occurrence produces no relation. The complete sentence or matched clause is retained as evidence and must contain both linked mentions. Predicates, relation types, qualifiers, and rule configuration are supplied through settings. The baseline may return no relations when no configured rule matches. A rule match is an extraction assertion, not proof of factual correctness. Contradictory assertions are kept as separate evidence-backed records; no Phase 2 verifier is implemented here.

## Build and consistency behavior

The pipeline validates the published snapshot, extracts by canonical chunk, validates each mention/evidence interval and exact text, resolves entities, and writes each chunk's graph records and projection outbox events atomically in PostgreSQL. Build counters are finalized after processing. Build and withdrawal retry paths apply idempotent Neo4j `MERGE` writes in batches and mark each outbox event complete. The graph job is successful only when all required chunks completed and all projection events are acknowledged. Chunk failures and synchronization failures remain visible and retryable; partial work is never labeled successful.

Build idempotency uses snapshot plus extractor identity/version/configuration digest and graph schema version. Job status distinguishes queued/running/partial/failed/succeeded. PostgreSQL and Neo4j are not treated as one transaction. API health reports graph database availability independently. Neo4j unavailability leaves canonical PostgreSQL graph records and pending outbox work available for retry.

On withdrawal, PostgreSQL’s existing `documents.withdrawn_at` remains the authority. Graph reads filter against active canonical document state and published snapshot membership; projection deactivation is queued durably. Historical graph records, mentions, assertions, and source references remain in PostgreSQL and Neo4j with inactive status. A new snapshot gets distinct scoped graph records and never overwrites older evidence. Graph traversal has a hard maximum depth and result limit; all returned evidence is re-resolved through PostgreSQL before release.

## API boundary and scope

Versioned endpoints use `/api/v1/graph/...`, existing response conventions, bounded pagination, typed request/response schemas, and generic dependency errors. Reads resolve source evidence through PostgreSQL. Graph construction does not implement adaptive expansion, verifier policy, claim support judgments, answer generation, or AGRA stopping decisions.

## Validation plan

Unit coverage will exercise contract validation, Unicode and offsets, normalization, deterministic resolution, exact-pattern relation extraction, contradictory evidence retention, idempotency, and failures. Docker-backed integration coverage will exercise PostgreSQL migration and persistence, Neo4j constraints and projection, traversal, source resolution, withdrawal, retry after partial failure, and duplicate jobs. Reports will state actual test commands and results; no graph quality or scientific effectiveness claim will be inferred from implementation tests.

The source keys in this design follow [document provenance](document_provenance_model.md), and retrieval eligibility follows [retrieval architecture](retrieval_architecture.md). The research scope is described in [Phase 1](../research/phase_1_summary.md), [Phase 2 provenance](../../research/provenance_verification_model.md), and [AGRA specification](../algorithm/agra_specification.md).
