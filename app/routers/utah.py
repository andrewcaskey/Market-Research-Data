from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.database import get_db
from app.models.sales_corridor import SalesCorridor
from app.models.anchor_employer import AnchorEmployer
from app import schemas

router = APIRouter(prefix="/utah", tags=["utah"])


@router.get("/corridors", response_model=list[schemas.SalesCorridorOut])
async def list_corridors(db: AsyncSession = Depends(get_db)):
    """All Utah sales corridors."""
    result = await db.execute(select(SalesCorridor).order_by(SalesCorridor.id))
    return result.scalars().all()


@router.get("/corridors/{corridor_id}/employers", response_model=list[schemas.AnchorEmployerOut])
async def get_corridor_employers(corridor_id: int, db: AsyncSession = Depends(get_db)):
    """Anchor employers for a specific Utah corridor."""
    result = await db.execute(
        select(AnchorEmployer)
        .where(AnchorEmployer.corridor_id == corridor_id)
        .order_by(AnchorEmployer.id)
    )
    return result.scalars().all()


@router.get("/employers", response_model=list[schemas.AnchorEmployerOut])
async def list_employers(
    corridor: Optional[int] = Query(None, description="Filter by corridor ID"),
    db: AsyncSession = Depends(get_db),
):
    """All Utah anchor employers, optionally filtered by corridor."""
    q = select(AnchorEmployer)
    if corridor is not None:
        q = q.where(AnchorEmployer.corridor_id == corridor)
    result = await db.execute(q.order_by(AnchorEmployer.id))
    return result.scalars().all()
