"""add immutable evidence verification history

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "verification_runs",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("batch_id", sa.Uuid(), nullable=True),
        sa.Column("assertion_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=True),
        sa.Column("request_digest", sa.String(length=64), nullable=False),
        sa.Column("scope", sa.String(length=16), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("verifier_name", sa.String(length=128), nullable=False),
        sa.Column("verifier_version", sa.String(length=64), nullable=False),
        sa.Column("model_name", sa.String(length=256), nullable=True),
        sa.Column("model_version", sa.String(length=128), nullable=True),
        sa.Column("configuration_version", sa.String(length=64), nullable=False),
        sa.Column("configuration_digest", sa.String(length=64), nullable=False),
        sa.Column("configuration", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_code", sa.String(length=128), nullable=True),
        sa.Column("error_message", sa.String(length=1000), nullable=True),
        sa.CheckConstraint(
            "scope IN ('evidence','relation')", name=op.f("ck_verification_runs_scope")
        ),
        sa.CheckConstraint(
            "status IN ('accepted','running','completed','partial','failed')",
            name=op.f("ck_verification_runs_status"),
        ),
        sa.ForeignKeyConstraint(
            ["assertion_id", "snapshot_revision"],
            [
                "graph_relation_assertions.assertion_id",
                "graph_relation_assertions.snapshot_revision",
            ],
            name=op.f("fk_verification_runs_assertion_id_graph_relation_assertions"),
        ),
        sa.PrimaryKeyConstraint("run_id", name=op.f("pk_verification_runs")),
        sa.UniqueConstraint("idempotency_key", name=op.f("uq_verification_runs_idempotency_key")),
    )
    op.create_table(
        "verification_run_events",
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.String(length=24), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["verification_runs.run_id"],
            name=op.f("fk_verification_run_events_run_id_verification_runs"),
        ),
        sa.PrimaryKeyConstraint("event_id", name=op.f("pk_verification_run_events")),
    )
    op.create_table(
        "verification_results",
        sa.Column("verification_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("assertion_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_id", sa.Uuid(), nullable=False),
        sa.Column("source_span_id", sa.Uuid(), nullable=False),
        sa.Column("start_char", sa.BigInteger(), nullable=False),
        sa.Column("end_char", sa.BigInteger(), nullable=False),
        sa.Column("original_start_offset", sa.BigInteger(), nullable=False),
        sa.Column("original_end_offset", sa.BigInteger(), nullable=False),
        sa.Column("exact_source_text", sa.Text(), nullable=True),
        sa.Column("source_status", sa.String(length=16), nullable=False),
        sa.Column("subject", sa.String(length=512), nullable=False),
        sa.Column("predicate", sa.String(length=128), nullable=False),
        sa.Column("object_name", sa.String(length=512), nullable=False),
        sa.Column("classification", sa.String(length=24), nullable=False),
        sa.Column("support_kind", sa.String(length=32), nullable=False),
        sa.Column("explanation", sa.String(length=2000), nullable=False),
        sa.Column("method_name", sa.String(length=128), nullable=False),
        sa.Column("method_version", sa.String(length=64), nullable=False),
        sa.Column("model_name", sa.String(length=256), nullable=True),
        sa.Column("model_version", sa.String(length=128), nullable=True),
        sa.Column("configuration_version", sa.String(length=64), nullable=False),
        sa.Column("configuration_digest", sa.String(length=64), nullable=False),
        sa.Column("score", sa.Float(), nullable=True),
        sa.Column("score_is_calibrated", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("latency_ms", sa.BigInteger(), nullable=False),
        sa.Column("retryable", sa.Boolean(), server_default=sa.false(), nullable=False),
        sa.Column("error_code", sa.String(length=128), nullable=True),
        sa.Column("error_message", sa.String(length=1000), nullable=True),
        sa.CheckConstraint(
            "start_char >= 0 AND end_char > start_char",
            name=op.f("ck_verification_results_normalized_interval"),
        ),
        sa.CheckConstraint(
            "original_start_offset >= 0 AND original_end_offset > original_start_offset",
            name=op.f("ck_verification_results_original_interval"),
        ),
        sa.CheckConstraint(
            "classification IN ('SUPPORTED','CONTRADICTED','INSUFFICIENT','UNCERTAIN',"
            "'SOURCE_UNAVAILABLE')",
            name=op.f("ck_verification_results_classification"),
        ),
        sa.CheckConstraint(
            "source_status IN ('active','withdrawn','unavailable')",
            name=op.f("ck_verification_results_source_status"),
        ),
        sa.ForeignKeyConstraint(
            ["assertion_id", "snapshot_revision"],
            [
                "graph_relation_assertions.assertion_id",
                "graph_relation_assertions.snapshot_revision",
            ],
            name=op.f("fk_verification_results_assertion_id_graph_relation_assertions"),
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["graph_relation_evidence.evidence_id"],
            name=op.f("fk_verification_results_evidence_id_graph_relation_evidence"),
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["verification_runs.run_id"],
            name=op.f("fk_verification_results_run_id_verification_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_revision", "document_id", "chunk_id"],
            [
                "document_chunks.snapshot_revision",
                "document_chunks.document_id",
                "document_chunks.chunk_id",
            ],
            name=op.f("fk_verification_results_snapshot_revision_document_chunks"),
        ),
        sa.PrimaryKeyConstraint("verification_id", name=op.f("pk_verification_results")),
        sa.UniqueConstraint("run_id", "evidence_id", name=op.f("uq_verification_results_run_id")),
    )
    op.create_table(
        "relation_verification_assessments",
        sa.Column("assessment_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("assertion_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("classification", sa.String(length=24), nullable=False),
        sa.Column("verification_ids", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("assessment", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("component_features", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "classification IN ('SUPPORTED','CONTRADICTED','INSUFFICIENT','UNCERTAIN',"
            "'SOURCE_UNAVAILABLE','MIXED')",
            name=op.f("ck_relation_verification_assessments_classification"),
        ),
        sa.ForeignKeyConstraint(
            ["assertion_id", "snapshot_revision"],
            [
                "graph_relation_assertions.assertion_id",
                "graph_relation_assertions.snapshot_revision",
            ],
            name=op.f(
                "fk_relation_verification_assessments_assertion_id_graph_relation_assertions"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["run_id"],
            ["verification_runs.run_id"],
            name=op.f("fk_relation_verification_assessments_run_id_verification_runs"),
        ),
        sa.PrimaryKeyConstraint("assessment_id", name=op.f("pk_relation_verification_assessments")),
        sa.UniqueConstraint("run_id", name=op.f("uq_relation_verification_assessments_run_id")),
    )
    op.create_index(
        "ix_verification_results_assertion_time",
        "verification_results",
        ["assertion_id", "executed_at"],
    )
    op.create_index(
        "ix_verification_results_source",
        "verification_results",
        ["snapshot_revision", "document_id", "chunk_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_verification_results_source", table_name="verification_results")
    op.drop_index("ix_verification_results_assertion_time", table_name="verification_results")
    op.drop_table("relation_verification_assessments")
    op.drop_table("verification_results")
    op.drop_table("verification_run_events")
    op.drop_table("verification_runs")
