"""persist bounded AGRA requests and execution traces

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agra_runs",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("query_id", sa.Uuid(), nullable=True),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("mode", sa.String(length=40), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("decision", sa.String(length=16), nullable=False),
        sa.Column("policy_version", sa.String(length=64), nullable=False),
        sa.Column("configuration_version", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("elapsed_ms", sa.BigInteger(), nullable=False),
        sa.Column("resource_use", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("request_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("trace_data", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.CheckConstraint(
            "mode IN ('without_source_verification','with_source_verification')",
            name=op.f("ck_agra_runs_mode"),
        ),
        sa.CheckConstraint(
            "status IN ('completed','partial','failed')",
            name=op.f("ck_agra_runs_status"),
        ),
        sa.CheckConstraint("decision IN ('ANSWER','ABSTAIN')", name=op.f("ck_agra_runs_decision")),
        sa.ForeignKeyConstraint(
            ["snapshot_revision"],
            ["corpus_snapshots.snapshot_revision"],
            name=op.f("fk_agra_runs_snapshot_revision_corpus_snapshots"),
        ),
        sa.PrimaryKeyConstraint("run_id", name=op.f("pk_agra_runs")),
    )
    op.create_index("ix_agra_runs_created", "agra_runs", ["created_at", "run_id"])
    op.create_index("ix_agra_runs_snapshot", "agra_runs", ["snapshot_revision", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_agra_runs_snapshot", table_name="agra_runs")
    op.drop_index("ix_agra_runs_created", table_name="agra_runs")
    op.drop_table("agra_runs")
