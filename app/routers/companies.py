"""
app/routers/companies.py

Company endpoints — list, detail, history, peers, and EDGAR ingest trigger.
"""
import logging
from datetime import date, timedelta
from typing import Literal, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/companies", tags=["companies"])

RANGE_DELTAS = {
    "1y":  timedelta(days=365),
    "3y":  timedelta(days=365 * 3),
    "10y": timedelta(days=365 * 10),
}


# ─────────────────────────────────────────────────────────────────────────────
# Pydantic models
# ─────────────────────────────────────────────────────────────────────────────

class IngestRequest(BaseModel):
    cik: Optional[str] = None
    ticker: Optional[str] = None
    sector_override: Optional[str] = None


# ─────────────────────────────────────────────────────────────────────────────
# GET /companies
# ─────────────────────────────────────────────────────────────────────────────

@router.get("")
async def list_companies(
    sector:  Optional[str] = Query(None),
    state:   Optional[str] = Query(None),
    score:   Optional[str] = Query(None),
    q:       Optional[str] = Query(None),
    limit:   int           = Query(50, ge=1, le=200),
    offset:  int           = Query(0, ge=0),
    db: AsyncSession       = Depends(get_db),
):
    """List companies with optional filters. Sorted by health_pct descending."""
    conditions = ["1=1"]
    params: dict = {"limit": limit, "offset": offset}

    if sector:
        conditions.append("LOWER(sector_name) LIKE LOWER(:sector)")
        params["sector"] = f"%{sector}%"
    if state:
        conditions.append("LOWER(hq_state) = LOWER(:state)")
        params["state"] = state
    if score:
        conditions.append("overall_score = :score")
        params["score"] = score
    if q:
        conditions.append("company_name ILIKE :q")
        params["q"] = f"%{q}%"

    where = " AND ".join(conditions)
    result = await db.execute(
        text(f"""
            SELECT company_id AS id, company_name AS name, ticker, sector_name,
                   hq_city, hq_state, metrics_tracked, healthy_count, caution_count,
                   risk_count, health_pct, overall_score
            FROM   company_overall_scores
            WHERE  {where}
            ORDER  BY health_pct DESC NULLS LAST, company_name
            LIMIT  :limit OFFSET :offset
        """),
        params,
    )
    rows = result.mappings().all()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────────────────────────────────────────
