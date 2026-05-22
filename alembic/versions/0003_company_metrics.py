"""Company metrics tables

Revision ID: 0003
Revises: 0002
Create Date: 2026-03-20

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable pg_trgm for fuzzy name search
    op.execute("CREATE EXTENSION IF NOT EXISTS pg_trgm")

    op.create_table(
        "companies",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("ticker", sa.Text()),
        sa.Column("cik", sa.Text()),
        sa.Column("sector_name", sa.Text(), nullable=False),
        sa.Column("hq_state", sa.Text()),
        sa.Column("hq_city", sa.Text()),
        sa.Column("employee_count", sa.Integer()),
        sa.Column("founded_year", sa.Integer()),
        sa.Column("description", sa.Text()),
        sa.Column("website", sa.Text()),
        sa.Column("is_public", sa.Boolean(), server_default="true"),
        sa.Column("sic_code", sa.Text()),
        sa.Column("exchange", sa.Text()),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.UniqueConstraint("cik", name="uq_companies_cik"),
        sa.UniqueConstraint("ticker", name="uq_companies_ticker"),
    )
    op.create_index("idx_companies_sector",   "companies", ["sector_name"])
    op.create_index("idx_companies_hq_state", "companies", ["hq_state"])
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_companies_name_trgm ON companies USING GIN (name gin_trgm_ops)"
    )

    op.create_table(
        "company_filings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE")),
        sa.Column("cik", sa.Text(), nullable=False),
        sa.Column("accession_number", sa.Text(), nullable=False),
        sa.Column("form_type", sa.Text(), nullable=False),
        sa.Column("period_of_report", sa.Date(), nullable=False),
        sa.Column("filed_at", sa.Date()),
        sa.Column("filing_url", sa.Text()),
        sa.Column("parsed", sa.Boolean(), server_default="false"),
        sa.Column("parse_error", sa.Text()),
        sa.Column("ingested_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.UniqueConstraint("accession_number", name="uq_filings_accession"),
    )
    op.create_index("idx_filings_company", "company_filings", ["company_id"])
    op.create_index("idx_filings_period",  "company_filings", ["period_of_report"])

    op.create_table(
        "company_metrics",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("db_metric_name", sa.Text(), nullable=False),
        sa.Column("value", sa.Numeric()),
        sa.Column("period", sa.Text()),
        sa.Column("observation_date", sa.Date(), nullable=False),
        sa.Column("source", sa.Text(), nullable=False, server_default="'edgar'"),
        sa.Column("filing_id", sa.Integer(), sa.ForeignKey("company_filings.id")),
        sa.Column("ingested_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_company_metric_date "
        "ON company_metrics (company_id, db_metric_name, observation_date)"
    )
    op.create_index("idx_company_metrics_company", "company_metrics", ["company_id", sa.text("observation_date DESC")])
    op.create_index("idx_company_metrics_metric",  "company_metrics", ["db_metric_name", sa.text("observation_date DESC")])

    op.create_table(
        "company_health_scores",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id", ondelete="CASCADE"), nullable=False),
        sa.Column("db_metric_name", sa.Text(), nullable=False),
        sa.Column("current_value", sa.Numeric()),
        sa.Column("sector_benchmark_good", sa.Numeric()),
        sa.Column("sector_benchmark_warn", sa.Numeric()),
        sa.Column("score", sa.Text(), nullable=False),
        sa.Column("vs_sector", sa.Text()),
        sa.Column("period", sa.Text()),
        sa.Column("scored_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.UniqueConstraint("company_id", "db_metric_name", name="uq_company_health_score"),
        sa.CheckConstraint("score IN ('healthy','caution','risk','unknown')", name="ck_company_score_values"),
    )
    op.create_index("idx_health_scores_company", "company_health_scores", ["company_id"])

    # Overall score view
    op.execute("""
    CREATE OR REPLACE VIEW company_overall_scores AS
    SELECT
        c.id                                            AS company_id,
        c.name                                          AS company_name,
        c.ticker,
        c.sector_name,
        c.hq_city,
        c.hq_state,
        COUNT(*)                                        AS metrics_tracked,
        COUNT(*) FILTER (WHERE hs.score = 'healthy')   AS healthy_count,
        COUNT(*) FILTER (WHERE hs.score = 'caution')   AS caution_count,
        COUNT(*) FILTER (WHERE hs.score = 'risk')      AS risk_count,
        COUNT(*) FILTER (WHERE hs.score = 'unknown')   AS unknown_count,
        ROUND(
            100.0 * COUNT(*) FILTER (WHERE hs.score = 'healthy')
            / NULLIF(COUNT(*) FILTER (WHERE hs.score != 'unknown'), 0),
        0)                                              AS health_pct,
        CASE
            WHEN ROUND(100.0 * COUNT(*) FILTER (WHERE hs.score = 'healthy')
                 / NULLIF(COUNT(*) FILTER (WHERE hs.score != 'unknown'), 0), 0) >= 65 THEN 'healthy'
            WHEN ROUND(100.0 * COUNT(*) FILTER (WHERE hs.score = 'healthy')
                 / NULLIF(COUNT(*) FILTER (WHERE hs.score != 'unknown'), 0), 0) >= 35 THEN 'caution'
            ELSE 'risk'
        END                                             AS overall_score,
        MAX(hs.scored_at)                               AS last_scored
    FROM companies c
    LEFT JOIN company_health_scores hs ON hs.company_id = c.id
    GROUP BY c.id, c.name, c.ticker, c.sector_name, c.hq_city, c.hq_state
    """)

    # Scoring function
    op.execute("""
    CREATE OR REPLACE FUNCTION recompute_company_health_scores()
    RETURNS void LANGUAGE plpgsql AS $$
    BEGIN
        INSERT INTO company_health_scores
            (company_id, db_metric_name, current_value,
             sector_benchmark_good, sector_benchmark_warn, score, vs_sector, period, scored_at)
        SELECT
            cm_latest.company_id,
            cm_latest.db_metric_name,
            cm_latest.value                             AS current_value,
            COALESCE(r.good_above, r.good_below)        AS sector_benchmark_good,
            COALESCE(r.warn_below, r.warn_above)        AS sector_benchmark_warn,
            CASE
                WHEN NOT r.inverted THEN
                    CASE
                        WHEN cm_latest.value >= r.good_above  THEN 'healthy'
                        WHEN cm_latest.value <  r.warn_below  THEN 'risk'
                        ELSE 'caution'
                    END
                ELSE
                    CASE
                        WHEN cm_latest.value <= r.good_below  THEN 'healthy'
                        WHEN cm_latest.value >  r.warn_above  THEN 'risk'
                        ELSE 'caution'
                    END
            END                                         AS score,
            NULL                                        AS vs_sector,
            cm_latest.period,
            NOW()                                       AS scored_at
        FROM (
            SELECT DISTINCT ON (company_id, db_metric_name)
                company_id, db_metric_name, value, period
            FROM company_metrics
            ORDER BY company_id, db_metric_name, observation_date DESC
        ) cm_latest
        JOIN companies c           ON c.id = cm_latest.company_id
        JOIN sector_metrics_reference r
            ON  LOWER(r.sector_name)    = LOWER(c.sector_name)
            AND r.db_metric_name        = cm_latest.db_metric_name
        WHERE cm_latest.value IS NOT NULL
          AND (r.good_above IS NOT NULL OR r.good_below IS NOT NULL)
        ON CONFLICT (company_id, db_metric_name) DO UPDATE SET
            current_value           = EXCLUDED.current_value,
            sector_benchmark_good   = EXCLUDED.sector_benchmark_good,
            sector_benchmark_warn   = EXCLUDED.sector_benchmark_warn,
            score                   = EXCLUDED.score,
            period                  = EXCLUDED.period,
            scored_at               = EXCLUDED.scored_at;
    END;
    $$
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION IF EXISTS recompute_company_health_scores()")
    op.execute("DROP VIEW IF EXISTS company_overall_scores")
    op.drop_table("company_health_scores")
    op.drop_table("company_metrics")
    op.drop_table("company_filings")
    op.drop_table("companies")
