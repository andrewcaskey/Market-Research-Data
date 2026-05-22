"""Sector metrics tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-03-20

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "sector_metrics_reference",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("sector_name", sa.Text(), nullable=False),
        sa.Column("metric_key", sa.Text(), nullable=False),
        sa.Column("metric_name", sa.Text(), nullable=False),
        sa.Column("db_metric_name", sa.Text(), nullable=False),
        sa.Column("what_it_measures", sa.Text()),
        sa.Column("healthy_range", sa.Text()),
        sa.Column("unit", sa.Text()),
        sa.Column("good_above", sa.Numeric()),
        sa.Column("warn_below", sa.Numeric()),
        sa.Column("good_below", sa.Numeric()),
        sa.Column("warn_above", sa.Numeric()),
        sa.Column("inverted", sa.Boolean(), server_default="false"),
        sa.Column("accent_color", sa.Text()),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.UniqueConstraint("sector_name", "metric_key", name="uq_sector_metric_key"),
    )

    op.create_table(
        "sector_metric_history",
        sa.Column("sector_name", sa.Text(), nullable=False),
        sa.Column("db_metric_name", sa.Text(), nullable=False),
        sa.Column("observation_date", sa.Date(), nullable=False),
        sa.Column("value", sa.Numeric()),
        sa.Column("source", sa.Text()),
        sa.Column("ingested_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.PrimaryKeyConstraint("sector_name", "db_metric_name", "observation_date"),
    )

    op.create_table(
        "sector_health_scores",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("sector_name", sa.Text(), nullable=False),
        sa.Column("db_metric_name", sa.Text(), nullable=False),
        sa.Column("current_value", sa.Numeric()),
        sa.Column("score", sa.Text()),
        sa.Column("period", sa.Text()),
        sa.Column("scored_at", sa.TIMESTAMP(timezone=True), server_default=sa.text("NOW()")),
        sa.UniqueConstraint("sector_name", "db_metric_name", name="uq_health_score"),
        sa.CheckConstraint("score IN ('healthy', 'caution', 'risk', 'unknown')", name="ck_score_values"),
    )

    # Seed reference data
    op.execute("""
    INSERT INTO sector_metrics_reference
        (sector_name, metric_key, metric_name, db_metric_name, what_it_measures, healthy_range, unit,
         good_above, warn_below, good_below, warn_above, inverted, accent_color)
    VALUES
    ('Technology','revenue_growth','Revenue Growth Rate','revenue_growth_yoy','Top-line momentum','>20% YoY early-stage; >10% mature SaaS','%',20,10,NULL,NULL,FALSE,'#6366f1'),
    ('Technology','gross_margin','Gross Margin','gross_margin_pct','Revenue kept after direct costs','Software 70-85%; Hardware 30-50%','%',70,50,NULL,NULL,FALSE,'#6366f1'),
    ('Technology','rule_of_40','Rule of 40','rule_of_40','Growth + profit margin','>=40 healthy; <20 concern','',40,20,NULL,NULL,FALSE,'#6366f1'),
    ('Technology','nrr','Net Revenue Retention','nrr_pct','Revenue retained and expanded','>110% strong; <90% churn problem','%',110,90,NULL,NULL,FALSE,'#6366f1'),
    ('Technology','ltv_cac','LTV : CAC Ratio','ltv_cac_ratio','Lifetime value vs. acquisition cost','>3x sustainable; <1x terminal','x',3,1,NULL,NULL,FALSE,'#6366f1'),
    ('Technology','churn','Monthly Churn Rate','monthly_churn_pct','% revenue lost per month','<1% strong; >3% problematic','%',NULL,NULL,1,3,TRUE,'#6366f1'),
    ('Technology','magic_number','Sales Efficiency','sales_efficiency','Revenue per dollar S&M spend','>0.75 efficient; <0.5 GTM issues','',0.75,0.5,NULL,NULL,FALSE,'#6366f1'),
    ('Financial Services','nim','Net Interest Margin','net_interest_margin','Interest earned vs. paid on deposits','1.5-3.5%; rising = profitable','%',2.5,1.5,NULL,NULL,FALSE,'#0ea5e9'),
    ('Financial Services','roe','Return on Equity','return_on_equity','Earnings vs. shareholder equity','10-15%+ strong; below 8% drag','%',10,8,NULL,NULL,FALSE,'#0ea5e9'),
    ('Financial Services','efficiency_ratio','Efficiency Ratio','efficiency_ratio','Non-interest expense % of revenue','50-60% efficient; above 70% bloat','%',NULL,NULL,60,70,TRUE,'#0ea5e9'),
    ('Financial Services','npl','Non-Performing Loan Ratio','npl_ratio','% loans in default','<1% clean; >3% regulatory scrutiny','%',NULL,NULL,1,3,TRUE,'#0ea5e9'),
    ('Financial Services','cet1','CET1 Capital Ratio','cet1_ratio','Core capital buffer','Regulatory min 4.5%; banks target 10-12%','%',10,6,NULL,NULL,FALSE,'#0ea5e9'),
    ('Healthcare','operating_margin','Operating Margin','operating_margin_pct','Profitability after operating costs','Pharma 20-35%; Hospitals 2-6%','%',15,2,NULL,NULL,FALSE,'#10b981'),
    ('Healthcare','dso','Days Sales Outstanding','days_sales_outstanding','Days to collect payment','<60 days; >60 billing dysfunction','days',NULL,NULL,45,60,TRUE,'#10b981'),
    ('Healthcare','readmission','Readmission Rate','readmission_rate_pct','Patients returning within 30 days','Below CMS benchmarks','%',NULL,NULL,15,20,TRUE,'#10b981'),
    ('Healthcare','same_store','Same-Store Revenue Growth','same_store_revenue_growth','Organic demand from existing facilities','>3% signals volume and pricing power','%',3,0,NULL,NULL,FALSE,'#10b981'),
    ('Healthcare','payer_mix','Commercial Payer Mix','commercial_payer_pct','Revenue from commercial vs. government','Higher commercial = higher margin','%',50,30,NULL,NULL,FALSE,'#10b981'),
    ('Energy','ev_ebitda','EV / EBITDA','ev_ebitda','Enterprise value vs. operating earnings','Integrated oil 4-8x; Renewables 10-20x','x',4,2,NULL,NULL,FALSE,'#f59e0b'),
    ('Energy','fcf_yield','Free Cash Flow Yield','fcf_yield_pct','FCF vs. market cap','>5% attractive; falling = dividend risk','%',5,2,NULL,NULL,FALSE,'#f59e0b'),
    ('Energy','reserve_replacement','Reserve Replacement Ratio','reserve_replacement_ratio','New reserves vs. production','>100% sustainable; <100% shrinking','%',100,80,NULL,NULL,FALSE,'#f59e0b'),
    ('Energy','breakeven_oil','Breakeven Oil Price','breakeven_oil_price','Per-barrel production cost','<$50/bbl resilient; >$65/bbl vulnerable','$/bbl',NULL,NULL,50,65,TRUE,'#f59e0b'),
    ('Energy','debt_ebitda','Debt / EBITDA','debt_ebitda','Leverage vs. operating cash flow','<2x conservative; >4x vulnerable','x',NULL,NULL,2,4,TRUE,'#f59e0b'),
    ('Consumer & Retail','sss','Same-Store Sales Growth','same_store_sales_growth','Organic demand from existing stores','>2-3% healthy; negative = structural decline','%',3,0,NULL,NULL,FALSE,'#ec4899'),
    ('Consumer & Retail','inventory_turnover','Inventory Turnover','inventory_turnover','How quickly inventory sold and replaced','>4-6x; slowing = markdowns incoming','x',5,3,NULL,NULL,FALSE,'#ec4899'),
    ('Consumer & Retail','ecommerce_pct','E-Commerce % of Sales','ecommerce_revenue_pct','Digital revenue share','Accelerating = digital ops demand','%',30,15,NULL,NULL,FALSE,'#ec4899'),
    ('Consumer & Retail','gross_margin','Gross Margin','gross_margin_pct','Pricing power and inventory effectiveness','Declining signals discounting cycle','%',40,25,NULL,NULL,FALSE,'#ec4899'),
    ('Industrials & Manufacturing','book_to_bill','Book-to-Bill Ratio','book_to_bill_ratio','New orders vs. shipments','>1.0 backlog building; <0.9 contraction','x',1.05,0.9,NULL,NULL,FALSE,'#64748b'),
    ('Industrials & Manufacturing','capacity_utilization','Capacity Utilization','capacity_utilization_pct','Actual vs. max production capacity','Above 80% pricing power; below 70% excess','%',80,70,NULL,NULL,FALSE,'#64748b'),
    ('Industrials & Manufacturing','ebitda_margin','EBITDA Margin','ebitda_margin_pct','Operational earnings % of revenue','Heavy mfg 10-15%; engineered 15-25%','%',15,8,NULL,NULL,FALSE,'#64748b'),
    ('Industrials & Manufacturing','otd','On-Time Delivery Rate','on_time_delivery_pct','% orders delivered on schedule','>95% best-in-class; <85% stress','%',95,85,NULL,NULL,FALSE,'#64748b'),
    ('Industrials & Manufacturing','fcf_conversion','FCF Conversion Rate','fcf_conversion_rate','% EBITDA converting to free cash flow','>70% strong; low = working capital drain','%',70,40,NULL,NULL,FALSE,'#64748b'),
    ('Real Estate','occupancy','Occupancy Rate','occupancy_rate_pct','% leasable space currently leased','Industrial 95%+; Multifamily 93%+','%',93,80,NULL,NULL,FALSE,'#8b5cf6'),
    ('Real Estate','noi_growth','NOI Growth','noi_growth_pct','Property income growth rate','>3-5% signals rent growth and demand','%',4,0,NULL,NULL,FALSE,'#8b5cf6'),
    ('Real Estate','cap_rate','Cap Rate','cap_rate_pct','NOI / Property Value','Higher = more risk; compression = hot market','%',5,3,NULL,NULL,FALSE,'#8b5cf6'),
    ('Real Estate','dscr','Debt Service Coverage Ratio','dscr','NOI / Annual debt payments','>1.25 minimum; <1.0 default risk','x',1.5,1.1,NULL,NULL,FALSE,'#8b5cf6'),
    ('Utilities','rate_base_growth','Rate Base Growth','rate_base_growth_pct','Growth in regulated asset base','>4-6% annual = earnings visibility','%',5,2,NULL,NULL,FALSE,'#14b8a6'),
    ('Utilities','regulated_mix','Regulated Revenue Mix','regulated_revenue_pct','Stability of earnings','>75% regulated = low risk','%',75,50,NULL,NULL,FALSE,'#14b8a6'),
    ('Utilities','dividend_yield','Dividend Yield','dividend_yield_pct','Income for investors','3-5% yield; coverage >1.3x safe','%',3,2,NULL,NULL,FALSE,'#14b8a6'),
    ('Utilities','debt_ebitda','Debt / EBITDA','debt_ebitda','Leverage; utilities naturally high-leverage','4-5x standard; above 6x stress','x',NULL,NULL,5,6,TRUE,'#14b8a6'),
    ('Utilities','saidi','SAIDI (Outage Hours)','saidi_hours','Hours outage per customer per year','Lower is better; regulators benchmark','hrs',NULL,NULL,1.5,3,TRUE,'#14b8a6')
    ON CONFLICT (sector_name, metric_key) DO NOTHING
    """)


def downgrade() -> None:
    op.drop_table("sector_health_scores")
    op.drop_table("sector_metric_history")
    op.drop_table("sector_metrics_reference")
