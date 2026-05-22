from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.database import engine
from app.models import (
    GeographicLayer, MacroMetric, IndustrySector, MarketDynamic,
    SalesCorridor, AnchorEmployer, SoWhatInsight, Source,
)
from app.database import Base
from app.routers import layers, sectors, utah, search, sector_metrics, companies


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="Market Intelligence API",
    description="B2B Market Intelligence Platform — queryable data layer for market research.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(layers.router)
app.include_router(sectors.router)
app.include_router(utah.router)
app.include_router(search.router)
app.include_router(sector_metrics.router)
app.include_router(companies.router)


@app.get("/health", tags=["health"])
async def health():
    """Health check."""
    return {"status": "ok"}
