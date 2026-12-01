"""scope Phase 5 evidence IDs to an answer-evidence row

Revision ID: 0008
Revises: 0007
Create Date: 2026-12-01
"""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint(
        op.f("fk_answer_claim_evidence_evidence_id_answer_evidence"),
        "answer_claim_evidence",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_answer_citations_evidence_id_answer_evidence"),
        "answer_citations",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_answer_claim_verifications_evidence_id_answer_evidence"),
        "answer_claim_verifications",
        type_="foreignkey",
    )
    op.add_column("answer_evidence", sa.Column("record_id", sa.Uuid(), nullable=True))
    op.execute("UPDATE answer_evidence SET record_id = gen_random_uuid() WHERE record_id IS NULL")
    op.alter_column("answer_evidence", "record_id", nullable=False)
    op.drop_constraint(op.f("pk_answer_evidence"), "answer_evidence", type_="primary")
    op.create_primary_key(op.f("pk_answer_evidence"), "answer_evidence", ["record_id"])


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_answer_claim_verifications_evidence_id_answer_evidence"),
        "answer_claim_verifications",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_answer_citations_evidence_id_answer_evidence"),
        "answer_citations",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_answer_claim_evidence_evidence_id_answer_evidence"),
        "answer_claim_evidence",
        type_="foreignkey",
    )
    op.drop_constraint(op.f("pk_answer_evidence"), "answer_evidence", type_="primary")
    op.create_primary_key(op.f("pk_answer_evidence"), "answer_evidence", ["evidence_id"])
    op.drop_column("answer_evidence", "record_id")
    op.create_foreign_key(
        op.f("fk_answer_claim_evidence_evidence_id_answer_evidence"),
        "answer_claim_evidence",
        "answer_evidence",
        ["evidence_id"],
        ["evidence_id"],
    )
    op.create_foreign_key(
        op.f("fk_answer_citations_evidence_id_answer_evidence"),
        "answer_citations",
        "answer_evidence",
        ["evidence_id"],
        ["evidence_id"],
    )
    op.create_foreign_key(
        op.f("fk_answer_claim_verifications_evidence_id_answer_evidence"),
        "answer_claim_verifications",
        "answer_evidence",
        ["evidence_id"],
        ["evidence_id"],
    )
