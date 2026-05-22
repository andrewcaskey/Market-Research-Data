from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.database import get_db
from app.models.geographic_layer import GeographicLayer
from app.models.macro_metric import MacroMetric
from app.models.industry_sector import IndustrySector
from app.models.market_dynamic import MarketDynamic
from app.models.so_what_insight import SoWhatInsight
from app import schemas

router = APIRouter(prefix="/layers", tags=["layers"])


@router.get("", response_model=list[schemas.GeographicLayerOut])
async def list_layers(db: AsyncSession = Depends(get_db)):
    """List all geographic layers."""
    result = await db.execute(select(GeographicLayer).order_by(GeographicLayer.id))
    return result.scalars().all()


@router.get("/{layer_id}/metrics", response_model=list[schemas.MacroMetricOut])
async def get_layer_metrics(
    layer_id: int,
    dated: Optional[bool] = Query(None, description="Filter by is_dated flag"),
    db: AsyncSession = Depends(get_db),
):
    """Macro metrics for a geographic layer. Use ?dated=false to exclude outdated records."""
    await _require_layer(layer_id, db)
    q = select(MacroMetric).where(MacroMetric.geo_layer_id == layer_id)
    if dated is not None:
        q = q.where(MacroMetric.is_dated == dated)
    result = await db.execute(q.order_by(MacroMetric.id))
    return result.scalars().all()


@router.get("/{layer_id}/sectors", response_model=list[schemas.IndustrySectorOut])
async def get_layer_sectors(layer_id: int, db: AsyncSession = Depends(get_db)):
    """Industry sector breakdowns for a geographic layer."""
    await _require_layer(layer_id, db)
    result = await db.execute(
        select(IndustrySector).where(IndustrySector.geo_layer_id == layer_id).order_by(IndustrySector.id)
    )
    return result.scalars().all()


@router.get("/{layer_id}/dynamics", response_model=list[schemas.MarketDynamicOut])
async def get_layer_dynamics(
    layer_id: int,
    type: Optional[str] = Query(None, description="Filter by type: growth, declining, risk"),
    db: AsyncSession = Depends(get_db),
):
    """Growth, declining, and risk dynamics for a geographic layer."""
    await _require_layer(layer_id, db)
    q = select(MarketDynamic).where(MarketDynamic.geo_layer_id == layer_id)
    if type:
        q = q.where(MarketDynamic.type == type)
    result = await db.execute(q.order_by(MarketDynamic.id))
    return result.scalars().all()


@router.get("/{layer_id}/insights", response_model=list[schemas.SoWhatInsightOut])
async def get_layer_insights(
    layer_id: int,
    category: Optional[str] = Query(None, description="Filter by category: targeting, timing, risk"),
    db: AsyncSession = Depends(get_db),
):
    """So-what insights for B2B sellers for a geographic layer."""
    await _require_layer(layer_id, db)
    q = select(SoWhatInsight).where(SoWhatInsight.geo_layer_id == layer_id)
    if category:
        q = q.where(SoWhatInsight.category == category)
    result = await db.execute(q.order_by(SoWhatInsight.id))
    return result.scalars().all()


async def _require_layer(layer_id: int, db: AsyncSession) -> GeographicLayer:
    result = await db.execute(select(GeographicLayer).where(GeographicLayer.id == layer_id))
    layer = result.scalar_one_or_none()
    if not layer:
        raise HTTPException(status_code=404, detail=f"Geographic layer {layer_id} not found")
    return layer
