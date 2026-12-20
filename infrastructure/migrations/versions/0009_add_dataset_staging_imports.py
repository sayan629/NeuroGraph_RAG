"""add MuSiQue dataset staging import ledger

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "dataset_import_jobs",
        sa.Column("import_id", sa.Uuid(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=False),
        sa.Column("dataset_name", sa.String(length=64), nullable=False),
        sa.Column("dataset_version", sa.String(length=32), nullable=False),
        sa.Column("split", sa.String(length=16), nullable=False),
        sa.Column("cohort", sa.String(length=128), nullable=False),
        sa.Column("corpus_id", sa.String(length=128), nullable=False),
        sa.Column("source_sha256", sa.String(length=64), nullable=False),
        sa.Column("prepared_manifest_sha256", sa.String(length=64), nullable=False),
        sa.Column("paragraph_manifest_sha256", sa.String(length=64), nullable=False),
        sa.Column("canonical_map_sha256", sa.String(length=64), nullable=False),
        sa.Column("contract_version", sa.String(length=64), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=True),
        sa.Column("status", sa.String(length=40), nullable=False),
        sa.Column("expected_paragraphs", sa.Integer(), nullable=False),
        sa.Column("completed_paragraphs", sa.Integer(), server_default="0", nullable=False),
        sa.Column("expected_chunks", sa.Integer(), nullable=False),
        sa.Column("completed_chunks", sa.Integer(), server_default="0", nullable=False),
        sa.Column("vector_points", sa.Integer(), server_default="0", nullable=False),
        sa.Column("phase6_status", sa.String(length=32), nullable=True),
        sa.Column(
            "audit_data",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default="{}",
            nullable=False,
        ),
        sa.Column("failure_code", sa.String(length=128), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("withdrawn_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('validated','staging','staged','vectors_ready','graph_synced',"
            "'published_pending_verification','ready','failed','quarantined',"
            "'withdrawal_pending','withdrawn')",
            name=op.f("ck_dataset_import_jobs_status"),
        ),
        sa.CheckConstraint(
            "phase6_status IS NULL OR phase6_status IN ('pending','passed','failed')",
            name=op.f("ck_dataset_import_jobs_phase6_status"),
        ),
        sa.CheckConstraint(
            "expected_paragraphs >= 0 AND completed_paragraphs >= 0 "
            "AND expected_chunks >= 0 AND completed_chunks >= 0 AND vector_points >= 0",
            name=op.f("ck_dataset_import_jobs_counts_nonnegative"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_revision"],
            ["corpus_snapshots.snapshot_revision"],
            name=op.f("fk_dataset_import_jobs_snapshot_revision_corpus_snapshots"),
        ),
        sa.PrimaryKeyConstraint("import_id", name=op.f("pk_dataset_import_jobs")),
        sa.UniqueConstraint("idempotency_key", name=op.f("uq_dataset_import_jobs_idempotency_key")),
        sa.UniqueConstraint(
            "dataset_name",
            "dataset_version",
            "split",
            "cohort",
            name="uq_dataset_import_cohort",
        ),
    )
    op.create_table(
        "dataset_paragraph_map",
        sa.Column("import_id", sa.Uuid(), nullable=False),
        sa.Column("source_paragraph_id", sa.String(length=96), nullable=False),
        sa.Column("source_key", sa.String(length=255), nullable=False),
        sa.Column("content_sha256", sa.String(length=64), nullable=False),
        sa.Column("title_sha256", sa.String(length=64), nullable=False),
        sa.Column("title_group_key", sa.String(length=64), nullable=False),
        sa.Column("original_char_length", sa.BigInteger(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("source_group", sa.Uuid(), nullable=False),
        sa.Column("source_group_policy", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "original_char_length > 0",
            name=op.f("ck_dataset_paragraph_map_original_length"),
        ),
        sa.ForeignKeyConstraint(
            ["import_id"],
            ["dataset_import_jobs.import_id"],
            name=op.f("fk_dataset_paragraph_map_import_id_dataset_import_jobs"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_revision", "document_id"],
            ["document_revisions.snapshot_revision", "document_revisions.document_id"],
            name=op.f("fk_dataset_paragraph_map_snapshot_revision_document_revisions"),
        ),
        sa.PrimaryKeyConstraint(
            "import_id", "source_paragraph_id", name=op.f("pk_dataset_paragraph_map")
        ),
        sa.UniqueConstraint(
            "import_id", "document_id", name="uq_dataset_paragraph_map_import_document"
        ),
        sa.UniqueConstraint(
            "import_id", "source_key", name="uq_dataset_paragraph_map_import_source_key"
        ),
    )
    op.create_index(
        "ix_dataset_import_jobs_status_updated",
        "dataset_import_jobs",
        ["status", "updated_at"],
        unique=False,
    )
    op.create_index(
        "ix_dataset_paragraph_map_document",
        "dataset_paragraph_map",
        ["document_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_dataset_paragraph_map_document", table_name="dataset_paragraph_map")
    op.drop_index("ix_dataset_import_jobs_status_updated", table_name="dataset_import_jobs")
    op.drop_table("dataset_paragraph_map")
    op.drop_table("dataset_import_jobs")
