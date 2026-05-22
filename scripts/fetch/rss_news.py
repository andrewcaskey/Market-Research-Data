"""Fetch RSS/Atom feeds and store headlines as market_signals.

Run every 2 hours. Idempotent — duplicate URLs are silently ignored.

Usage:
    python scripts/fetch/rss_news.py
"""
import asyncio
import os
import sys
from datetime import date, datetime, timezone, timedelta

import httpx

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from scripts.fetch._db import get_conn, upsert_news_signal

RSS_FEEDS = [
    {
        "url": "https://techcrunch.com/feed/",
        "name": "TechCrunch",
        "sector_tag": "Technology & SaaS / AI",
        "geo_tag": "global",
    },
    {
        "url": "https://venturebeat.com/feed/",
        "name": "VentureBeat",
        "sector_tag": "Technology & SaaS / AI",
        "geo_tag": "global",
    },
    {
        "url": "https://www.utahbusiness.com/feed/",
        "name": "Utah Business",
        "sector_tag": None,
        "geo_tag": "utah",
    },
    {
        "url": "https://www.modernhealthcare.com/rss/news.rss",
        "name": "Modern Healthcare",
        "sector_tag": "Healthcare & Health Tech",
        "geo_tag": "us",
    },
    {
        "url": "https://www.oilprice.com/rss/main",
        "name": "OilPrice.com",
        "sector_tag": "Energy",
        "geo_tag": "global",
    },
    {
        "url": (
            "https://news.google.com/rss/search"
            "?q=B2B+SaaS+sales+enterprise&hl=en-US&gl=US&ceid=US:en"
        ),
        "name": "Google News B2B",
        "sector_tag": None,
        "geo_tag": "us",
    },
    {
        "url": (
            "https://news.google.com/rss/search"
            "?q=Utah+business+technology+growth&hl=en-US&gl=US&ceid=US:en"
        ),
        "name": "Google News Utah",
        "sector_tag": None,
        "geo_tag": "utah",
    },
    {
        "url": (
            "https://news.google.com/rss/search"
            "?q=AI+enterprise+software+2026&hl=en-US&gl=US&ceid=US:en"
        ),
        "name": "Google News AI Enterprise",
        "sector_tag": "Technology & SaaS / AI",
        "geo_tag": "us",
    },
    {
        "url": (
            "https://news.google.com/rss/search"
            "?q=US+economy+business+market+2026&hl=en-US&gl=US&ceid=US:en"
        ),
        "name": "Google News Economy",
        "sector_tag": None,
        "geo_tag": "us",
    },
]

# Skip articles older than this many hours
MAX_AGE_HOURS = 48


def _parse_feed_sync(content: bytes, feed_cfg: dict) -> list[dict]:
    """Parse RSS/Atom bytes with feedparser. Returns normalized signal dicts."""
    import feedparser

    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_HOURS)
    feed = feedparser.parse(content)
    signals = []

    for entry in feed.entries:
        link = getattr(entry, "link", None)
        title = getattr(entry, "title", None)
        if not link or not title:
            continue

        # Parse publication date
        pub = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
        if pub:
            try:
                pub_dt = datetime(*pub[:6], tzinfo=timezone.utc)
            except Exception:
                pub_dt = datetime.now(timezone.utc)
        else:
            pub_dt = datetime.now(timezone.utc)

        if pub_dt < cutoff:
            continue

        summary = getattr(entry, "summary", "") or ""
        # Strip HTML tags crudely and truncate
        import re
        summary = re.sub(r"<[^>]+>", " ", summary).strip()
        summary = summary[:2000] if len(summary) > 2000 else summary

        signals.append({
            "source": "rss",
            "sector_tag": feed_cfg["sector_tag"],
            "geo_tag": feed_cfg["geo_tag"],
            "title": title[:500],
            "text_content": summary or None,
            "source_url": link,
            "observation_date": pub_dt.date(),
        })

    return signals


async def fetch_feed(client: httpx.AsyncClient, feed_cfg: dict) -> list[dict]:
    try:
        resp = await client.get(feed_cfg["url"], timeout=15, follow_redirects=True)
        resp.raise_for_status()
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, _parse_feed_sync, resp.content, feed_cfg)
    except Exception as exc:
        print(f"[rss] WARN {feed_cfg['name']}: {exc}", flush=True)
        return []


async def main() -> None:
    conn = await get_conn()
    total_inserted = 0
    total_fetched = 0

    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; MarketIntelligence/1.0)"
        }
        async with httpx.AsyncClient(headers=headers) as client:
            results = await asyncio.gather(
                *[fetch_feed(client, cfg) for cfg in RSS_FEEDS],
                return_exceptions=True,
            )

        for cfg, result in zip(RSS_FEEDS, results):
            if isinstance(result, Exception):
                print(f"[rss] ERROR {cfg['name']}: {result}", flush=True)
                continue

            inserted = 0
            for signal in result:
                ok = await upsert_news_signal(conn, **signal)
                if ok:
                    inserted += 1

            total_fetched += len(result)
            total_inserted += inserted
            print(f"[rss] {cfg['name']}: {len(result)} articles, {inserted} new", flush=True)

    finally:
        await conn.close()

    print(f"[rss] Done. {total_fetched} articles fetched, {total_inserted} new signals stored.", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
