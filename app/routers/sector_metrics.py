from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import date, timedelta

from app.database import get_db as get_session

router = APIRouter(prefix="/sector-metrics", tags=["sector-metrics"])


def _cutoff(range_: str) -> date:
    today = date.today()
    if range_ == "3y":
        return today.replace(year=today.year - 3)
    if range_ == "10y":
        return today.replace(year=today.year - 10)
    return today.replace(year=today.year - 1)


@router.get("/health")
async def get_health(
    sector: str = Query(...),
    db: AsyncSession = Depends(get_session),
):
    """Latest health scores for all metrics in a sector."""
    result = await db.execute(
        text("""
            SELECT shs.db_metric_name, shs.current_value, shs.score, shs.period, shs.scored_at
            FROM sector_health_scores shs
            WHERE shs.sector_name = :sector
            ORDER BY shs.db_metric_name
        """),
        {"sector": sector},
    )
    rows = result.mappings().all()
    return [dict(r) for r in rows]


@router.get("/history")
async def get_history(
    sector: str = Query(...),
    metric: str = Query(...),
    range: str = Query("1y"),
    db: AsyncSession = Depends(get_session),
):
    """Time-series history for one metric in a sector."""
    cutoff = _cutoff(range)
    result = await db.execute(
        text("""
            SELECT observation_date AS date, value, source
            FROM sector_metric_history
            WHERE sector_name = :sector
              AND db_metric_name = :metric
              AND observation_date >= :cutoff
            ORDER BY observation_date
        """),
        {"sector": sector, "metric": metric, "cutoff": cutoff},
    )
    rows = result.mappings().all()
    return [{"date": str(r["date"]), "value": float(r["value"]) if r["value"] is not None else None, "source": r["source"]} for r in rows]


@router.get("/snapshot")
async def get_snapshot(
    sector: str = Query(...),
    range: str = Query("1y"),
    db: AsyncSession = Depends(get_session),
):
    """Health scores + full history for every metric in a sector."""
    cutoff = _cutoff(range)

    health_result = await db.execute(
        text("""
            SELECT db_metric_name, current_value, score, period, scored_at
            FROM sector_health_scores
            WHERE sector_name = :sector
        """),
        {"sector": sector},
    )
    health = [dict(r) for r in health_result.mappings().all()]

    history_result = await db.execute(
        text("""
            SELECT db_metric_name, observation_date AS date, value
            FROM sector_metric_history
            WHERE sector_name = :sector
              AND observation_date >= :cutoff
            ORDER BY db_metric_name, observation_date
        """),
        {"sector": sector, "cutoff": cutoff},
    )

    history: dict[str, list] = {}
    for row in history_result.mappings().all():
        key = row["db_metric_name"]
        history.setdefault(key, []).append({
            "date": str(row["date"]),
            "value": float(row["value"]) if row["value"] is not None else None,
        })

    return {"health": health, "history": history}


@router.get("/reference")
async def get_reference(
    sector: str | None = Query(None),
    db: AsyncSession = Depends(get_session),
):
    """Reference definitions for metrics (optionally filtered by sector)."""
    if sector:
        result = await db.execute(
            text("SELECT * FROM sector_metrics_reference WHERE sector_name = :sector ORDER BY id"),
            {"sector": sector},
        )
    else:
        result = await db.execute(
            text("SELECT * FROM sector_metrics_reference ORDER BY sector_name, id")
        )
    return [dict(r) for r in result.mappings().all()]
