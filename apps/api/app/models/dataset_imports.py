"""Additive persistence contracts for dataset-specific staging imports."""

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    String,
    Table,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB

from app.models.documents import metadata

dataset_import_jobs = Table(
    "dataset_import_jobs",
    metadata,
    Column("import_id", Uuid, primary_key=True),
    Column("idempotency_key", String(64), nullable=False, unique=True),
    Column("dataset_name", String(64), nullable=False),
    Column("dataset_version", String(32), nullable=False),
    Column("split", String(16), nullable=False),
    Column("cohort", String(128), nullable=False),
    Column("corpus_id", String(128), nullable=False),
    Column("source_sha256", String(64), nullable=False),
    Column("prepared_manifest_sha256", String(64), nullable=False),
    Column("paragraph_manifest_sha256", String(64), nullable=False),
    Column("canonical_map_sha256", String(64), nullable=False),
    Column("contract_version", String(64), nullable=False),
    Column("snapshot_revision", Uuid, ForeignKey("corpus_snapshots.snapshot_revision")),
    Column("status", String(40), nullable=False),
    Column("expected_paragraphs", Integer, nullable=False),
    Column("completed_paragraphs", Integer, nullable=False, server_default="0"),
    Column("expected_chunks", Integer, nullable=False),
    Column("completed_chunks", Integer, nullable=False, server_default="0"),
    Column("vector_points", Integer, nullable=False, server_default="0"),
    Column("phase6_status", String(32)),
    Column("audit_data", JSONB, nullable=False, server_default="{}"),
    Column("failure_code", String(128)),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("published_at", DateTime(timezone=True)),
    Column("withdrawn_at", DateTime(timezone=True)),
    CheckConstraint(
        "status IN ('validated','staging','staged','vectors_ready','graph_synced',"
        "'published_pending_verification','ready','failed','quarantined',"
        "'withdrawal_pending','withdrawn')",
        name="status",
    ),
    CheckConstraint(
        "phase6_status IS NULL OR phase6_status IN ('pending','passed','failed')",
        name="phase6_status",
    ),
    CheckConstraint(
        "expected_paragraphs >= 0 AND completed_paragraphs >= 0 "
        "AND expected_chunks >= 0 AND completed_chunks >= 0 AND vector_points >= 0",
        name="counts_nonnegative",
    ),
    UniqueConstraint(
        "dataset_name", "dataset_version", "split", "cohort", name="uq_dataset_import_cohort"
    ),
)

dataset_paragraph_map = Table(
    "dataset_paragraph_map",
    metadata,
    Column("import_id", Uuid, ForeignKey("dataset_import_jobs.import_id"), primary_key=True),
    Column("source_paragraph_id", String(96), primary_key=True),
    Column("source_key", String(255), nullable=False),
    Column("content_sha256", String(64), nullable=False),
    Column("title_sha256", String(64), nullable=False),
    Column("title_group_key", String(64), nullable=False),
    Column("original_char_length", BigInteger, nullable=False),
    Column("snapshot_revision", Uuid, nullable=False),
    Column("document_id", Uuid, nullable=False),
    Column("source_group", Uuid, nullable=False),
    Column("source_group_policy", String(64), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    ForeignKeyConstraint(
        ["snapshot_revision", "document_id"],
        ["document_revisions.snapshot_revision", "document_revisions.document_id"],
    ),
    UniqueConstraint("import_id", "document_id", name="uq_dataset_paragraph_map_import_document"),
    UniqueConstraint("import_id", "source_key", name="uq_dataset_paragraph_map_import_source_key"),
    CheckConstraint("original_char_length > 0", name="original_length"),
)

Index(
    "ix_dataset_import_jobs_status_updated",
    dataset_import_jobs.c.status,
    dataset_import_jobs.c.updated_at,
)
Index("ix_dataset_paragraph_map_document", dataset_paragraph_map.c.document_id)
