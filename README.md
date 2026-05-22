# Market Intelligence Platform

A self-hosted B2B market intelligence template. Provides structured market data across Global, United States, and Utah geographic scopes, with company-level metrics pulled from SEC EDGAR. Exposes a FastAPI REST backend and a React dashboard for prospecting, market analysis, and RAG pipeline ingestion.

Clone, configure, and seed — the whole stack runs in Docker Compose in under 10 minutes.

---

## What's inside

| Layer | Tech |
| --- | --- |
| Database | PostgreSQL 16 + pgvector |
| API | FastAPI (Python 3.11+), SQLAlchemy 2.x async |
| Migrations | Alembic |
| EDGAR ingestion | Async EDGAR client, 18 XBRL tags, derived metrics |
| Frontend | React 18 + Vite + Tailwind CSS + Recharts |
| Container | Docker Compose |

**Data model:** 3 geographic layers — macro metrics, industry sectors, market dynamics, so-what insights. Utah layer adds sales corridors and anchor employers. Company layer pulls 10-K/10-Q filings from SEC EDGAR and scores metrics against sector benchmarks.

---

## Quick setup

### Prerequisites

- Docker Desktop running
- Node.js 18+ (for running the frontend locally)
- Ports 5433, 8001, and 3000 free

### 1. Clone and configure

```bash
git clone <repo-url>
cd market-research
cp .env.example .env
```

The defaults in `.env.example` work out of the box for local dev — no edits needed unless you have port conflicts.

### 2. Start the database and API

```bash
docker compose up -d postgres api
```

### 3. Run migrations

```bash
docker compose exec api alembic upgrade head
```

### 4. Seed the database

```bash
docker compose exec api python scripts/seed.py
```

Expected output:

```text
[seed] geographic_layers: 3 upserted
[seed] macro_metrics:      49 upserted
[seed] industry_sectors:   24 upserted
[seed] market_dynamics:    33 upserted
[seed] sales_corridors:    4 upserted
[seed] anchor_employers:   7 upserted
[seed] so_what_insights:   9 upserted
[seed] sources:            29 upserted
[seed] Done.
```

### 5. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

API docs at [http://localhost:8001/docs](http://localhost:8001/docs).

---

## Adding a company from EDGAR

Navigate to **Companies** in the sidebar and click **Add from EDGAR**. Enter a CIK (e.g. `0000320193`) or ticker (e.g. `AAPL`). The background job pulls all 10-K/10-Q filings back to 2015, computes derived metrics (gross margin, EBITDA margin, debt/EBITDA, ROE, FCF conversion), and scores each one against the sector benchmark.

To run ingestion directly from the CLI:

```bash
docker compose exec api python -m ingestion.sources.edgar --cik 0000320193
docker compose exec api python -m ingestion.sources.edgar --ticker NVDA
```

---

## Re-seeding

The seed script is fully idempotent — safe to run multiple times.

```bash
# Update seed data then re-run
docker compose exec api python scripts/seed.py

# Full wipe and re-seed
docker compose exec api alembic downgrade base
docker compose exec api alembic upgrade head
docker compose exec api python scripts/seed.py
```

---

## Project structure

```text
market-research/
├── app/
│   ├── main.py                  # FastAPI entrypoint
│   ├── database.py              # Async SQLAlchemy engine
│   ├── models/                  # ORM models
│   └── routers/                 # API route handlers
│       ├── layers.py
│       ├── sectors.py
│       ├── utah.py
│       ├── search.py
│       ├── sector_metrics.py
│       └── companies.py
├── alembic/versions/            # Schema migrations
├── ingestion/sources/
│   └── edgar.py                 # SEC EDGAR async ingestion client
├── scripts/
│   └── seed.py                  # Idempotent seed script
├── data/
│   └── seed.json                # Seed data source of truth
├── frontend/                    # React + Vite dashboard
├── docker-compose.yml
└── .env.example
```

---

## Environment variables

Copy `.env.example` to `.env`. Defaults work locally.

```env
POSTGRES_USER=market_user
POSTGRES_PASSWORD=changeme
POSTGRES_DB=market_intelligence
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
DATABASE_URL=postgresql+asyncpg://${POSTGRES_USER}:${POSTGRES_PASSWORD}@${POSTGRES_HOST}:${POSTGRES_PORT}/${POSTGRES_DB}
```

---

## Port mapping

| Service | Host port | Notes |
| --- | --- | --- |
| PostgreSQL | 5433 | Remapped to avoid conflicts with local Postgres |
| API | 8001 | Remapped to avoid conflicts with local services |
| Frontend | 3000 | Run natively with `npm run dev` |
| pgAdmin | 5050 | Optional — enable the `tools` profile |

To enable pgAdmin: `docker compose --profile tools up -d`
