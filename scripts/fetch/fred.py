"""Fetch FRED economic series and store as market_signals.

Run daily at 6:00am MT. Idempotent — ON CONFLICT DO NOTHING prevents duplication.

Usage:
    python scripts/fetch/fred.py
"""
import asyncio
import os
import sys
from datetime import date, datetime

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from scripts.fetch._db import get_conn, upsert_numeric_signal

FRED_BASE = "https://api.stlouisfed.org/fred/series/observations"

# (series_id, display_title, geo_tag, sector_tag)
SERIES_CONFIG = [
    ("GDPC1",    "Real GDP (Chained 2017 $B)",         "us",    None),
    ("CPIAUCSL", "CPI All Urban Consumers",             "us",    None),
    ("UNRATE",   "US Unemployment Rate (%)",            "us",    None),
    ("FEDFUNDS", "Federal Funds Effective Rate (%)",    "us",    None),
    ("UTNQGSP",  "Utah GDP (SAAR $M)",                 "utah",  None),
    ("LAUST490000000000003", "Utah Unemployment Rate (%)", "utah", None),
]


async def fetch_series(series_id: str, api_key: str, limit: int = 24) -> list[dict]:
    params = {
        "series_id": series_id,
        "file_type": "json",
        "sort_order": "desc",
        "limit": str(limit),
    }
    if api_key:
        params["api_key"] = api_key

    async with httpx.AsyncClient(timeout=20) as client:
        resp = await client.get(FRED_BASE, params=params)
        resp.raise_for_status()
        data = resp.json()

    observations = []
    for obs in data.get("observations", []):
        if obs.get("value") == ".":
            continue
        try:
            observations.append({
                "date": datetime.strptime(obs["date"], "%Y-%m-%d").date(),
                "value": float(obs["value"]),
            })
        except (ValueError, KeyError):
            continue
    return observations


async def main() -> None:
    api_key = os.environ.get("FRED_API_KEY", "")
    if not api_key:
        print(
            "[fred] ERROR: FRED_API_KEY is not set.\n"
            "       Get a free key at https://fred.stlouisfed.org/docs/api/api_key.html\n"
            "       Then add FRED_API_KEY=your_key to .env and restart the scheduler.",
            flush=True,
        )
        return

    conn = await get_conn()
    total_inserted = 0

    try:
        for series_id, title, geo_tag, sector_tag in SERIES_CONFIG:
            try:
                observations = await fetch_series(series_id, api_key)
            except Exception as exc:
                print(f"[fred] ERROR fetching {series_id}: {exc}", flush=True)
                continue

            inserted = 0
            for obs in observations:
                ok = await upsert_numeric_signal(
                    conn,
                    source="fred",
                    series_id=series_id,
                    sector_tag=sector_tag,
                    geo_tag=geo_tag,
                    title=title,
                    raw_value=obs["value"],
                    observation_date=obs["date"],
                )
                if ok:
                    inserted += 1

            total_inserted += inserted
            print(f"[fred] {series_id}: {len(observations)} obs fetched, {inserted} new rows", flush=True)

    finally:
        await conn.close()

    print(f"[fred] Done. Total new signals inserted: {total_inserted}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
