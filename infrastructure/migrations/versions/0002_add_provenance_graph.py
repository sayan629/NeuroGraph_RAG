"""add provenance graph persistence and projection outbox

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "graph_build_jobs",
        sa.Column("job_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("build_key", sa.String(64), nullable=False),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("graph_schema_version", sa.String(32), nullable=False),
        sa.Column("extractor_name", sa.String(128), nullable=False),
        sa.Column("extractor_version", sa.String(64), nullable=False),
        sa.Column("extractor_config", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("total_chunks", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("completed_chunks", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column(
            "failed_chunks",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.Column(
            "chunk_errors",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="[]",
            nullable=False,
        ),
        sa.Column("error_summary", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "status IN ('queued','running','partial','failed','succeeded')",
            name=op.f("ck_graph_build_jobs_status"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_revision"],
            ["corpus_snapshots.snapshot_revision"],
            name=op.f("fk_graph_build_jobs_snapshot_revision_corpus_snapshots"),
        ),
        sa.PrimaryKeyConstraint("job_id", name=op.f("pk_graph_build_jobs")),
        sa.UniqueConstraint("build_key", name=op.f("uq_graph_build_jobs_build_key")),
    )
    op.create_table(
        "graph_entities",
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("corpus_id", sa.String(128), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("canonical_name", sa.String(512), nullable=False),
        sa.Column("normalized_name", sa.String(512), nullable=False),
        sa.Column("entity_type", sa.String(64), nullable=False),
        sa.Column("description", sa.Text()),
        sa.Column("aliases", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("extraction_confidence", sa.Float()),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["snapshot_revision"],
            ["corpus_snapshots.snapshot_revision"],
            name=op.f("fk_graph_entities_snapshot_revision_corpus_snapshots"),
        ),
        sa.PrimaryKeyConstraint("entity_id", name=op.f("pk_graph_entities")),
        sa.UniqueConstraint(
            "entity_id", "snapshot_revision", name=op.f("uq_graph_entities_entity_id")
        ),
        sa.UniqueConstraint(
            "snapshot_revision",
            "normalized_name",
            "entity_type",
            name=op.f("uq_graph_entities_snapshot_revision"),
        ),
    )
    op.create_table(
        "graph_relation_assertions",
        sa.Column("assertion_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("subject_entity_id", sa.Uuid(), nullable=False),
        sa.Column("predicate", sa.String(128), nullable=False),
        sa.Column("object_entity_id", sa.Uuid(), nullable=False),
        sa.Column("relation_type", sa.String(64), nullable=False),
        sa.Column("qualifiers", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("extraction_confidence", sa.Float()),
        sa.Column("extractor_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["snapshot_revision"],
            ["corpus_snapshots.snapshot_revision"],
            name=op.f("fk_graph_relation_assertions_snapshot_revision_corpus_snapshots"),
        ),
        sa.ForeignKeyConstraint(
            ["subject_entity_id", "snapshot_revision"],
            ["graph_entities.entity_id", "graph_entities.snapshot_revision"],
            name=op.f("fk_graph_relation_assertions_subject_entity_id_graph_entities"),
        ),
        sa.ForeignKeyConstraint(
            ["object_entity_id", "snapshot_revision"],
            ["graph_entities.entity_id", "graph_entities.snapshot_revision"],
            name=op.f("fk_graph_relation_assertions_object_entity_id_graph_entities"),
        ),
        sa.PrimaryKeyConstraint("assertion_id", name=op.f("pk_graph_relation_assertions")),
        sa.UniqueConstraint(
            "assertion_id",
            "snapshot_revision",
            name=op.f("uq_graph_relation_assertions_assertion_id"),
        ),
    )
    op.create_table(
        "graph_entity_mentions",
        sa.Column("mention_id", sa.Uuid(), nullable=False),
        sa.Column("entity_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_id", sa.Uuid(), nullable=False),
        sa.Column("source_span_id", sa.Uuid(), nullable=False),
        sa.Column("start_char", sa.BigInteger(), nullable=False),
        sa.Column("end_char", sa.BigInteger(), nullable=False),
        sa.Column("original_start_offset", sa.BigInteger(), nullable=False),
        sa.Column("original_end_offset", sa.BigInteger(), nullable=False),
        sa.Column("exact_text", sa.Text(), nullable=False),
        sa.Column("extraction_confidence", sa.Float()),
        sa.Column("extractor_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "start_char >= 0 AND end_char > start_char",
            name=op.f("ck_graph_entity_mentions_normalized_interval"),
        ),
        sa.CheckConstraint(
            "original_start_offset >= 0 AND original_end_offset > original_start_offset",
            name=op.f("ck_graph_entity_mentions_original_interval"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_revision", "document_id", "chunk_id"],
            [
                "document_chunks.snapshot_revision",
                "document_chunks.document_id",
                "document_chunks.chunk_id",
            ],
            name=op.f("fk_graph_entity_mentions_snapshot_revision_document_chunks"),
        ),
        sa.ForeignKeyConstraint(
            ["entity_id", "snapshot_revision"],
            ["graph_entities.entity_id", "graph_entities.snapshot_revision"],
            name=op.f("fk_graph_entity_mentions_entity_id_graph_entities"),
        ),
        sa.PrimaryKeyConstraint("mention_id", name=op.f("pk_graph_entity_mentions")),
        sa.UniqueConstraint(
            "snapshot_revision",
            "document_id",
            "chunk_id",
            "start_char",
            "end_char",
            "entity_id",
            name=op.f("uq_graph_entity_mentions_snapshot_revision"),
        ),
    )
    op.create_table(
        "graph_projection_outbox",
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_key", sa.String(256), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(32), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("attempts", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("last_error", sa.String(128)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["snapshot_revision"],
            ["corpus_snapshots.snapshot_revision"],
            name=op.f("fk_graph_projection_outbox_snapshot_revision_corpus_snapshots"),
        ),
        sa.PrimaryKeyConstraint("event_id", name=op.f("pk_graph_projection_outbox")),
        sa.UniqueConstraint("event_key", name=op.f("uq_graph_projection_outbox_event_key")),
    )
    op.create_table(
        "graph_relation_evidence",
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("assertion_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_id", sa.Uuid(), nullable=False),
        sa.Column("source_span_id", sa.Uuid(), nullable=False),
        sa.Column("start_char", sa.BigInteger(), nullable=False),
        sa.Column("end_char", sa.BigInteger(), nullable=False),
        sa.Column("original_start_offset", sa.BigInteger(), nullable=False),
        sa.Column("original_end_offset", sa.BigInteger(), nullable=False),
        sa.Column("exact_text", sa.Text(), nullable=False),
        sa.Column("extraction_confidence", sa.Float()),
        sa.Column("extractor_metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "start_char >= 0 AND end_char > start_char",
            name=op.f("ck_graph_relation_evidence_normalized_interval"),
        ),
        sa.CheckConstraint(
            "original_start_offset >= 0 AND original_end_offset > original_start_offset",
            name=op.f("ck_graph_relation_evidence_original_interval"),
        ),
        sa.ForeignKeyConstraint(
            ["assertion_id", "snapshot_revision"],
            [
                "graph_relation_assertions.assertion_id",
                "graph_relation_assertions.snapshot_revision",
            ],
            name=op.f("fk_graph_relation_evidence_assertion_id_graph_relation_assertions"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_revision", "document_id", "chunk_id"],
            [
                "document_chunks.snapshot_revision",
                "document_chunks.document_id",
                "document_chunks.chunk_id",
            ],
            name=op.f("fk_graph_relation_evidence_snapshot_revision_document_chunks"),
        ),
        sa.PrimaryKeyConstraint("evidence_id", name=op.f("pk_graph_relation_evidence")),
        sa.UniqueConstraint(
            "assertion_id",
            "snapshot_revision",
            "document_id",
            "chunk_id",
            "start_char",
            "end_char",
            name=op.f("uq_graph_relation_evidence_assertion_id"),
        ),
    )
    op.create_index(
        "ix_graph_entity_mentions_source",
        "graph_entity_mentions",
        ["snapshot_revision", "document_id", "chunk_id"],
    )
    op.create_index(
        "ix_graph_entities_name_type", "graph_entities", ["normalized_name", "entity_type"]
    )
    op.create_index(
        "ix_graph_relation_assertions_predicate",
        "graph_relation_assertions",
        ["snapshot_revision", "predicate"],
    )
    op.create_index(
        "ix_graph_relation_evidence_source",
        "graph_relation_evidence",
        ["snapshot_revision", "document_id", "chunk_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_graph_relation_evidence_source", table_name="graph_relation_evidence")
    op.drop_index("ix_graph_relation_assertions_predicate", table_name="graph_relation_assertions")
    op.drop_index("ix_graph_entities_name_type", table_name="graph_entities")
    op.drop_index("ix_graph_entity_mentions_source", table_name="graph_entity_mentions")
    op.drop_table("graph_relation_evidence")
    op.drop_table("graph_projection_outbox")
    op.drop_table("graph_entity_mentions")
    op.drop_table("graph_relation_assertions")
    op.drop_table("graph_entities")
    op.drop_table("graph_build_jobs")
