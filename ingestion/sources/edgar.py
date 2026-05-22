"""
ingestion/sources/edgar.py

Async SEC EDGAR ingestion for company fundamentals.
Pulls 10-K and 10-Q filings and extracts metric values mapped
to sector_metrics_reference.db_metric_name keys.

Usage (standalone):
    python -m ingestion.sources.edgar --cik 0000320193   # Apple
    python -m ingestion.sources.edgar --ticker AAPL
    python -m ingestion.sources.edgar --sector Technology --state UT

EDGAR rate limit: 10 req/sec — enforced via asyncio.Semaphore + sleep.
"""

import asyncio
import json
import logging
import re
from datetime import date, datetime
from typing import Any

import asyncpg
import httpx

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# EDGAR endpoints
# ─────────────────────────────────────────────────────────────────────────────

EDGAR_BASE        = "https://data.sec.gov"
SUBMISSIONS_URL   = "{base}/submissions/CIK{cik}.json"
COMPANY_FACTS_URL = "{base}/api/xbrl/companyfacts/CIK{cik}.json"
COMPANY_CONCEPT   = "{base}/api/xbrl/companyconcept/CIK{cik}/{taxonomy}/{tag}.json"
HEADERS           = {"User-Agent": "Market Intelligence Platform market-intelligence@example.com"}

_SEM = asyncio.Semaphore(8)   # max 8 concurrent requests to EDGAR


# ─────────────────────────────────────────────────────────────────────────────
# XBRL tag → db_metric_name mapping
# Each entry: (taxonomy, xbrl_tag, db_metric_name, transform_fn)
# transform_fn receives (value, units, period_type) → float | None
# ─────────────────────────────────────────────────────────────────────────────

def _pct(v, *_):           return round(float(v) * 100, 4) if v else None
def _identity(v, *_):      return round(float(v), 4) if v else None
def _millions(v, *_):      return round(float(v) / 1_000_000, 2) if v else None
def _ratio(v, *_):         return round(float(v), 4) if v else None


