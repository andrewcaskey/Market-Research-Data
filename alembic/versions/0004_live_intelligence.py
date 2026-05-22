"""Live intelligence tables — market_signals, ai_insights, opportunity_alerts, intelligence_briefs

Revision ID: 0004
Revises: 0003
Create Date: 2026-05-03

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── market_signals ────────────────────────────────────────────────────────
    op.create_table(
        "market_signals",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("signal_type", sa.Text(), nullable=False),
        sa.Column("series_id", sa.Text()),
        sa.Column("sector_tag", sa.Text()),
        sa.Column("geo_tag", sa.Text()),
        sa.Column("title", sa.Text()),
        sa.Column("raw_value", sa.Numeric()),
        sa.Column("text_content", sa.Text()),
        sa.Column("source_url", sa.Text()),
        sa.Column("observation_date", sa.Date(), nullable=False),
        sa.Column("fetched_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("metadata_json", JSONB),
    )
    # Prevents re-ingesting the same FRED/ETF datapoint for the same date
    op.execute(
        "CREATE UNIQUE INDEX uq_signals_numeric ON market_signals (source, series_id, observation_date) "
        "WHERE series_id IS NOT NULL"
    )
    # Prevents duplicate news articles
    op.execute(
        "CREATE UNIQUE INDEX uq_signals_news ON market_signals (source, source_url) "
        "WHERE source_url IS NOT NULL AND signal_type = 'news'"
    )
    op.create_index("idx_signals_source", "market_signals", ["source"])
    op.create_index("idx_signals_sector_tag", "market_signals", ["sector_tag"])
    op.create_index("idx_signals_signal_type", "market_signals", ["signal_type"])
    op.execute("CREATE INDEX idx_signals_obs_date ON market_signals (observation_date DESC)")

    # ── ai_insights ───────────────────────────────────────────────────────────
    op.create_table(
        "ai_insights",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("insight_type", sa.Text(), nullable=False),
        sa.Column("sector_tag", sa.Text()),
        sa.Column("geo_tag", sa.Text()),
        sa.Column("headline", sa.Text(), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("sentiment", sa.Text()),
        sa.Column("confidence", sa.Text()),
        sa.Column("source_signal_ids", ARRAY(sa.BigInteger())),
        sa.Column("model_used", sa.Text(), nullable=False),
        sa.Column("tokens_used", sa.Integer()),
        sa.Column("analysis_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )
    # One analysis per insight_type per sector per day
    op.execute(
        "CREATE UNIQUE INDEX uq_insights_daily ON ai_insights (insight_type, COALESCE(sector_tag, ''), analysis_date)"
    )
    op.execute("CREATE INDEX idx_insights_date ON ai_insights (analysis_date DESC)")
    op.create_index("idx_insights_sector", "ai_insights", ["sector_tag"])
    op.create_index("idx_insights_sentiment", "ai_insights", ["sentiment"])

    # ── opportunity_alerts ────────────────────────────────────────────────────
    op.create_table(
        "opportunity_alerts",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("alert_type", sa.Text(), nullable=False),
        sa.Column("urgency", sa.Text(), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("action_recommendation", sa.Text(), nullable=False),
        sa.Column("sector_tag", sa.Text()),
        sa.Column("geo_tag", sa.Text()),
        sa.Column("related_insight_id", sa.BigInteger(), sa.ForeignKey("ai_insights.id")),
        sa.Column("related_signal_id", sa.BigInteger(), sa.ForeignKey("market_signals.id")),
        sa.Column("is_dismissed", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("dismissed_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("valid_until", sa.Date()),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )
    op.execute("CREATE INDEX idx_alerts_date ON opportunity_alerts (created_at DESC)")
    op.create_index("idx_alerts_urgency", "opportunity_alerts", ["urgency"])
    op.create_index("idx_alerts_dismissed", "opportunity_alerts", ["is_dismissed"])
    op.create_index("idx_alerts_sector", "opportunity_alerts", ["sector_tag"])

    # ── intelligence_briefs ───────────────────────────────────────────────────
    op.create_table(
        "intelligence_briefs",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("brief_date", sa.Date(), nullable=False, unique=True),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("executive_summary", sa.Text(), nullable=False),
        sa.Column("top_opportunities", JSONB, nullable=False),
        sa.Column("macro_summary", sa.Text(), nullable=False),
        sa.Column("sector_highlights", JSONB, nullable=False),
        sa.Column("risks_to_watch", sa.Text(), nullable=False),
        sa.Column("model_used", sa.Text(), nullable=False),
        sa.Column("tokens_used", sa.Integer()),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )
    op.execute("CREATE INDEX idx_briefs_date ON intelligence_briefs (brief_date DESC)")


def downgrade() -> None:
    op.drop_table("intelligence_briefs")
    op.drop_table("opportunity_alerts")
    op.drop_table("ai_insights")
    op.drop_table("market_signals")
