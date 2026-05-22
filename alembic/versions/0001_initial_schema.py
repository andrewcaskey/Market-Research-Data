"""Initial schema

Revision ID: 0001
Revises:
Create Date: 2026-03-18

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ARRAY

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    op.create_table(
        "geographic_layers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("description", sa.String(500), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    op.create_table(
        "macro_metrics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("geo_layer_id", sa.Integer(), nullable=False),
        sa.Column("metric_name", sa.String(200), nullable=False),
        sa.Column("value", sa.String(100), nullable=True),
        sa.Column("unit", sa.String(100), nullable=True),
        sa.Column("year", sa.Integer(), nullable=True),
        sa.Column("source_url", sa.String(500), nullable=True),
        sa.Column("is_dated", sa.Boolean(), nullable=False, server_default="false"),
        sa.ForeignKeyConstraint(["geo_layer_id"], ["geographic_layers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "industry_sectors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("geo_layer_id", sa.Integer(), nullable=False),
        sa.Column("sector_name", sa.String(200), nullable=False),
        sa.Column("market_size", sa.String(200), nullable=True),
        sa.Column("market_size_unit", sa.String(50), nullable=True),
        sa.Column("growth_rate", sa.String(100), nullable=True),
        sa.Column("growth_rate_period", sa.String(50), nullable=True),
        sa.Column("trend_1", sa.String(300), nullable=True),
        sa.Column("trend_2", sa.String(300), nullable=True),
        sa.Column("trend_3", sa.String(300), nullable=True),
        sa.Column("source_notes", sa.String(500), nullable=True),
        sa.ForeignKeyConstraint(["geo_layer_id"], ["geographic_layers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "market_dynamics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("geo_layer_id", sa.Integer(), nullable=False),
        sa.Column("type", sa.Enum("growth", "declining", "risk", name="dynamictype", create_type=True), nullable=False),
        sa.Column("description", sa.String(500), nullable=False),
        sa.Column("time_horizon", sa.String(50), nullable=True),
        sa.ForeignKeyConstraint(["geo_layer_id"], ["geographic_layers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "sales_corridors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("corridor_name", sa.String(200), nullable=False),
        sa.Column("dominant_sectors", ARRAY(sa.String()), nullable=True),
        sa.Column("competitive_intensity", sa.String(100), nullable=True),
        sa.Column("entry_tactics", sa.String(500), nullable=True),
        sa.Column("notes", sa.String(500), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "anchor_employers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("employer_name", sa.String(200), nullable=False),
        sa.Column("industry", sa.String(200), nullable=True),
        sa.Column("corridor_id", sa.Integer(), nullable=True),
        sa.Column("notes", sa.String(500), nullable=True),
        sa.ForeignKeyConstraint(["corridor_id"], ["sales_corridors.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "so_what_insights",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("geo_layer_id", sa.Integer(), nullable=False),
        sa.Column("insight_text", sa.String(1000), nullable=False),
        sa.Column("category", sa.Enum("targeting", "timing", "risk", name="insightcategory", create_type=True), nullable=False),
        sa.ForeignKeyConstraint(["geo_layer_id"], ["geographic_layers.id"]),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "sources",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(300), nullable=False),
        sa.Column("url", sa.String(500), nullable=True),
        sa.Column("publisher", sa.String(200), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("sources")
    op.drop_table("so_what_insights")
    op.drop_table("anchor_employers")
    op.drop_table("sales_corridors")
    op.drop_table("market_dynamics")
    op.drop_table("industry_sectors")
    op.drop_table("macro_metrics")
    op.drop_table("geographic_layers")

    op.execute("DROP TYPE IF EXISTS insightcategory")
    op.execute("DROP TYPE IF EXISTS dynamictype")
    op.execute("DROP EXTENSION IF EXISTS vector")