XBRL_MAP: list[dict] = [
    # ── Universal / cross-sector ──────────────────────────────────────────────
    {
        "taxonomy": "us-gaap", "tag": "GrossProfit",
        "db_metric_name": "_gross_profit_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "Revenues",
        "db_metric_name": "_revenue_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "NetIncomeLoss",
        "db_metric_name": "_net_income_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "OperatingIncomeLoss",
        "db_metric_name": "_operating_income_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "EarningsPerShareBasic",
        "db_metric_name": "_eps_basic",
        "transform": _identity, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "Assets",
        "db_metric_name": "_total_assets_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "Liabilities",
        "db_metric_name": "_total_liabilities_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "StockholdersEquity",
        "db_metric_name": "_equity_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "CashAndCashEquivalentsAtCarryingValue",
        "db_metric_name": "_cash_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "NetCashProvidedByUsedInOperatingActivities",
        "db_metric_name": "_cfo_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "PaymentsToAcquirePropertyPlantAndEquipment",
        "db_metric_name": "_capex_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "LongTermDebt",
        "db_metric_name": "_long_term_debt_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "DepreciationDepletionAndAmortization",
        "db_metric_name": "_dda_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    # ── Healthcare-specific ───────────────────────────────────────────────────
    {
        "taxonomy": "us-gaap", "tag": "AccountsReceivableNetCurrent",
        "db_metric_name": "_accounts_receivable_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    # ── Banking-specific ──────────────────────────────────────────────────────
    {
        "taxonomy": "us-gaap", "tag": "InterestAndFeeIncomeLoansAndLeases",
        "db_metric_name": "_interest_income_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "InterestExpense",
        "db_metric_name": "_interest_expense_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    {
        "taxonomy": "us-gaap", "tag": "LoansAndLeasesReceivableNetReported",
        "db_metric_name": "_net_loans_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
    # ── Real-estate-specific ──────────────────────────────────────────────────
    {
        "taxonomy": "us-gaap", "tag": "RealEstateRevenueNet",
        "db_metric_name": "_re_revenue_raw",
        "transform": _millions, "form_types": ["10-K", "10-Q"],
    },
]


# ─────────────────────────────────────────────────────────────────────────────
# Derived metric computation
# Runs AFTER raw values are stored, adds final db_metric_name values
# ─────────────────────────────────────────────────────────────────────────────

def derive_metrics(raw: dict[str, float | None]) -> dict[str, float | None]:
    """
    Compute sector-mapped metric names from raw XBRL values.
    raw keys match db_metric_name values prefixed with '_' above.
    Returns dict of final db_metric_name → computed value.
    """
    def safe_div(a, b):
        try:
            if a is None or b is None or b == 0:
                return None
            return round(a / b, 4)
        except Exception:
            return None

    rev   = raw.get("_revenue_raw")
    gp    = raw.get("_gross_profit_raw")
    oi    = raw.get("_operating_income_raw")
    ni    = raw.get("_net_income_raw")
    cfo   = raw.get("_cfo_raw")
    capex = raw.get("_capex_raw")
    dda   = raw.get("_dda_raw")
    debt  = raw.get("_long_term_debt_raw")
    eq    = raw.get("_equity_raw")
    ar    = raw.get("_accounts_receivable_raw")
    ii    = raw.get("_interest_income_raw")
    ie    = raw.get("_interest_expense_raw")
    assets = raw.get("_total_assets_raw")

    ebitda = None
    if oi is not None and dda is not None:
        ebitda = round(oi + dda, 2)

    fcf = None
    if cfo is not None and capex is not None:
        fcf = round(cfo - capex, 2)

    derived: dict[str, float | None] = {}

    # Gross margin %
    derived["gross_margin_pct"] = safe_div(gp, rev) and round(safe_div(gp, rev) * 100, 2)

    # Operating margin %
    derived["operating_margin_pct"] = safe_div(oi, rev) and round(safe_div(oi, rev) * 100, 2)

    # EBITDA margin %
    derived["ebitda_margin_pct"] = safe_div(ebitda, rev) and round(safe_div(ebitda, rev) * 100, 2)

    # Debt / EBITDA
    derived["debt_ebitda"] = safe_div(debt, ebitda)

    # Return on equity %
    derived["return_on_equity"] = safe_div(ni, eq) and round(safe_div(ni, eq) * 100, 2)

    # FCF conversion (FCF / EBITDA)
    derived["fcf_conversion_rate"] = safe_div(fcf, ebitda) and round(safe_div(fcf, ebitda) * 100, 2)

    # FCF yield — needs market cap (not available from EDGAR alone); skip, leave None
    derived["fcf_yield_pct"] = None

    # Days Sales Outstanding (AR / Revenue * 365)
    if ar is not None and rev is not None and rev > 0:
        derived["days_sales_outstanding"] = round((ar / rev) * 365, 1)

    # Net interest margin (banks only)
    if ii is not None and assets is not None and assets > 0:
        nim = (ii - (ie or 0)) / assets * 100
        derived["net_interest_margin"] = round(nim, 4)

    # Efficiency ratio (banks) = non-interest expense / revenue
    # (non-interest expense not directly available in standard XBRL map; skip)

    return {k: v for k, v in derived.items() if v is not None}


# ─────────────────────────────────────────────────────────────────────────────
# EDGAR client
# ─────────────────────────────────────────────────────────────────────────────

class EdgarClient:
    def __init__(self, client: httpx.AsyncClient):
        self.client = client

    async def _get(self, url: str) -> Any:
        async with _SEM:
            r = await self.client.get(url, headers=HEADERS, timeout=30)
            r.raise_for_status()
            await asyncio.sleep(0.12)   # ~8 req/sec, stay under 10
            return r.json()

    async def company_facts(self, cik: str) -> dict:
        """All XBRL facts for a company — one large JSON blob."""
        url = COMPANY_FACTS_URL.format(base=EDGAR_BASE, cik=cik.zfill(10))
        return await self._get(url)

    async def submissions(self, cik: str) -> dict:
        """Filing history for a company."""
        url = SUBMISSIONS_URL.format(base=EDGAR_BASE, cik=cik.zfill(10))
        return await self._get(url)

    async def search_company(self, ticker: str) -> dict | None:
        """Look up CIK by ticker using EDGAR full-text search."""
        url = f"https://efts.sec.gov/LATEST/search-index?q=%22{ticker}%22&dateRange=custom&startdt=2020-01-01&forms=10-K"
        try:
            data = await self._get(url)
            hits = data.get("hits", {}).get("hits", [])
            if hits:
                return hits[0].get("_source", {})
        except Exception:
            pass
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Extractor: pulls specific XBRL tags from company_facts blob
# ─────────────────────────────────────────────────────────────────────────────

def _label_to_period(label: str, end: str) -> str:
    """Convert EDGAR period strings to our format: '2024-Q3' or '2024-FY'."""
    try:
        d = datetime.strptime(end, "%Y-%m-%d").date()
        month = d.month
        if label.startswith("CY") and len(label) == 6:
            return f"{label[2:]}-FY"
        q = (month - 1) // 3 + 1
        return f"{d.year}-Q{q}"
    except Exception:
        return end[:7]


def extract_xbrl_values(
    facts: dict,
    tag_map: list[dict],
    form_filter: set[str] | None = None,
    since_date: date | None = None,
) -> list[dict]:
    """
    Returns list of:
    { db_metric_name, value, period, observation_date, form_type }
    """
    us_gaap = facts.get("facts", {}).get("us-gaap", {})
    dei     = facts.get("facts", {}).get("dei", {})
    results = []

    for entry in tag_map:
        taxonomy_data = us_gaap if entry["taxonomy"] == "us-gaap" else dei
        tag_data = taxonomy_data.get(entry["tag"])
        if not tag_data:
            continue

        units_dict = tag_data.get("units", {})
        # Prefer USD for financial values, shares for share counts
        unit_values = units_dict.get("USD") or units_dict.get("shares") or []
        if not unit_values:
            continue

        for obs in unit_values:
            form = obs.get("form", "")
            if form_filter and form not in form_filter:
                continue
            if form not in (entry.get("form_types") or ["10-K", "10-Q"]):
                continue

            end_str = obs.get("end", "")
            if not end_str:
                continue

            try:
                obs_date = datetime.strptime(end_str, "%Y-%m-%d").date()
            except ValueError:
                continue

            if since_date and obs_date < since_date:
                continue

            raw_val = obs.get("val")
            if raw_val is None:
                continue

            transformed = entry["transform"](raw_val, units_dict, form)
            if transformed is None:
                continue

            period = _label_to_period(obs.get("accn", ""), end_str)

            results.append({
                "db_metric_name":   entry["db_metric_name"],
                "value":            transformed,
                "period":           period,
                "observation_date": obs_date,
                "form_type":        form,
                "accession":        obs.get("accn"),
            })

    return results


# ─────────────────────────────────────────────────────────────────────────────
# DB writer
# ─────────────────────────────────────────────────────────────────────────────

async def upsert_company(db: asyncpg.Connection, info: dict) -> int:
    """Insert or update company record. Returns company_id."""
    row = await db.fetchrow(
        """
        INSERT INTO companies (name, ticker, cik, sector_name, hq_state, hq_city,
                               sic_code, exchange, is_public)
        VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
        ON CONFLICT (cik) DO UPDATE SET
            name        = EXCLUDED.name,
            ticker      = COALESCE(EXCLUDED.ticker, companies.ticker),
            sector_name = EXCLUDED.sector_name,
            hq_state    = COALESCE(EXCLUDED.hq_state, companies.hq_state),
            sic_code    = COALESCE(EXCLUDED.sic_code, companies.sic_code),
            updated_at  = NOW()
        RETURNING id
        """,
        info.get("name"),
        info.get("ticker"),
        info.get("cik"),
        info.get("sector_name", "Unknown"),
        info.get("hq_state"),
        info.get("hq_city"),
        info.get("sic_code"),
        info.get("exchange"),
        True,
    )
    return row["id"]


async def upsert_metrics(
    db: asyncpg.Connection,
    company_id: int,
    raw_observations: list[dict],
    derived: dict[str, float],
    observation_date: date,
    period: str,
    filing_id: int | None = None,
) -> int:
    """Upsert all raw + derived metrics. Returns row count."""
    rows_written = 0

    # Write raw observations (internal _prefixed keys)
    for obs in raw_observations:
        await db.execute(
            """
            INSERT INTO company_metrics
                (company_id, db_metric_name, value, period, observation_date, source, filing_id)
            VALUES ($1,$2,$3,$4,$5,'edgar',$6)
            ON CONFLICT DO NOTHING
            """,
            company_id,
            obs["db_metric_name"],
            obs["value"],
            obs["period"],
            obs["observation_date"],
            filing_id,
        )
        rows_written += 1

    # Write derived metrics
    for metric_name, value in derived.items():
        await db.execute(
            """
            INSERT INTO company_metrics
                (company_id, db_metric_name, value, period, observation_date, source)
            VALUES ($1,$2,$3,$4,$5,'edgar_derived')
            ON CONFLICT DO NOTHING
            """,
            company_id,
            metric_name,
            value,
            period,
            observation_date,
        )
        rows_written += 1

    return rows_written


# ─────────────────────────────────────────────────────────────────────────────
# SIC code → sector_name mapping
# ─────────────────────────────────────────────────────────────────────────────

SIC_SECTOR_MAP = {
    # Technology
    range(3570, 3580): "Technology", range(3670, 3680): "Technology",
    range(7370, 7380): "Technology", range(3660, 3670): "Technology",
    # Financial Services
    range(6000, 6100): "Financial Services", range(6100, 6200): "Financial Services",
    range(6200, 6300): "Financial Services", range(6710, 6720): "Financial Services",
    # Healthcare
    range(2830, 2840): "Healthcare", range(5047, 5048): "Healthcare",
    range(8000, 8100): "Healthcare", range(8060, 8070): "Healthcare",
    # Energy
    range(1310, 1390): "Energy", range(2910, 2920): "Energy",
    range(4910, 4940): "Utilities", range(4940, 4960): "Utilities",
    # Consumer & Retail
    range(5200, 5700): "Consumer & Retail", range(5700, 5800): "Consumer & Retail",
    range(5900, 6000): "Consumer & Retail",
    # Industrials
    range(3400, 3600): "Industrials & Manufacturing",
    range(3600, 3670): "Industrials & Manufacturing",
    range(3710, 3720): "Industrials & Manufacturing",
    # Real Estate
    range(6500, 6600): "Real Estate", range(6512, 6513): "Real Estate",
    range(6798, 6799): "Real Estate",
}


def sic_to_sector(sic: str | None) -> str:
    if not sic:
        return "Unknown"
    try:
        sic_int = int(sic)
        for rng, sector in SIC_SECTOR_MAP.items():
            if sic_int in rng:
                return sector
    except (ValueError, TypeError):
        pass
    return "Unknown"


# ─────────────────────────────────────────────────────────────────────────────
# Main ingestion function
# ─────────────────────────────────────────────────────────────────────────────

async def ingest_company(
    db: asyncpg.Connection,
    cik: str,
    sector_override: str | None = None,
    since_date: date | None = None,
) -> dict:
    """
    Full ingestion pipeline for one company identified by CIK.
    1. Fetch company_facts from EDGAR
    2. Extract XBRL raw values
    3. Compute derived metrics
    4. Upsert to DB
    5. Re-run health score computation

    Returns summary dict.
    """
    if since_date is None:
        from datetime import timedelta
        since_date = date(2015, 1, 1)   # default: 10 years

    async with httpx.AsyncClient() as client:
        edgar = EdgarClient(client)
        logger.info(f"Fetching EDGAR facts for CIK {cik}…")

        # Pull metadata
        submissions = await edgar.submissions(cik)
        entity_name = submissions.get("name", "Unknown")
        sic = submissions.get("sic")
        sector_name = sector_override or sic_to_sector(sic)
        ticker = (submissions.get("tickers") or [None])[0]
        exchange = (submissions.get("exchanges") or [None])[0]
        state_of_inc = submissions.get("stateOfIncorporation")
        city = submissions.get("addresses", {}).get("business", {}).get("city")

        company_info = {
            "name": entity_name,
            "ticker": ticker,
            "cik": cik.zfill(10),
            "sector_name": sector_name,
            "hq_state": state_of_inc,
            "hq_city": city,
            "sic_code": sic,
            "exchange": exchange,
        }

        company_id = await upsert_company(db, company_info)
        logger.info(f"  company_id={company_id}  name={entity_name}  sector={sector_name}")

        # Pull XBRL facts
        facts = await edgar.company_facts(cik)

        # Extract raw observations
        raw_obs = extract_xbrl_values(
            facts,
            XBRL_MAP,
            form_filter={"10-K", "10-Q"},
            since_date=since_date,
        )
        logger.info(f"  Extracted {len(raw_obs)} raw XBRL observations")

        # Group by period for derived metric computation
        periods: dict[str, dict] = {}
        for obs in raw_obs:
            key = obs["period"]
            if key not in periods:
                periods[key] = {
                    "raw_obs": [],
                    "observation_date": obs["observation_date"],
                    "raw_values": {},
                }
            periods[key]["raw_obs"].append(obs)
            # Use latest observation per metric per period
            if obs["db_metric_name"] not in periods[key]["raw_values"]:
                periods[key]["raw_values"][obs["db_metric_name"]] = obs["value"]

        total_rows = 0
        for period_key, pdata in periods.items():
            derived = derive_metrics(pdata["raw_values"])
            rows = await upsert_metrics(
                db,
                company_id,
                pdata["raw_obs"],
                derived,
                pdata["observation_date"],
                period_key,
            )
            total_rows += rows

        # Recompute health scores for this company
        await db.execute(
            "DELETE FROM company_health_scores WHERE company_id = $1", company_id
        )
        await db.execute("SELECT recompute_company_health_scores()")

        logger.info(f"  Wrote {total_rows} metric rows for {entity_name}")
        return {
            "company_id": company_id,
            "name": entity_name,
            "cik": cik,
            "sector_name": sector_name,
            "periods_processed": len(periods),
            "rows_written": total_rows,
        }


# ─────────────────────────────────────────────────────────────────────────────
# Batch ingestion — a list of CIKs or tickers
# ─────────────────────────────────────────────────────────────────────────────

async def ingest_batch(
    db: asyncpg.Connection,
    ciks: list[str],
    sector_override: str | None = None,
    since_date: date | None = None,
    concurrency: int = 3,
) -> list[dict]:
    sem = asyncio.Semaphore(concurrency)
    results = []

    async def _one(cik: str):
        async with sem:
            try:
                result = await ingest_company(db, cik, sector_override, since_date)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed CIK {cik}: {e}")
                results.append({"cik": cik, "error": str(e)})

    await asyncio.gather(*[_one(cik) for cik in ciks])
    return results


# ─────────────────────────────────────────────────────────────────────────────
# Scheduler integration — called by APScheduler
# ─────────────────────────────────────────────────────────────────────────────

async def refresh_all_companies(db: asyncpg.Connection) -> dict:
    """
    Refresh latest quarter for all tracked companies.
    Designed to run weekly via APScheduler.
    """
    from datetime import timedelta
    since = date.today() - timedelta(days=120)  # last ~1 quarter

    ciks = await db.fetch(
        "SELECT cik FROM companies WHERE cik IS NOT NULL AND is_public = TRUE ORDER BY name"
    )
    if not ciks:
        return {"message": "No companies to refresh", "count": 0}

    results = await ingest_batch(db, [r["cik"] for r in ciks], since_date=since)
    ok = [r for r in results if "error" not in r]
    err = [r for r in results if "error" in r]
    return {"refreshed": len(ok), "errors": len(err), "details": results}


# ─────────────────────────────────────────────────────────────────────────────
# CLI entry point
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse
    import os

    logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")

    parser = argparse.ArgumentParser(description="Ingest a company from EDGAR")
    parser.add_argument("--cik",    help="SEC CIK number")
    parser.add_argument("--ticker", help="Ticker symbol (looks up CIK)")
    parser.add_argument("--sector", help="Override sector name")
    args = parser.parse_args()

    async def _main():
        dsn = os.environ["DATABASE_URL"]
        conn = await asyncpg.connect(dsn)
        try:
            cik = args.cik
            if not cik and args.ticker:
                async with httpx.AsyncClient() as c:
                    edgar = EdgarClient(c)
                    data = await edgar.search_company(args.ticker)
                    if data:
                        cik = data.get("file_num", "").replace("0001", "")
                if not cik:
                    raise SystemExit(f"Could not find CIK for ticker {args.ticker}")

            result = await ingest_company(conn, cik, sector_override=args.sector)
            print(json.dumps(result, indent=2, default=str))
        finally:
            await conn.close()

    asyncio.run(_main())
