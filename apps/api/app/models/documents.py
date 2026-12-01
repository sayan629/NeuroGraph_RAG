from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    Uuid,
    false,
)
from sqlalchemy.dialects.postgresql import JSONB

metadata = MetaData(
    naming_convention={
        "ix": "ix_%(table_name)s_%(column_0_name)s",
        "uq": "uq_%(table_name)s_%(column_0_name)s",
        "ck": "ck_%(table_name)s_%(constraint_name)s",
        "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
        "pk": "pk_%(table_name)s",
    }
)
snapshots = Table(
    "corpus_snapshots",
    metadata,
    Column("snapshot_revision", Uuid, primary_key=True),
    Column("corpus_id", String(128), nullable=False),
    Column("manifest_sha256", String(64), nullable=False),
    Column("normalization_version", String(32), nullable=False),
    Column("chunking_profile", JSONB, nullable=False),
    Column("published_at", DateTime(timezone=True), nullable=True),
    UniqueConstraint("snapshot_revision", "corpus_id"),
)
documents = Table(
    "documents",
    metadata,
    Column("document_id", Uuid, primary_key=True),
    Column("corpus_id", String(128), nullable=False),
    Column("source_key", String(255), nullable=False),
    Column("withdrawn_at", DateTime(timezone=True)),
    UniqueConstraint("corpus_id", "source_key"),
    UniqueConstraint("document_id", "corpus_id"),
)
revisions = Table(
    "document_revisions",
    metadata,
    Column("snapshot_revision", Uuid, primary_key=True),
    Column("document_id", Uuid, primary_key=True),
    Column("corpus_id", String(128), nullable=False),
    Column("title", String(255), nullable=False),
    Column("media_type", String(32), nullable=False),
    Column("source_group", Uuid, nullable=False),
    Column("source_locator", Text),
    Column("text_sha256", String(64), nullable=False),
    Column("original_sha256", String(64), nullable=False),
    Column("original_file", LargeBinary, nullable=False),
    Column("original_text", Text, nullable=False),
    Column("normalized_text", Text, nullable=False),
    ForeignKeyConstraint(
        ["snapshot_revision", "corpus_id"],
        ["corpus_snapshots.snapshot_revision", "corpus_snapshots.corpus_id"],
    ),
    ForeignKeyConstraint(
        ["document_id", "corpus_id"], ["documents.document_id", "documents.corpus_id"]
    ),
)
chunks = Table(
    "document_chunks",
    metadata,
    Column("snapshot_revision", Uuid, primary_key=True),
    Column("document_id", Uuid, primary_key=True),
    Column("chunk_id", Uuid, primary_key=True),
    Column("chunk_index", BigInteger, nullable=False),
    Column("text", Text, nullable=False),
    Column("text_sha256", String(64), nullable=False),
    Column("codepoint_length", BigInteger, nullable=False),
    Column("document_start", BigInteger, nullable=False),
    Column("document_end", BigInteger, nullable=False),
    Column("sources", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["snapshot_revision", "document_id"],
        ["document_revisions.snapshot_revision", "document_revisions.document_id"],
    ),
    UniqueConstraint("snapshot_revision", "document_id", "chunk_index"),
    CheckConstraint("chunk_index >= 0", name="ordinal"),
    CheckConstraint(
        "document_start >= 0 AND document_end > document_start "
        "AND document_end - document_start = codepoint_length "
        "AND char_length(text) = codepoint_length",
        name="interval",
    ),
)
vector_jobs = Table(
    "vector_projection_cleanup",
    metadata,
    Column("document_id", Uuid, ForeignKey("documents.document_id"), primary_key=True),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

# Additive Phase 5 records. Source-bearing rows retain the canonical composite
# chunk key so graph data can never redefine document provenance.
graph_build_jobs = Table(
    "graph_build_jobs",
    metadata,
    Column("job_id", Uuid, primary_key=True),
    Column(
        "snapshot_revision", Uuid, ForeignKey("corpus_snapshots.snapshot_revision"), nullable=False
    ),
    Column("build_key", String(64), nullable=False, unique=True),
    Column("status", String(24), nullable=False),
    Column("graph_schema_version", String(32), nullable=False),
    Column("extractor_name", String(128), nullable=False),
    Column("extractor_version", String(64), nullable=False),
    Column("extractor_config", JSONB, nullable=False),
    Column("total_chunks", BigInteger, nullable=False, server_default="0"),
    Column("completed_chunks", BigInteger, nullable=False, server_default="0"),
    Column("failed_chunks", JSONB, nullable=False, server_default="[]"),
    Column("chunk_errors", JSONB, nullable=False, server_default="[]"),
    Column("error_summary", Text),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    CheckConstraint("status IN ('queued','running','partial','failed','succeeded')", name="status"),
)
graph_entities = Table(
    "graph_entities",
    metadata,
    Column("entity_id", Uuid, primary_key=True),
    Column("corpus_id", String(128), nullable=False),
    Column(
        "snapshot_revision", Uuid, ForeignKey("corpus_snapshots.snapshot_revision"), nullable=False
    ),
    Column("canonical_name", String(512), nullable=False),
    Column("normalized_name", String(512), nullable=False),
    Column("entity_type", String(64), nullable=False),
    Column("description", Text),
    Column("aliases", JSONB, nullable=False),
    Column("extraction_confidence", Float),
    Column("metadata", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint("entity_id", "snapshot_revision"),
    UniqueConstraint("snapshot_revision", "normalized_name", "entity_type"),
)
graph_entity_mentions = Table(
    "graph_entity_mentions",
    metadata,
    Column("mention_id", Uuid, primary_key=True),
    Column("entity_id", Uuid, nullable=False),
    Column("snapshot_revision", Uuid, nullable=False),
    Column("document_id", Uuid, nullable=False),
    Column("chunk_id", Uuid, nullable=False),
    Column("source_span_id", Uuid, nullable=False),
    Column("start_char", BigInteger, nullable=False),
    Column("end_char", BigInteger, nullable=False),
    Column("original_start_offset", BigInteger, nullable=False),
    Column("original_end_offset", BigInteger, nullable=False),
    Column("exact_text", Text, nullable=False),
    Column("extraction_confidence", Float),
    Column("extractor_metadata", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["snapshot_revision", "document_id", "chunk_id"],
        [
            "document_chunks.snapshot_revision",
            "document_chunks.document_id",
            "document_chunks.chunk_id",
        ],
    ),
    ForeignKeyConstraint(
        ["entity_id", "snapshot_revision"],
        ["graph_entities.entity_id", "graph_entities.snapshot_revision"],
    ),
    UniqueConstraint(
        "snapshot_revision", "document_id", "chunk_id", "start_char", "end_char", "entity_id"
    ),
    CheckConstraint("start_char >= 0 AND end_char > start_char", name="normalized_interval"),
    CheckConstraint(
        "original_start_offset >= 0 AND original_end_offset > original_start_offset",
        name="original_interval",
    ),
)
graph_relation_assertions = Table(
    "graph_relation_assertions",
    metadata,
    Column("assertion_id", Uuid, primary_key=True),
    Column(
        "snapshot_revision", Uuid, ForeignKey("corpus_snapshots.snapshot_revision"), nullable=False
    ),
    Column("subject_entity_id", Uuid, nullable=False),
    Column("predicate", String(128), nullable=False),
    Column("object_entity_id", Uuid, nullable=False),
    Column("relation_type", String(64), nullable=False),
    Column("qualifiers", JSONB, nullable=False),
    Column("extraction_confidence", Float),
    Column("extractor_metadata", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["subject_entity_id", "snapshot_revision"],
        ["graph_entities.entity_id", "graph_entities.snapshot_revision"],
    ),
    ForeignKeyConstraint(
        ["object_entity_id", "snapshot_revision"],
        ["graph_entities.entity_id", "graph_entities.snapshot_revision"],
    ),
    UniqueConstraint("assertion_id", "snapshot_revision"),
)
graph_relation_evidence = Table(
    "graph_relation_evidence",
    metadata,
    Column("evidence_id", Uuid, primary_key=True),
    Column("assertion_id", Uuid, nullable=False),
    Column("snapshot_revision", Uuid, nullable=False),
    Column("document_id", Uuid, nullable=False),
    Column("chunk_id", Uuid, nullable=False),
    Column("source_span_id", Uuid, nullable=False),
    Column("start_char", BigInteger, nullable=False),
    Column("end_char", BigInteger, nullable=False),
    Column("original_start_offset", BigInteger, nullable=False),
    Column("original_end_offset", BigInteger, nullable=False),
    Column("exact_text", Text, nullable=False),
    Column("extraction_confidence", Float),
    Column("extractor_metadata", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["snapshot_revision", "document_id", "chunk_id"],
        [
            "document_chunks.snapshot_revision",
            "document_chunks.document_id",
            "document_chunks.chunk_id",
        ],
    ),
    ForeignKeyConstraint(
        ["assertion_id", "snapshot_revision"],
        ["graph_relation_assertions.assertion_id", "graph_relation_assertions.snapshot_revision"],
    ),
    UniqueConstraint(
        "assertion_id", "snapshot_revision", "document_id", "chunk_id", "start_char", "end_char"
    ),
    CheckConstraint("start_char >= 0 AND end_char > start_char", name="normalized_interval"),
    CheckConstraint(
        "original_start_offset >= 0 AND original_end_offset > original_start_offset",
        name="original_interval",
    ),
)
graph_projection_outbox = Table(
    "graph_projection_outbox",
    metadata,
    Column("event_id", Uuid, primary_key=True),
    Column("event_key", String(256), nullable=False, unique=True),
    Column(
        "snapshot_revision", Uuid, ForeignKey("corpus_snapshots.snapshot_revision"), nullable=False
    ),
    Column("event_type", String(32), nullable=False),
    Column("payload", JSONB, nullable=False),
    Column("attempts", BigInteger, nullable=False, server_default="0"),
    Column("last_error", String(128)),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("completed_at", DateTime(timezone=True)),
)
verification_runs = Table(
    "verification_runs",
    metadata,
    Column("run_id", Uuid, primary_key=True),
    Column("batch_id", Uuid),
    Column("assertion_id", Uuid, nullable=False),
    Column("snapshot_revision", Uuid, nullable=False),
    Column("idempotency_key", String(128), unique=True),
    Column("request_digest", String(64), nullable=False),
    Column("scope", String(16), nullable=False),
    Column("status", String(16), nullable=False),
    Column("verifier_name", String(128), nullable=False),
    Column("verifier_version", String(64), nullable=False),
    Column("model_name", String(256)),
    Column("model_version", String(128)),
    Column("configuration_version", String(64), nullable=False),
    Column("configuration_digest", String(64), nullable=False),
    Column("configuration", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("started_at", DateTime(timezone=True)),
    Column("completed_at", DateTime(timezone=True)),
    Column("error_code", String(128)),
    Column("error_message", String(1000)),
    ForeignKeyConstraint(
        ["assertion_id", "snapshot_revision"],
        ["graph_relation_assertions.assertion_id", "graph_relation_assertions.snapshot_revision"],
    ),
    CheckConstraint("scope IN ('evidence','relation')", name="scope"),
    CheckConstraint(
        "status IN ('accepted','running','completed','partial','failed')", name="status"
    ),
)
verification_run_events = Table(
    "verification_run_events",
    metadata,
    Column("event_id", Uuid, primary_key=True),
    Column("run_id", Uuid, ForeignKey("verification_runs.run_id"), nullable=False),
    Column("event_type", String(24), nullable=False),
    Column("payload", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)
verification_results = Table(
    "verification_results",
    metadata,
    Column("verification_id", Uuid, primary_key=True),
    Column("run_id", Uuid, ForeignKey("verification_runs.run_id"), nullable=False),
    Column("assertion_id", Uuid, nullable=False),
    Column("evidence_id", Uuid, ForeignKey("graph_relation_evidence.evidence_id"), nullable=False),
    Column("snapshot_revision", Uuid, nullable=False),
    Column("document_id", Uuid, nullable=False),
    Column("chunk_id", Uuid, nullable=False),
    Column("source_span_id", Uuid, nullable=False),
    Column("start_char", BigInteger, nullable=False),
    Column("end_char", BigInteger, nullable=False),
    Column("original_start_offset", BigInteger, nullable=False),
    Column("original_end_offset", BigInteger, nullable=False),
    Column("exact_source_text", Text),
    Column("surrounding_context", Text),
    Column("source_status", String(16), nullable=False),
    Column("subject", String(512), nullable=False),
    Column("predicate", String(128), nullable=False),
    Column("object_name", String(512), nullable=False),
    Column("classification", String(24), nullable=False),
    Column("support_kind", String(32), nullable=False),
    Column("explanation", String(2000), nullable=False),
    Column("method_name", String(128), nullable=False),
    Column("method_version", String(64), nullable=False),
    Column("model_name", String(256)),
    Column("model_version", String(128)),
    Column("configuration_version", String(64), nullable=False),
    Column("configuration_digest", String(64), nullable=False),
    Column("score", Float),
    Column("score_is_calibrated", Boolean, nullable=False, server_default=false()),
    Column("executed_at", DateTime(timezone=True), nullable=False),
    Column("latency_ms", BigInteger, nullable=False),
    Column("retryable", Boolean, nullable=False, server_default=false()),
    Column("error_code", String(128)),
    Column("error_message", String(1000)),
    ForeignKeyConstraint(
        ["assertion_id", "snapshot_revision"],
        ["graph_relation_assertions.assertion_id", "graph_relation_assertions.snapshot_revision"],
    ),
    ForeignKeyConstraint(
        ["snapshot_revision", "document_id", "chunk_id"],
        [
            "document_chunks.snapshot_revision",
            "document_chunks.document_id",
            "document_chunks.chunk_id",
        ],
    ),
    UniqueConstraint("run_id", "evidence_id"),
    CheckConstraint("start_char >= 0 AND end_char > start_char", name="normalized_interval"),
    CheckConstraint(
        "original_start_offset >= 0 AND original_end_offset > original_start_offset",
        name="original_interval",
    ),
    CheckConstraint(
        "classification IN ('SUPPORTED','CONTRADICTED','INSUFFICIENT','UNCERTAIN',"
        "'SOURCE_UNAVAILABLE')",
        name="classification",
    ),
    CheckConstraint("source_status IN ('active','withdrawn','unavailable')", name="source_status"),
)
relation_verification_assessments = Table(
    "relation_verification_assessments",
    metadata,
    Column("assessment_id", Uuid, primary_key=True),
    Column("run_id", Uuid, ForeignKey("verification_runs.run_id"), nullable=False, unique=True),
    Column("assertion_id", Uuid, nullable=False),
    Column("snapshot_revision", Uuid, nullable=False),
    Column("classification", String(24), nullable=False),
    Column("verification_ids", JSONB, nullable=False),
    Column("assessment", JSONB, nullable=False),
    Column("component_features", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["assertion_id", "snapshot_revision"],
        ["graph_relation_assertions.assertion_id", "graph_relation_assertions.snapshot_revision"],
    ),
    CheckConstraint(
        "classification IN ('SUPPORTED','CONTRADICTED','INSUFFICIENT','UNCERTAIN',"
        "'SOURCE_UNAVAILABLE','MIXED')",
        name="classification",
    ),
)
Index(
    "ix_verification_results_assertion_time",
    verification_results.c.assertion_id,
    verification_results.c.executed_at,
)
Index(
    "ix_verification_results_source",
    verification_results.c.snapshot_revision,
    verification_results.c.document_id,
    verification_results.c.chunk_id,
)
Index(
    "ix_graph_entity_mentions_source",
    graph_entity_mentions.c.snapshot_revision,
    graph_entity_mentions.c.document_id,
    graph_entity_mentions.c.chunk_id,
)
Index("ix_graph_entities_name_type", graph_entities.c.normalized_name, graph_entities.c.entity_type)
Index(
    "ix_graph_relation_assertions_predicate",
    graph_relation_assertions.c.snapshot_revision,
    graph_relation_assertions.c.predicate,
)
Index(
    "ix_graph_relation_evidence_source",
    graph_relation_evidence.c.snapshot_revision,
    graph_relation_evidence.c.document_id,
    graph_relation_evidence.c.chunk_id,
)
agra_runs = Table(
    "agra_runs",
    metadata,
    Column("run_id", Uuid, primary_key=True),
    Column("query_id", Uuid),
    Column(
        "snapshot_revision", Uuid, ForeignKey("corpus_snapshots.snapshot_revision"), nullable=False
    ),
    Column("mode", String(40), nullable=False),
    Column("status", String(16), nullable=False),
    Column("decision", String(16), nullable=False),
    Column("policy_version", String(64), nullable=False),
    Column("configuration_version", String(64), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("elapsed_ms", BigInteger, nullable=False),
    Column("resource_use", JSONB, nullable=False),
    Column("request_data", JSONB, nullable=False),
    Column("trace_data", JSONB, nullable=False),
    # Phase 8 persistence bridge. Older Phase 7 rows remain valid with NULL.
    Column("answer_handoff", JSONB),
    CheckConstraint(
        "mode IN ('without_source_verification','with_source_verification')", name="mode"
    ),
    CheckConstraint("status IN ('completed','partial','failed')", name="status"),
    CheckConstraint("decision IN ('ANSWER','ABSTAIN')", name="decision"),
)
Index("ix_agra_runs_created", agra_runs.c.created_at, agra_runs.c.run_id)
Index("ix_agra_runs_snapshot", agra_runs.c.snapshot_revision, agra_runs.c.created_at)

generated_answers = Table(
    "generated_answers",
    metadata,
    Column("answer_id", Uuid, primary_key=True),
    Column("idempotency_key", String(64), unique=True),
    Column("agra_run_id", Uuid, ForeignKey("agra_runs.run_id"), nullable=False),
    Column(
        "snapshot_revision", Uuid, ForeignKey("corpus_snapshots.snapshot_revision"), nullable=False
    ),
    Column("outcome", String(32), nullable=False),
    Column("query", Text, nullable=False),
    Column("answer_text", Text),
    Column("response_data", JSONB, nullable=False),
    Column("generation_metadata", JSONB),
    Column("verifier_metadata", JSONB, nullable=False),
    Column("grounding_assessment", JSONB, nullable=False),
    Column("citation_assessment", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint("agra_run_id", "answer_id"),
    CheckConstraint(
        "outcome IN ('ANSWER_RELEASED','ABSTAINED','GENERATION_FAILED',"
        "'VERIFICATION_FAILED','INVALID_HANDOFF')",
        name="outcome",
    ),
)
Index("ix_generated_answers_created", generated_answers.c.created_at, generated_answers.c.answer_id)
Index("ix_generated_answers_run", generated_answers.c.agra_run_id, generated_answers.c.created_at)

answer_claims = Table(
    "answer_claims",
    metadata,
    Column("claim_id", Uuid, primary_key=True),
    Column("answer_id", Uuid, ForeignKey("generated_answers.answer_id"), nullable=False),
    Column("claim_key", String(64), nullable=False),
    Column("claim_data", JSONB, nullable=False),
    UniqueConstraint("answer_id", "claim_key", name="uq_answer_claims_answer_id"),
    UniqueConstraint("answer_id", "claim_id", name="uq_answer_claims_answer_claim"),
)
answer_evidence = Table(
    "answer_evidence",
    metadata,
    Column("record_id", Uuid, primary_key=True),
    Column("evidence_id", Uuid, nullable=False),
    Column("answer_id", Uuid, ForeignKey("generated_answers.answer_id"), nullable=False),
    Column("snapshot_revision", Uuid, nullable=False),
    Column("document_id", Uuid, nullable=False),
    Column("chunk_id", Uuid, nullable=False),
    Column("source_span_id", Uuid, nullable=False),
    Column("start_char", BigInteger, nullable=False),
    Column("end_char", BigInteger, nullable=False),
    Column("original_start_offset", BigInteger, nullable=False),
    Column("original_end_offset", BigInteger, nullable=False),
    Column("graph_evidence_id", Uuid, ForeignKey("graph_relation_evidence.evidence_id")),
    Column("assertion_id", Uuid),
    Column("source_group", Uuid),
    Column("eligibility", String(32), nullable=False),
    Column("evidence_data", JSONB, nullable=False),
    ForeignKeyConstraint(
        ["snapshot_revision", "document_id", "chunk_id"],
        [
            "document_chunks.snapshot_revision",
            "document_chunks.document_id",
            "document_chunks.chunk_id",
        ],
    ),
    UniqueConstraint("answer_id", "evidence_id"),
)
answer_claim_evidence = Table(
    "answer_claim_evidence",
    metadata,
    Column("answer_id", Uuid, ForeignKey("generated_answers.answer_id"), primary_key=True),
    Column("claim_id", Uuid, ForeignKey("answer_claims.claim_id"), primary_key=True),
    Column("evidence_id", Uuid, primary_key=True),
    ForeignKeyConstraint(
        ["answer_id", "claim_id"], ["answer_claims.answer_id", "answer_claims.claim_id"]
    ),
    ForeignKeyConstraint(
        ["answer_id", "evidence_id"], ["answer_evidence.answer_id", "answer_evidence.evidence_id"]
    ),
)
answer_citations = Table(
    "answer_citations",
    metadata,
    Column("citation_id", Uuid, primary_key=True),
    Column("answer_id", Uuid, ForeignKey("generated_answers.answer_id"), nullable=False),
    Column("claim_id", Uuid, ForeignKey("answer_claims.claim_id"), nullable=False),
    Column("evidence_id", Uuid, nullable=False),
    Column("citation_data", JSONB, nullable=False),
    ForeignKeyConstraint(
        ["answer_id", "claim_id"], ["answer_claims.answer_id", "answer_claims.claim_id"]
    ),
    ForeignKeyConstraint(
        ["answer_id", "evidence_id"], ["answer_evidence.answer_id", "answer_evidence.evidence_id"]
    ),
)
answer_claim_verifications = Table(
    "answer_claim_verifications",
    metadata,
    Column("verification_id", Uuid, primary_key=True),
    Column("answer_id", Uuid, ForeignKey("generated_answers.answer_id"), nullable=False),
    Column("claim_id", Uuid, ForeignKey("answer_claims.claim_id"), nullable=False),
    Column("evidence_id", Uuid, nullable=False),
    Column("result_data", JSONB, nullable=False),
    Column("executed_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["answer_id", "claim_id"], ["answer_claims.answer_id", "answer_claims.claim_id"]
    ),
    ForeignKeyConstraint(
        ["answer_id", "evidence_id"], ["answer_evidence.answer_id", "answer_evidence.evidence_id"]
    ),
)
answer_trace_events = Table(
    "answer_trace_events",
    metadata,
    Column("event_id", Uuid, primary_key=True),
    Column("answer_id", Uuid, ForeignKey("generated_answers.answer_id"), nullable=False),
    Column("sequence", BigInteger, nullable=False),
    Column("event_type", String(64), nullable=False),
    Column("status", String(32), nullable=False),
    Column("details", JSONB, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint("answer_id", "sequence"),
)
