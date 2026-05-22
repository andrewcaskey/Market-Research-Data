"""24/7 APScheduler service for market intelligence.

Runs as a separate Docker Compose service. Each job fires its script as a
subprocess so a crash in one script cannot take down the scheduler.

Schedule (Mountain Time):
  - RSS news feeds   — every 2 hours
  - FRED indicators  — daily 6:00am
  - Sector ETFs      — daily 6:30am
  - Signal analysis  — daily 8:00am
  - Weekly brief     — Monday 7:00am
"""
import asyncio
import logging
import os
import sys

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("market_scheduler")

SCRIPT_DIR = os.path.join(os.path.dirname(__file__), "..", "scripts")
TZ = "America/Denver"


def make_job(script_path: str, job_name: str):
    """Returns an async callable that runs script_path as a subprocess."""

    async def run():
        logger.info("[%s] Starting", job_name)
        try:
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                script_path,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                env={**os.environ},
            )
            stdout, _ = await proc.communicate()
            output = stdout.decode(errors="replace").strip()
            if proc.returncode != 0:
                logger.error("[%s] FAILED (exit %d)\n%s", job_name, proc.returncode, output)
            else:
                if output:
                    logger.info("[%s] Done\n%s", job_name, output)
                else:
                    logger.info("[%s] Done (no output)", job_name)
        except Exception:
            logger.exception("[%s] Unhandled exception", job_name)

    return run


async def main() -> None:
    scheduler = AsyncIOScheduler(timezone=TZ)

    scheduler.add_job(
        make_job(os.path.join(SCRIPT_DIR, "fetch", "rss_news.py"), "fetch_rss"),
        IntervalTrigger(hours=2, timezone=TZ),
        id="fetch_rss",
        replace_existing=True,
    )
    scheduler.add_job(
        make_job(os.path.join(SCRIPT_DIR, "fetch", "fred.py"), "fetch_fred"),
        CronTrigger(hour=6, minute=0, timezone=TZ),
        id="fetch_fred",
        replace_existing=True,
    )
    scheduler.add_job(
        make_job(os.path.join(SCRIPT_DIR, "fetch", "yfinance_sectors.py"), "fetch_etfs"),
        CronTrigger(hour=6, minute=30, timezone=TZ),
        id="fetch_etfs",
        replace_existing=True,
    )
    scheduler.add_job(
        make_job(os.path.join(SCRIPT_DIR, "analyze", "signal_analyzer.py"), "analyze_signals"),
        CronTrigger(hour=8, minute=0, timezone=TZ),
        id="analyze_signals",
        replace_existing=True,
    )
    scheduler.add_job(
        make_job(os.path.join(SCRIPT_DIR, "analyze", "weekly_brief.py"), "weekly_brief"),
        CronTrigger(day_of_week="mon", hour=7, minute=0, timezone=TZ),
        id="weekly_brief",
        replace_existing=True,
    )

    scheduler.start()
    logger.info("Scheduler started. Jobs registered:")
    for job in scheduler.get_jobs():
        logger.info("  %s → next run: %s", job.id, job.next_run_time)

    try:
        while True:
            await asyncio.sleep(60)
    except (KeyboardInterrupt, SystemExit):
        logger.info("Shutting down scheduler...")
        scheduler.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
