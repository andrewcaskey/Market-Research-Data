from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.industry_sector import IndustrySector
from app import schemas

router = APIRouter(prefix="/sectors", tags=["sectors"])


@router.get("/compare", response_model=list[schemas.IndustrySectorOut])
async def compare_sector(
    name: str = Query(..., description="Sector name to compare across all layers (partial match)"),
    db: AsyncSession = Depends(get_db),
):
    """Compare a sector across all geographic layers by name (case-insensitive partial match)."""
    result = await db.execute(
        select(IndustrySector)
        .where(IndustrySector.sector_name.ilike(f"%{name}%"))
        .order_by(IndustrySector.geo_layer_id, IndustrySector.id)
    )
    return result.scalars().all()
