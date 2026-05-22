#!/usr/bin/env python3
"""
Idempotent seed script for market-intelligence-db.
Parses data/seed.json and upserts all records.
Run: python scripts/seed.py [--dry-run]
"""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://market_user:changeme@localhost:5432/market_intelligence",
)

SEED_FILE = Path(__file__).parent.parent / "data" / "seed.json"
DRY_RUN = "--dry-run" in sys.argv


async def upsert(session, sql: str, rows: list[dict], table: str) -> int:
    if not rows:
        return 0
    if DRY_RUN:
        print(f"[dry-run] {table}: would upsert {len(rows)} rows")
        return len(rows)
    await session.execute(text(sql), rows)
    return len(rows)


async def seed():
    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))
    engine = create_async_engine(DATABASE_URL, echo=False)
    Session = async_sessionmaker(engine, expire_on_commit=False)
    counts = {}

    async with Session() as session:
        async with session.begin():

            counts["geographic_layers"] = await upsert(session, """
                INSERT INTO geographic_layers (id, name, description)
                VALUES (:id, :name, :description)
                ON CONFLICT (id) DO UPDATE SET
                    name = EXCLUDED.name,
                    description = EXCLUDED.description
            """, data["geographic_layers"], "geographic_layers")

            counts["macro_metrics"] = await upsert(session, """
                INSERT INTO macro_metrics (id, geo_layer_id, metric_name, value, unit, year, source_url, is_dated)
                VALUES (:id, :geo_layer_id, :metric_name, :value, :unit, :year, :source_url, :is_dated)
                ON CONFLICT (id) DO UPDATE SET
                    geo_layer_id = EXCLUDED.geo_layer_id,
                    metric_name  = EXCLUDED.metric_name,
                    value        = EXCLUDED.value,
                    unit         = EXCLUDED.unit,
                    year         = EXCLUDED.year,
                    source_url   = EXCLUDED.source_url,
                    is_dated     = EXCLUDED.is_dated
            """, data["macro_metrics"], "macro_metrics")

            sectors = [{**r, "source_notes": r.get("source_notes")} for r in data["industry_sectors"]]
            counts["industry_sectors"] = await upsert(session, """
                INSERT INTO industry_sectors
                    (id, geo_layer_id, sector_name, market_size, market_size_unit,
                     growth_rate, growth_rate_period, trend_1, trend_2, trend_3, source_notes)
                VALUES
                    (:id, :geo_layer_id, :sector_name, :market_size, :market_size_unit,
                     :growth_rate, :growth_rate_period, :trend_1, :trend_2, :trend_3, :source_notes)
                ON CONFLICT (id) DO UPDATE SET
                    geo_layer_id       = EXCLUDED.geo_layer_id,
                    sector_name        = EXCLUDED.sector_name,
                    market_size        = EXCLUDED.market_size,
                    market_size_unit   = EXCLUDED.market_size_unit,
                    growth_rate        = EXCLUDED.growth_rate,
                    growth_rate_period = EXCLUDED.growth_rate_period,
                    trend_1            = EXCLUDED.trend_1,
                    trend_2            = EXCLUDED.trend_2,
                    trend_3            = EXCLUDED.trend_3,
                    source_notes       = EXCLUDED.source_notes
            """, sectors, "industry_sectors")

            counts["market_dynamics"] = await upsert(session, """
                INSERT INTO market_dynamics (id, geo_layer_id, type, description, time_horizon)
                VALUES (:id, :geo_layer_id, :type, :description, :time_horizon)
                ON CONFLICT (id) DO UPDATE SET
                    geo_layer_id = EXCLUDED.geo_layer_id,
                    type         = EXCLUDED.type,
                    description  = EXCLUDED.description,
                    time_horizon = EXCLUDED.time_horizon
            """, data["market_dynamics"], "market_dynamics")

            counts["sales_corridors"] = await upsert(session, """
                INSERT INTO sales_corridors
                    (id, corridor_name, dominant_sectors, competitive_intensity, entry_tactics, notes)
                VALUES
                    (:id, :corridor_name, :dominant_sectors, :competitive_intensity, :entry_tactics, :notes)
                ON CONFLICT (id) DO UPDATE SET
                    corridor_name         = EXCLUDED.corridor_name,
                    dominant_sectors      = EXCLUDED.dominant_sectors,
                    competitive_intensity = EXCLUDED.competitive_intensity,
                    entry_tactics         = EXCLUDED.entry_tactics,
                    notes                 = EXCLUDED.notes
            """, data["sales_corridors"], "sales_corridors")

            counts["anchor_employers"] = await upsert(session, """
                INSERT INTO anchor_employers (id, employer_name, industry, corridor_id, notes)
                VALUES (:id, :employer_name, :industry, :corridor_id, :notes)
                ON CONFLICT (id) DO UPDATE SET
                    employer_name = EXCLUDED.employer_name,
                    industry      = EXCLUDED.industry,
                    corridor_id   = EXCLUDED.corridor_id,
                    notes         = EXCLUDED.notes
            """, data["anchor_employers"], "anchor_employers")

            counts["so_what_insights"] = await upsert(session, """
                INSERT INTO so_what_insights (id, geo_layer_id, insight_text, category)
                VALUES (:id, :geo_layer_id, :insight_text, :category)
                ON CONFLICT (id) DO UPDATE SET
                    geo_layer_id = EXCLUDED.geo_layer_id,
                    insight_text = EXCLUDED.insight_text,
                    category     = EXCLUDED.category
            """, data["so_what_insights"], "so_what_insights")

            sources = [{**r, "publisher": r.get("publisher")} for r in data["sources"]]
            counts["sources"] = await upsert(session, """
                INSERT INTO sources (id, title, url, publisher)
                VALUES (:id, :title, :url, :publisher)
                ON CONFLICT (id) DO UPDATE SET
                    title     = EXCLUDED.title,
                    url       = EXCLUDED.url,
                    publisher = EXCLUDED.publisher
            """, sources, "sources")

    await engine.dispose()

    for table, count in counts.items():
        print(f"[seed] {table}: {count} upserted")
    print("[seed] Done.")


if __name__ == "__main__":
    asyncio.run(seed())