# GET /companies/{company_id}
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/{company_id}")
async def get_company(
    company_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Company detail with all scored metrics."""
    result = await db.execute(
        text("""
            SELECT c.id, c.name, c.ticker, c.cik, c.sector_name, c.hq_city, c.hq_state,
                   c.employee_count, c.founded_year, c.description, c.website,
                   c.exchange, c.sic_code,
                   COALESCE(cos.overall_score, 'unknown') AS overall_score,
                   cos.health_pct
            FROM   companies c
            LEFT   JOIN company_overall_scores cos ON cos.company_id = c.id
            WHERE  c.id = :id
        """),
        {"id": company_id},
    )
    company = result.mappings().first()
    if not company:
        raise HTTPException(404, f"Company {company_id} not found")

    metrics_result = await db.execute(
        text("""
            SELECT hs.db_metric_name,
                   COALESCE(r.metric_name, hs.db_metric_name)  AS metric_name,
                   hs.current_value                             AS value,
                   r.unit,
                   hs.score,
                   hs.sector_benchmark_good,
                   hs.sector_benchmark_warn,
                   COALESCE(r.inverted, FALSE)                  AS inverted,
                   hs.period
            FROM   company_health_scores hs
            LEFT   JOIN sector_metrics_reference r
                     ON LOWER(r.sector_name) = LOWER(:sector)
                    AND r.db_metric_name     = hs.db_metric_name
            WHERE  hs.company_id = :id
            ORDER  BY
                CASE hs.score WHEN 'risk' THEN 0 WHEN 'caution' THEN 1 ELSE 2 END,
                r.metric_name NULLS LAST
        """),
        {"id": company_id, "sector": dict(company)["sector_name"]},
    )
    metrics = [dict(m) for m in metrics_result.mappings().all()]

    # Convert Decimal to float for JSON serialization
    for m in metrics:
        for k in ("value", "sector_benchmark_good", "sector_benchmark_warn"):
            if m[k] is not None:
                m[k] = float(m[k])

    return {**dict(company), "metrics": metrics}


# ─────────────────────────────────────────────────────────────────────────────
# GET /companies/{company_id}/history
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/{company_id}/history")
async def company_metric_history(
    company_id: int,
    metric:     str                         = Query(...),
    range:      Literal["1y", "3y", "10y"] = Query("3y"),
    db: AsyncSession                        = Depends(get_db),
):
    """Time-series history for one metric."""
    since = date.today() - RANGE_DELTAS[range]
    result = await db.execute(
        text("""
            SELECT observation_date, value
            FROM   company_metrics
            WHERE  company_id       = :id
              AND  db_metric_name   = :metric
              AND  observation_date >= :since
            ORDER  BY observation_date ASC
        """),
        {"id": company_id, "metric": metric, "since": since},
    )
    rows = result.mappings().all()
    return [
        {
            "date": row["observation_date"].isoformat(),
            "value": float(row["value"]) if row["value"] is not None else None,
        }
        for row in rows
    ]


# ─────────────────────────────────────────────────────────────────────────────
# GET /companies/{company_id}/peers
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/{company_id}/peers")
async def company_peers(
    company_id: int,
    limit:      int          = Query(5, ge=1, le=20),
    db: AsyncSession         = Depends(get_db),
):
    """Other companies in the same sector."""
    sector_result = await db.execute(
        text("SELECT sector_name FROM companies WHERE id = :id"),
        {"id": company_id},
    )
    sector = sector_result.scalar_one_or_none()
    if not sector:
        raise HTTPException(404, "Company not found")

    result = await db.execute(
        text("""
            SELECT company_id AS id, company_name AS name, ticker, sector_name,
                   hq_city, hq_state, metrics_tracked, healthy_count, caution_count,
                   risk_count, health_pct, overall_score
            FROM   company_overall_scores
            WHERE  sector_name = :sector
              AND  company_id  != :id
            ORDER  BY health_pct DESC NULLS LAST
            LIMIT  :limit
        """),
        {"sector": sector, "id": company_id, "limit": limit},
    )
    return [dict(r) for r in result.mappings().all()]


# ─────────────────────────────────────────────────────────────────────────────
# POST /companies/ingest
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/ingest", status_code=202)
async def ingest_company_endpoint(
    req:        IngestRequest,
    background: BackgroundTasks,
):
    """Trigger EDGAR ingestion for a company. Returns 202 immediately."""
    if not req.cik and not req.ticker:
        raise HTTPException(400, "Provide either cik or ticker")

    async def _run():
        import os
        import asyncpg
        import httpx

        try:
            from ingestion.sources.edgar import ingest_company, EdgarClient
        except ImportError as e:
            logger.error(f"[ingest] ImportError: {e}")
            return

        raw_dsn = os.environ.get("DATABASE_URL", "")
        dsn = raw_dsn.replace("postgresql+asyncpg://", "postgresql://").replace("+asyncpg", "")
        logger.info(f"[ingest] Connecting to DB for ingestion")

        try:
            conn = await asyncpg.connect(dsn)
        except Exception as e:
            logger.error(f"[ingest] DB connect failed: {e}")
            return

        try:
            cik = req.cik
            if not cik and req.ticker:
                logger.info(f"[ingest] Resolving ticker {req.ticker} → CIK via EDGAR")
                cik = await _resolve_ticker_to_cik(req.ticker)
                if not cik:
                    logger.error(f"[ingest] Could not resolve ticker {req.ticker} to a CIK")
                    return
                logger.info(f"[ingest] Resolved {req.ticker} → CIK {cik}")

            logger.info(f"[ingest] Starting ingestion for CIK {cik}")
            result = await ingest_company(conn, cik, sector_override=req.sector_override)
            logger.info(f"[ingest] Done: {result}")
        except Exception as e:
            logger.exception(f"[ingest] Ingestion failed for CIK {req.cik or req.ticker}: {e}")
        finally:
            await conn.close()

    background.add_task(_run)
    return {"status": "accepted", "message": "Ingestion started in background"}


_TICKER_MAP_CACHE: dict[str, str] = {}

async def _resolve_ticker_to_cik(ticker: str) -> Optional[str]:
    """
    Resolve a ticker to a CIK using SEC's company_tickers.json.
    Returns zero-padded 10-digit CIK string, or None if not found.
    """
    global _TICKER_MAP_CACHE
    import httpx

    ticker_upper = ticker.upper()

    # Populate cache on first call
    if not _TICKER_MAP_CACHE:
        headers = {"User-Agent": "Market Intelligence Platform market-intelligence@example.com"}
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                r = await client.get(
                    "https://www.sec.gov/files/company_tickers.json",
                    headers=headers,
                )
                r.raise_for_status()
                for entry in r.json().values():
                    t = str(entry.get("ticker", "")).upper()
                    cik = str(entry.get("cik_str", ""))
                    if t and cik:
                        _TICKER_MAP_CACHE[t] = cik.zfill(10)
                logger.info(f"[ingest] Loaded {len(_TICKER_MAP_CACHE)} tickers from SEC company_tickers.json")
        except Exception as e:
            logger.error(f"[ingest] Failed to load company_tickers.json: {e}")

    cik = _TICKER_MAP_CACHE.get(ticker_upper)
    if cik:
        return cik
    logger.error(f"[ingest] Ticker {ticker_upper} not found in SEC company_tickers.json")
    return None


# ─────────────────────────────────────────────────────────────────────────────
# GET /companies/{company_id}/ingest-status  (debug)
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/{company_id}/ingest-status")
async def company_ingest_status(
    company_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Show raw company_metrics rows for debugging ingestion issues."""
    result = await db.execute(
        text("""
            SELECT db_metric_name, COUNT(*) as row_count,
                   MIN(observation_date) as earliest, MAX(observation_date) as latest,
                   source
            FROM   company_metrics
            WHERE  company_id = :id
            GROUP  BY db_metric_name, source
            ORDER  BY source, db_metric_name
        """),
        {"id": company_id},
    )
    rows = result.mappings().all()

    scores_result = await db.execute(
        text("""
            SELECT db_metric_name, score, current_value, sector_benchmark_good, period
            FROM   company_health_scores
            WHERE  company_id = :id
            ORDER  BY score, db_metric_name
        """),
        {"id": company_id},
    )
    scores = scores_result.mappings().all()

    company_result = await db.execute(
        text("SELECT name, sector_name, cik FROM companies WHERE id = :id"),
        {"id": company_id},
    )
    company = company_result.mappings().first()

    return {
        "company": dict(company) if company else None,
        "company_metrics_summary": [dict(r) for r in rows],
        "health_scores": [dict(s) for s in scores],
        "metrics_count": len(rows),
        "health_scores_count": len(scores),
    }
