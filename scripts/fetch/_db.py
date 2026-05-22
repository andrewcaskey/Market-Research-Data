"""Shared asyncpg helpers for fetcher scripts."""
import asyncio
import json
import os
from datetime import date

import asyncpg


def _get_dsn() -> str:
    url = os.environ.get(
        "DATABASE_URL",
        "postgresql+asyncpg://market_user:changeme@localhost:5433/market_intelligence",
    )
    # asyncpg wants postgresql:// not postgresql+asyncpg://
    return url.replace("postgresql+asyncpg://", "postgresql://")


async def get_conn() -> asyncpg.Connection:
    return await asyncpg.connect(_get_dsn())


async def upsert_numeric_signal(
    conn: asyncpg.Connection,
    *,
    source: str,
    series_id: str,
    sector_tag: str | None,
    geo_tag: str | None,
    title: str,
    raw_value: float | None,
    observation_date: date,
    metadata_json: dict | None = None,
) -> bool:
    """Insert a numeric signal (FRED/ETF). Returns True if a new row was inserted."""
    row = await conn.fetchrow(
        """
        INSERT INTO market_signals
            (source, signal_type, series_id, sector_tag, geo_tag, title,
             raw_value, observation_date, metadata_json)
        VALUES ($1, 'economic', $2, $3, $4, $5, $6, $7, $8)
        ON CONFLICT DO NOTHING
        RETURNING id
        """,
        source, series_id, sector_tag, geo_tag, title,
        raw_value, observation_date,
        json.dumps(metadata_json) if metadata_json is not None else None,
    )
    return row is not None


async def upsert_etf_signal(
    conn: asyncpg.Connection,
    *,
    series_id: str,
    sector_tag: str | None,
    title: str,
    raw_value: float | None,
    observation_date: date,
    metadata_json: dict | None = None,
) -> bool:
    """Insert a sector ETF price signal. Returns True if a new row was inserted."""
    row = await conn.fetchrow(
        """
        INSERT INTO market_signals
            (source, signal_type, series_id, sector_tag, geo_tag, title,
             raw_value, observation_date, metadata_json)
        VALUES ('yfinance', 'sector_etf', $1, $2, 'us', $3, $4, $5, $6)
        ON CONFLICT DO NOTHING
        RETURNING id
        """,
        series_id, sector_tag, title, raw_value, observation_date,
        json.dumps(metadata_json) if metadata_json is not None else None,
    )
    return row is not None


async def upsert_funding_signal(
    conn: asyncpg.Connection,
    *,
    source: str,
    sector_tag: str | None,
    geo_tag: str | None,
    title: str,
    text_content: str | None,
    source_url: str,
    observation_date: date,
    metadata_json: dict | None = None,
) -> bool:
    """Insert a startup funding announcement signal. Returns True if a new row was inserted."""
    row = await conn.fetchrow(
        """
        INSERT INTO market_signals
            (source, signal_type, sector_tag, geo_tag, title,
             text_content, source_url, observation_date, metadata_json)
        VALUES ($1, 'funding_round', $2, $3, $4, $5, $6, $7, $8)
        ON CONFLICT DO NOTHING
        RETURNING id
        """,
        source, sector_tag, geo_tag, title, text_content, source_url, observation_date,
        json.dumps(metadata_json) if metadata_json is not None else None,
    )
    return row is not None


async def upsert_news_signal(
    conn: asyncpg.Connection,
    *,
    source: str,
    sector_tag: str | None,
    geo_tag: str | None,
    title: str,
    text_content: str | None,
    source_url: str,
    observation_date: date,
) -> bool:
    """Insert a news signal. Returns True if a new row was inserted."""
    row = await conn.fetchrow(
        """
        INSERT INTO market_signals
            (source, signal_type, sector_tag, geo_tag, title,
             text_content, source_url, observation_date)
        VALUES ($1, 'news', $2, $3, $4, $5, $6, $7)
        ON CONFLICT DO NOTHING
        RETURNING id
        """,
        source, sector_tag, geo_tag, title, text_content, source_url, observation_date,
    )
    return row is not None
