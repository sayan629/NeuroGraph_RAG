"""bind answer child references to their parent answer

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-01
"""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_unique_constraint(
        op.f("uq_answer_claims_answer_claim"),
        "answer_claims",
        ["answer_id", "claim_id"],
    )
    op.create_foreign_key(
        op.f("fk_answer_claim_evidence_answer_claim"),
        "answer_claim_evidence",
        "answer_claims",
        ["answer_id", "claim_id"],
        ["answer_id", "claim_id"],
    )
    op.create_foreign_key(
        op.f("fk_answer_claim_evidence_answer_evidence"),
        "answer_claim_evidence",
        "answer_evidence",
        ["answer_id", "evidence_id"],
        ["answer_id", "evidence_id"],
    )
    op.create_foreign_key(
        op.f("fk_answer_citations_answer_claim"),
        "answer_citations",
        "answer_claims",
        ["answer_id", "claim_id"],
        ["answer_id", "claim_id"],
    )
    op.create_foreign_key(
        op.f("fk_answer_citations_answer_evidence"),
        "answer_citations",
        "answer_evidence",
        ["answer_id", "evidence_id"],
        ["answer_id", "evidence_id"],
    )
    op.create_foreign_key(
        op.f("fk_answer_claim_verifications_answer_claim"),
        "answer_claim_verifications",
        "answer_claims",
        ["answer_id", "claim_id"],
        ["answer_id", "claim_id"],
    )
    op.create_foreign_key(
        op.f("fk_answer_claim_verifications_answer_evidence"),
        "answer_claim_verifications",
        "answer_evidence",
        ["answer_id", "evidence_id"],
        ["answer_id", "evidence_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("fk_answer_claim_verifications_answer_evidence"),
        "answer_claim_verifications",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_answer_claim_verifications_answer_claim"),
        "answer_claim_verifications",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_answer_citations_answer_evidence"),
        "answer_citations",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_answer_citations_answer_claim"),
        "answer_citations",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_answer_claim_evidence_answer_evidence"),
        "answer_claim_evidence",
        type_="foreignkey",
    )
    op.drop_constraint(
        op.f("fk_answer_claim_evidence_answer_claim"),
        "answer_claim_evidence",
        type_="foreignkey",
    )
    op.drop_constraint(op.f("uq_answer_claims_answer_claim"), "answer_claims", type_="unique")
