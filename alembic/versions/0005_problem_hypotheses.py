"""Problem hypotheses and company research links

Revision ID: 0005
Revises: 0004
Create Date: 2026-05-05

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY

revision: str = "0005"
down_revision: Union[str, None] = "0004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "problem_hypotheses",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("problem_type", sa.Text(), nullable=False),
        sa.Column("urgency", sa.Text(), nullable=False, server_default="medium"),
        sa.Column("sector_tags", ARRAY(sa.Text()), nullable=True),
        sa.Column("target_icp", sa.Text(), nullable=True),
        sa.Column("revenue_opportunity", sa.Text(), nullable=True),
        sa.Column("action_recommendation", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), nullable=False, server_default="active"),
        sa.Column("source", sa.Text(), nullable=False, server_default="manual"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "problem_company_links",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("problem_id", sa.Integer(), sa.ForeignKey("problem_hypotheses.id", ondelete="CASCADE"), nullable=False),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relevance_note", sa.Text(), nullable=True),
        sa.Column("research_status", sa.Text(), nullable=False, server_default="watching"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("problem_id", "company_id", name="uq_problem_company"),
    )


def downgrade() -> None:
    op.drop_table("problem_company_links")
    op.drop_table("problem_hypotheses")
