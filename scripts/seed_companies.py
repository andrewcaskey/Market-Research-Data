"""Batch-ingest ~40 relevant North American public companies via the EDGAR pipeline.

Calls the existing /companies/ingest API endpoint for each ticker.
Idempotent — the ingest endpoint skips companies that already exist.

Usage:
    python scripts/seed_companies.py [--base-url http://localhost:8001]
"""
import asyncio
import sys
import httpx

BASE_URL = "http://api:8000"
for arg in sys.argv[1:]:
    if arg.startswith("--base-url="):
        BASE_URL = arg.split("=", 1)[1]

# Tickers grouped by sector_name (must match sector names in DB)
COMPANIES = [
    # Technology
    ("CRM",  "Technology"),
    ("HUBS", "Technology"),
    ("NOW",  "Technology"),
    ("PLTR", "Technology"),
    ("SNOW", "Technology"),
    ("DDOG", "Technology"),
    ("MDB",  "Technology"),
    ("TTD",  "Technology"),
    # Healthcare
    ("UNH",  "Healthcare"),
    ("VEEV", "Healthcare"),
    ("HQY",  "Healthcare"),   # Utah HQ
    ("DOCS", "Healthcare"),
    # Financial Services
    ("PYPL", "Financial Services"),
    ("AFRM", "Financial Services"),
    ("NCNO", "Financial Services"),
    ("ZION", "Financial Services"),   # Utah HQ
    # Energy
    ("DVN",  "Energy"),
    ("EOG",  "Energy"),
    ("UEC",  "Energy"),
    # Industrials & Manufacturing
    ("ROK",  "Industrials & Manufacturing"),
    ("DHR",  "Industrials & Manufacturing"),
    ("ITT",  "Industrials & Manufacturing"),
    # Real Estate
    ("EXR",  "Real Estate"),   # Utah HQ
    ("CBRE", "Real Estate"),
    # Consumer & Retail
    ("BOOT", "Consumer & Retail"),   # Utah HQ
    ("OLLI", "Consumer & Retail"),
    ("MGNI", "Consumer & Retail"),
    ("DV",   "Consumer & Retail"),
]


async def ingest_one(client: httpx.AsyncClient, ticker: str, sector: str) -> bool:
    try:
        resp = await client.post(
            f"{BASE_URL}/companies/ingest",
            json={"ticker": ticker, "sector_override": sector},
            timeout=120,
        )
        if resp.status_code in (200, 202):
            data = resp.json()
            status = data.get("status", "?")
            print(f"  [{ticker}] {status}", flush=True)
            return True
        else:
            print(f"  [{ticker}] HTTP {resp.status_code}: {resp.text[:120]}", flush=True)
            return False
    except Exception as e:
        print(f"  [{ticker}] ERROR: {e}", flush=True)
        return False


async def main() -> None:
    print(f"[seed_companies] Ingesting {len(COMPANIES)} companies via {BASE_URL} ...", flush=True)
    ok = 0
    async with httpx.AsyncClient() as client:
        for ticker, sector in COMPANIES:
            success = await ingest_one(client, ticker, sector)
            if success:
                ok += 1
            await asyncio.sleep(1.5)  # be gentle with EDGAR rate limits

    print(f"[seed_companies] Done. {ok}/{len(COMPANIES)} companies ingested.", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
