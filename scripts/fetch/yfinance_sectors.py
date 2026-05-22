"""Fetch sector ETF daily prices as market health proxies.

Run daily at 6:30am MT after market open data is available.
Idempotent — ON CONFLICT DO NOTHING prevents duplication.

Usage:
    python scripts/fetch/yfinance_sectors.py
"""
import asyncio
import os
import sys
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from scripts.fetch._db import get_conn, upsert_etf_signal

# ETF ticker → (sector_tag, display_name)
ETF_SECTOR_MAP = {
    "XLK":  ("Technology & SaaS / AI",         "Technology Select Sector SPDR ETF"),
    "XLV":  ("Healthcare & Health Tech",        "Health Care Select Sector SPDR ETF"),
    "XLF":  ("Financial Services & FinTech",    "Financial Select Sector SPDR ETF"),
    "XLE":  ("Energy",                          "Energy Select Sector SPDR ETF"),
    "XLI":  ("Manufacturing & Industrial",      "Industrial Select Sector SPDR ETF"),
    "XLC":  ("Media, Entertainment & Marketing","Communication Services SPDR ETF"),
    "XLRE": ("Real Estate & Construction",      "Real Estate Select Sector SPDR ETF"),
    "XLB":  ("Manufacturing & Industrial",      "Materials Select Sector SPDR ETF"),
    "XLP":  ("Retail & E-Commerce",             "Consumer Staples SPDR ETF"),
    "XLY":  ("Retail & E-Commerce",             "Consumer Discretionary SPDR ETF"),
}


def _fetch_ticker_sync(ticker: str, period: str = "5d") -> list[dict]:
    """Synchronous yfinance call — run in executor to avoid blocking."""
    import yfinance as yf
    df = yf.download(ticker, period=period, progress=False, auto_adjust=True)
    if df.empty:
        return []
    rows = []
    prev_close = None
    for ts, row in df.iterrows():
        obs_date = ts.date() if hasattr(ts, "date") else date.fromisoformat(str(ts)[:10])
        close = float(row["Close"].iloc[0]) if hasattr(row["Close"], "iloc") else float(row["Close"])
        change_pct = round((close - prev_close) / prev_close * 100, 4) if prev_close else None
        volume = int(row["Volume"].iloc[0]) if hasattr(row["Volume"], "iloc") else int(row["Volume"])
        rows.append({"date": obs_date, "close": close, "change_pct": change_pct, "volume": volume})
        prev_close = close
    return rows


async def fetch_ticker(ticker: str) -> list[dict]:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, _fetch_ticker_sync, ticker)


async def main() -> None:
    conn = await get_conn()
    total_inserted = 0

    try:
        tasks = {ticker: fetch_ticker(ticker) for ticker in ETF_SECTOR_MAP}
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)

        for ticker, result in zip(tasks.keys(), results):
            sector_tag, display_name = ETF_SECTOR_MAP[ticker]

            if isinstance(result, Exception):
                print(f"[yfinance] ERROR {ticker}: {result}", flush=True)
                continue

            inserted = 0
            for row in result:
                ok = await upsert_etf_signal(
                    conn,
                    series_id=ticker,
                    sector_tag=sector_tag,
                    title=f"{display_name} — {ticker}",
                    raw_value=row["close"],
                    observation_date=row["date"],
                    metadata_json={
                        "change_pct": row.get("change_pct"),
                        "volume": row.get("volume"),
                    },
                )
                if ok:
                    inserted += 1

            total_inserted += inserted
            print(f"[yfinance] {ticker}: {len(result)} days fetched, {inserted} new rows", flush=True)

    finally:
        await conn.close()

    print(f"[yfinance] Done. Total new signals inserted: {total_inserted}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
