from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_

from app.database import get_db
from app.models.macro_metric import MacroMetric
from app.models.industry_sector import IndustrySector
from app.models.market_dynamic import MarketDynamic
from app.models.so_what_insight import SoWhatInsight
from app.models.sales_corridor import SalesCorridor
from app.models.anchor_employer import AnchorEmployer
from app import schemas

router = APIRouter(prefix="/search", tags=["search"])


@router.get("", response_model=list[schemas.SearchResult])
async def search(
    q: str = Query(..., min_length=2, description="Search term (min 2 chars)"),
    db: AsyncSession = Depends(get_db),
):
    """Full-text search across all tables (case-insensitive substring match)."""
    results: list[schemas.SearchResult] = []
    term = f"%{q}%"

    # macro_metrics
    rows = await db.execute(
        select(MacroMetric).where(
            or_(MacroMetric.metric_name.ilike(term), MacroMetric.value.ilike(term), MacroMetric.unit.ilike(term))
        )
    )
    for r in rows.scalars().all():
        results.append(schemas.SearchResult(
            table="macro_metrics", id=r.id,
            matched_text=r.metric_name,
            record={"metric_name": r.metric_name, "value": r.value, "unit": r.unit, "year": r.year, "geo_layer_id": r.geo_layer_id},
        ))

    # industry_sectors
    rows = await db.execute(
        select(IndustrySector).where(
            or_(
                IndustrySector.sector_name.ilike(term),
                IndustrySector.trend_1.ilike(term),
                IndustrySector.trend_2.ilike(term),
                IndustrySector.trend_3.ilike(term),
            )
        )
    )
    for r in rows.scalars().all():
        results.append(schemas.SearchResult(
            table="industry_sectors", id=r.id,
            matched_text=r.sector_name,
            record={"sector_name": r.sector_name, "market_size": r.market_size, "growth_rate": r.growth_rate, "geo_layer_id": r.geo_layer_id},
        ))

    # market_dynamics
    rows = await db.execute(
        select(MarketDynamic).where(MarketDynamic.description.ilike(term))
    )
    for r in rows.scalars().all():
        results.append(schemas.SearchResult(
            table="market_dynamics", id=r.id,
            matched_text=r.description,
            record={"type": r.type, "description": r.description, "time_horizon": r.time_horizon, "geo_layer_id": r.geo_layer_id},
        ))

    # so_what_insights
    rows = await db.execute(
        select(SoWhatInsight).where(SoWhatInsight.insight_text.ilike(term))
    )
    for r in rows.scalars().all():
        results.append(schemas.SearchResult(
            table="so_what_insights", id=r.id,
            matched_text=r.insight_text[:100],
            record={"category": r.category, "insight_text": r.insight_text, "geo_layer_id": r.geo_layer_id},
        ))

    # sales_corridors
    rows = await db.execute(
        select(SalesCorridor).where(
            or_(SalesCorridor.corridor_name.ilike(term), SalesCorridor.entry_tactics.ilike(term), SalesCorridor.notes.ilike(term))
        )
    )
    for r in rows.scalars().all():
        results.append(schemas.SearchResult(
            table="sales_corridors", id=r.id,
            matched_text=r.corridor_name,
            record={"corridor_name": r.corridor_name, "competitive_intensity": r.competitive_intensity},
        ))

    # anchor_employers
    rows = await db.execute(
        select(AnchorEmployer).where(
            or_(AnchorEmployer.employer_name.ilike(term), AnchorEmployer.industry.ilike(term), AnchorEmployer.notes.ilike(term))
        )
    )
    for r in rows.scalars().all():
        results.append(schemas.SearchResult(
            table="anchor_employers", id=r.id,
            matched_text=r.employer_name,
            record={"employer_name": r.employer_name, "industry": r.industry, "corridor_id": r.corridor_id},
        ))

    return results
