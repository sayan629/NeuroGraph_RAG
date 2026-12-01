# Graph schema

PostgreSQL owns canonical graph records. Neo4j stores a derived graph used for bounded traversal.

## PostgreSQL records

The additive Alembic revision `0002` adds build jobs, snapshot-scoped entities, entity mentions, relation assertions, relation evidence, and a projection outbox. Source-bearing rows reference `document_chunks` with the existing composite key `(snapshot_revision, document_id, chunk_id)`. Mentions and evidence store both normalized chunk offsets and original extracted-text offsets, the exact original excerpt, and a deterministic `source_span_id` alias. The canonical span identity remains `(snapshot_revision, document_id, chunk_id, start_char, end_char)`.

Entity type and predicate values are configurable strings. The starting rule extractor labels generic proper-name candidates `OTHER`; installations can supply explicit type patterns. Relation assertions include qualifiers so direction, polarity, time, and scope can remain distinct. Every assertion must have at least one evidence row before it is returned or projected as usable graph evidence.

## Neo4j projection

Nodes are `Entity`, `DocumentSnapshot`, `Chunk`, `EntityMention`, `RelationAssertion`, and `RelationEvidence`. The graph uses `IN_SNAPSHOT`, `HAS_MENTION`, `IN_CHUNK`, `SUBJECT_OF`, `OBJECT`, and `SUPPORTED_BY` relationships. An assertion node separates a proposition from its evidence records, so new evidence does not overwrite earlier evidence. Conflicting qualifiers produce distinct assertion IDs.

Uniqueness constraints cover entity, snapshot, composite chunk, mention, assertion, and evidence IDs. Indexes cover normalized entity name and type, entity snapshot/activity, predicate, and evidence source key. They are installed idempotently before projection writes. Neo4j 5 Community supports the configured uniqueness constraints and indexes.

Neo4j stores identifiers, extraction metadata, qualifiers, and bounded evidence excerpts. It does not store document bodies. Build and outbox keys are deterministic, and `MERGE` writes make retries safe. See [graph provenance](graph_provenance.md) and [build pipeline](graph_build_pipeline.md).
