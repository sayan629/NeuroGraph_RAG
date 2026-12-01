"""persist grounded answers, claims, citations, and the Phase 7 handoff

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None
JSONB = postgresql.JSONB(astext_type=sa.Text())


def upgrade() -> None:
    op.add_column("agra_runs", sa.Column("answer_handoff", JSONB, nullable=True))
    op.create_table(
        "generated_answers",
        sa.Column("answer_id", sa.Uuid(), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=True),
        sa.Column("agra_run_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("outcome", sa.String(length=32), nullable=False),
        sa.Column("query", sa.Text(), nullable=False),
        sa.Column("answer_text", sa.Text()),
        sa.Column("response_data", JSONB, nullable=False),
        sa.Column("generation_metadata", JSONB),
        sa.Column("verifier_metadata", JSONB, nullable=False),
        sa.Column("grounding_assessment", JSONB, nullable=False),
        sa.Column("citation_assessment", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "outcome IN ('ANSWER_RELEASED','ABSTAINED','GENERATION_FAILED',"
            "'VERIFICATION_FAILED','INVALID_HANDOFF')",
            name=op.f("ck_generated_answers_outcome"),
        ),
        sa.ForeignKeyConstraint(
            ["agra_run_id"],
            ["agra_runs.run_id"],
            name=op.f("fk_generated_answers_agra_run_id_agra_runs"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_revision"],
            ["corpus_snapshots.snapshot_revision"],
            name=op.f("fk_generated_answers_snapshot_revision_corpus_snapshots"),
        ),
        sa.PrimaryKeyConstraint("answer_id", name=op.f("pk_generated_answers")),
        sa.UniqueConstraint("idempotency_key", name=op.f("uq_generated_answers_idempotency_key")),
        sa.UniqueConstraint(
            "agra_run_id", "answer_id", name=op.f("uq_generated_answers_agra_run_id")
        ),
    )
    op.create_index(
        "ix_generated_answers_created", "generated_answers", ["created_at", "answer_id"]
    )
    op.create_index("ix_generated_answers_run", "generated_answers", ["agra_run_id", "created_at"])
    op.create_table(
        "answer_claims",
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("answer_id", sa.Uuid(), nullable=False),
        sa.Column("claim_key", sa.String(length=64), nullable=False),
        sa.Column("claim_data", JSONB, nullable=False),
        sa.ForeignKeyConstraint(
            ["answer_id"],
            ["generated_answers.answer_id"],
            name=op.f("fk_answer_claims_answer_id_generated_answers"),
        ),
        sa.PrimaryKeyConstraint("claim_id", name=op.f("pk_answer_claims")),
        sa.UniqueConstraint("answer_id", "claim_key", name=op.f("uq_answer_claims_answer_id")),
    )
    op.create_table(
        "answer_evidence",
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("answer_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_revision", sa.Uuid(), nullable=False),
        sa.Column("document_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_id", sa.Uuid(), nullable=False),
        sa.Column("source_span_id", sa.Uuid(), nullable=False),
        sa.Column("start_char", sa.BigInteger(), nullable=False),
        sa.Column("end_char", sa.BigInteger(), nullable=False),
        sa.Column("original_start_offset", sa.BigInteger(), nullable=False),
        sa.Column("original_end_offset", sa.BigInteger(), nullable=False),
        sa.Column("graph_evidence_id", sa.Uuid()),
        sa.Column("assertion_id", sa.Uuid()),
        sa.Column("source_group", sa.Uuid()),
        sa.Column("eligibility", sa.String(length=32), nullable=False),
        sa.Column("evidence_data", JSONB, nullable=False),
        sa.ForeignKeyConstraint(
            ["answer_id"],
            ["generated_answers.answer_id"],
            name=op.f("fk_answer_evidence_answer_id_generated_answers"),
        ),
        sa.ForeignKeyConstraint(
            ["graph_evidence_id"],
            ["graph_relation_evidence.evidence_id"],
            name=op.f("fk_answer_evidence_graph_evidence_id_graph_relation_evidence"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_revision", "document_id", "chunk_id"],
            [
                "document_chunks.snapshot_revision",
                "document_chunks.document_id",
                "document_chunks.chunk_id",
            ],
            name=op.f("fk_answer_evidence_snapshot_revision_document_chunks"),
        ),
        sa.PrimaryKeyConstraint("evidence_id", name=op.f("pk_answer_evidence")),
        sa.UniqueConstraint("answer_id", "evidence_id", name=op.f("uq_answer_evidence_answer_id")),
    )
    op.create_table(
        "answer_claim_evidence",
        sa.Column("answer_id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["answer_id"],
            ["generated_answers.answer_id"],
            name=op.f("fk_answer_claim_evidence_answer_id_generated_answers"),
        ),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["answer_claims.claim_id"],
            name=op.f("fk_answer_claim_evidence_claim_id_answer_claims"),
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["answer_evidence.evidence_id"],
            name=op.f("fk_answer_claim_evidence_evidence_id_answer_evidence"),
        ),
        sa.PrimaryKeyConstraint(
            "answer_id", "claim_id", "evidence_id", name=op.f("pk_answer_claim_evidence")
        ),
    )
    op.create_table(
        "answer_citations",
        sa.Column("citation_id", sa.Uuid(), nullable=False),
        sa.Column("answer_id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("citation_data", JSONB, nullable=False),
        sa.ForeignKeyConstraint(
            ["answer_id"],
            ["generated_answers.answer_id"],
            name=op.f("fk_answer_citations_answer_id_generated_answers"),
        ),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["answer_claims.claim_id"],
            name=op.f("fk_answer_citations_claim_id_answer_claims"),
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["answer_evidence.evidence_id"],
            name=op.f("fk_answer_citations_evidence_id_answer_evidence"),
        ),
        sa.PrimaryKeyConstraint("citation_id", name=op.f("pk_answer_citations")),
    )
    op.create_table(
        "answer_claim_verifications",
        sa.Column("verification_id", sa.Uuid(), nullable=False),
        sa.Column("answer_id", sa.Uuid(), nullable=False),
        sa.Column("claim_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_id", sa.Uuid(), nullable=False),
        sa.Column("result_data", JSONB, nullable=False),
        sa.Column("executed_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["answer_id"],
            ["generated_answers.answer_id"],
            name=op.f("fk_answer_claim_verifications_answer_id_generated_answers"),
        ),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["answer_claims.claim_id"],
            name=op.f("fk_answer_claim_verifications_claim_id_answer_claims"),
        ),
        sa.ForeignKeyConstraint(
            ["evidence_id"],
            ["answer_evidence.evidence_id"],
            name=op.f("fk_answer_claim_verifications_evidence_id_answer_evidence"),
        ),
        sa.PrimaryKeyConstraint("verification_id", name=op.f("pk_answer_claim_verifications")),
    )
    op.create_table(
        "answer_trace_events",
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("answer_id", sa.Uuid(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("details", JSONB, nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["answer_id"],
            ["generated_answers.answer_id"],
            name=op.f("fk_answer_trace_events_answer_id_generated_answers"),
        ),
        sa.PrimaryKeyConstraint("event_id", name=op.f("pk_answer_trace_events")),
        sa.UniqueConstraint("answer_id", "sequence", name=op.f("uq_answer_trace_events_answer_id")),
    )


def downgrade() -> None:
    op.drop_table("answer_trace_events")
    op.drop_table("answer_claim_verifications")
    op.drop_table("answer_citations")
    op.drop_table("answer_claim_evidence")
    op.drop_table("answer_evidence")
    op.drop_table("answer_claims")
    op.drop_index("ix_generated_answers_run", table_name="generated_answers")
    op.drop_index("ix_generated_answers_created", table_name="generated_answers")
    op.drop_table("generated_answers")
    op.drop_column("agra_runs", "answer_handoff")
