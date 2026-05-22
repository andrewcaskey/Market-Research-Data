# ============================================================
#  ACE Market Intelligence -- Launch and Test Script
#  Usage: .\launch.ps1
# ============================================================

Set-StrictMode -Off
$ErrorActionPreference = "Continue"

function Ok($msg)   { Write-Host "  [OK]   $msg" -ForegroundColor Green  }
function Warn($msg) { Write-Host "  [WARN] $msg" -ForegroundColor Yellow }
function Fail($msg) { Write-Host "  [FAIL] $msg" -ForegroundColor Red    }
function Step($msg) { Write-Host "`n==> $msg"    -ForegroundColor Cyan   }
function Info($msg) { Write-Host "       $msg"   -ForegroundColor Gray   }

$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $SCRIPT_DIR

$PASS = 0
$FAIL = 0

function Test-Endpoint($label, $url, $expectStatus = 200) {
    try {
        $r = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 8 -ErrorAction Stop
        if ($r.StatusCode -eq $expectStatus) {
            Ok "$label => HTTP $($r.StatusCode)"
            $script:PASS++
        } else {
            Fail "$label => HTTP $($r.StatusCode) (expected $expectStatus)"
            $script:FAIL++
        }
    } catch {
        $code = $null
        if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
        if ($code -eq $expectStatus) {
            Ok "$label => HTTP $code (expected)"
            $script:PASS++
        } else {
            Fail "$label => $($_.Exception.Message)"
            $script:FAIL++
        }
    }
}

function Get-EnvValue($path, $key) {
    $line = Get-Content $path | Where-Object { $_ -match "^$key\s*=" } | Select-Object -First 1
    if ($line) { return ($line -split "=", 2)[1].Trim() }
    return ""
}

# ─────────────────────────────────────────────────────────────────────────────
Step "1/8  Pre-flight checks"
# ─────────────────────────────────────────────────────────────────────────────

if (-not (Test-Path ".env")) {
    Fail ".env file not found -- copy .env.example and fill in your credentials"
    exit 1
}
Ok ".env found"

foreach ($key in @("POSTGRES_USER","POSTGRES_PASSWORD","POSTGRES_DB","DATABASE_URL")) {
    $v = Get-EnvValue ".env" $key
    if ($v) { Ok "$key is set" } else { Warn "$key is missing in .env" }
}

$ANTHROPIC_KEY = Get-EnvValue ".env" "ANTHROPIC_API_KEY"
$FRED_KEY      = Get-EnvValue ".env" "FRED_API_KEY"

if ($ANTHROPIC_KEY -and $ANTHROPIC_KEY -notlike "*your_*") {
    Ok "ANTHROPIC_API_KEY is set -- AI analysis will run"
} else {
    Warn "ANTHROPIC_API_KEY not set -- AI analysis will be skipped"
    Warn "  Add to .env: ANTHROPIC_API_KEY=sk-ant-..."
}

if ($FRED_KEY -and $FRED_KEY -notlike "*your_*") {
    Ok "FRED_API_KEY is set"
} else {
    Info "FRED_API_KEY not set -- using unauthenticated FRED access (may be rate-limited)"
    Info "  Get a free key at: https://fred.stlouisfed.org/docs/api/api_key.html"
}

$dockerOk = $false
$dockerTest = docker info 2>&1
if ($LASTEXITCODE -eq 0) {
    Ok "Docker Desktop is running"
    $dockerOk = $true
}

if (-not $dockerOk) {
    Step "Starting Docker Desktop..."
    Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe" -ErrorAction SilentlyContinue
    Write-Host "  Waiting for Docker engine (up to 90 seconds)..." -ForegroundColor Yellow
    $waited = 0
    while ($waited -lt 90) {
        Start-Sleep 5
        $waited += 5
        $null = docker info 2>&1
        if ($LASTEXITCODE -eq 0) {
            Ok "Docker Desktop is now running"
            $dockerOk = $true
            break
        }
        Write-Host "  ... ${waited}s" -ForegroundColor DarkGray
    }
    if (-not $dockerOk) {
        Fail "Docker Desktop did not start in time. Please start it manually and re-run."
        exit 1
    }
}

# ─────────────────────────────────────────────────────────────────────────────
Step "2/8  Build + start services"
# ─────────────────────────────────────────────────────────────────────────────

Write-Host "  Building images and starting services..." -ForegroundColor Gray
docker compose up -d --build 2>&1 | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
if ($LASTEXITCODE -ne 0) {
    Fail "docker compose up failed"
    exit 1
}
Ok "docker compose up completed"

Write-Host "  Waiting for postgres to be healthy..." -ForegroundColor Gray
$pgReady = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep 2
    $health = docker inspect --format "{{.State.Health.Status}}" "market-research-postgres-1" 2>&1
    if ($health -eq "healthy") { $pgReady = $true; break }
    Write-Host "  ... postgres: $health" -ForegroundColor DarkGray
}
if (-not $pgReady) {
    Fail "PostgreSQL did not become healthy in time"
    docker compose logs postgres --tail 20
    exit 1
}
Ok "PostgreSQL is healthy"

Write-Host "  Waiting for API to respond (up to 60s)..." -ForegroundColor Gray
$apiReady = $false
for ($i = 0; $i -lt 30; $i++) {
    Start-Sleep 2
    try {
        $r = Invoke-WebRequest -Uri "http://localhost:8001/health" -UseBasicParsing -TimeoutSec 3 -ErrorAction Stop
        if ($r.StatusCode -eq 200) { $apiReady = $true; break }
    } catch {}
    Write-Host "  ... $($i*2)s" -ForegroundColor DarkGray
}
if (-not $apiReady) {
    Fail "API did not respond at http://localhost:8001/health"
    docker compose logs api --tail 30
    exit 1
}
Ok "API is responding at http://localhost:8001"

# ─────────────────────────────────────────────────────────────────────────────
Step "3/8  Database migration"
# ─────────────────────────────────────────────────────────────────────────────

Write-Host "  Running: alembic upgrade head" -ForegroundColor Gray
docker compose exec -T api alembic upgrade head 2>&1 | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
if ($LASTEXITCODE -eq 0) {
    Ok "Migrations applied"
} else {
    Fail "Migration failed -- check output above"
    exit 1
}

# ─────────────────────────────────────────────────────────────────────────────
Step "4/8  Seed static data"
# ─────────────────────────────────────────────────────────────────────────────

Write-Host "  Running: python scripts/seed.py" -ForegroundColor Gray
docker compose exec -T api python scripts/seed.py 2>&1 | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
if ($LASTEXITCODE -eq 0) {
    Ok "Static seed data applied"
} else {
    Warn "Seed script returned non-zero (may already be seeded -- continuing)"
}

# ─────────────────────────────────────────────────────────────────────────────
Step "5/8  Initial live data fetch"
# ─────────────────────────────────────────────────────────────────────────────

Write-Host "  Fetching FRED economic series..." -ForegroundColor Gray
docker compose exec -T api python scripts/fetch/fred.py 2>&1 | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
if ($LASTEXITCODE -eq 0) { Ok "FRED fetch complete" } else { Warn "FRED fetch had errors" }

Write-Host "  Fetching sector ETF prices..." -ForegroundColor Gray
docker compose exec -T api python scripts/fetch/yfinance_sectors.py 2>&1 | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
if ($LASTEXITCODE -eq 0) { Ok "ETF fetch complete" } else { Warn "ETF fetch had errors" }

Write-Host "  Fetching RSS news feeds..." -ForegroundColor Gray
docker compose exec -T api python scripts/fetch/rss_news.py 2>&1 | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
if ($LASTEXITCODE -eq 0) { Ok "RSS fetch complete" } else { Warn "RSS fetch had some errors (some feeds may be unreachable)" }

# ─────────────────────────────────────────────────────────────────────────────
Step "6/8  API smoke tests"
# ─────────────────────────────────────────────────────────────────────────────

$API = "http://localhost:8001"

Test-Endpoint "GET /health"              "$API/health"
Test-Endpoint "GET /layers"              "$API/layers"
Test-Endpoint "GET /layers/1/metrics"   "$API/layers/1/metrics"
Test-Endpoint "GET /layers/1/sectors"   "$API/layers/1/sectors"
Test-Endpoint "GET /layers/1/dynamics"  "$API/layers/1/dynamics"
Test-Endpoint "GET /layers/1/insights"  "$API/layers/1/insights"
Test-Endpoint "GET /utah/corridors"     "$API/utah/corridors"
Test-Endpoint "GET /utah/employers"     "$API/utah/employers"
Test-Endpoint "GET /search?q=health"   "$API/search?q=health"
Test-Endpoint "GET /signals"            "$API/signals"
Test-Endpoint "GET /insights/live"      "$API/insights/live"
Test-Endpoint "GET /alerts"             "$API/alerts"
Test-Endpoint "GET /briefs"             "$API/briefs"
Test-Endpoint "GET /problems"            "$API/problems"
Test-Endpoint "GET /companies"          "$API/companies"
Test-Endpoint "GET /briefs/latest (expect 404 before AI runs)" "$API/briefs/latest" 404
Test-Endpoint "GET /docs"               "$API/docs"

# Count signals in DB
$pyCmd = "import asyncpg,asyncio,os; conn=asyncio.run(asyncpg.connect(os.environ['DATABASE_URL'].replace('postgresql+asyncpg://','postgresql://'))); row=asyncio.run(conn.fetchrow('SELECT COUNT(*) AS c FROM market_signals')); print(row['c'])"
$sigCount = docker compose exec -T api python -c $pyCmd 2>&1
$sigCount = ($sigCount | Select-Object -Last 1).Trim()
if ($sigCount -match '^\d+$' -and [int]$sigCount -gt 0) {
    Ok "market_signals table has $sigCount rows"
    $PASS++
} else {
    Warn "market_signals table appears empty -- fetchers may have failed"
}

# ─────────────────────────────────────────────────────────────────────────────
Step "7/8  AI analysis"
# ─────────────────────────────────────────────────────────────────────────────

if ($ANTHROPIC_KEY -and $ANTHROPIC_KEY -notlike "*your_*") {
    Write-Host "  Running signal analyzer (Claude Haiku)..." -ForegroundColor Gray
    docker compose exec -T api python scripts/analyze/signal_analyzer.py 2>&1 | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
    if ($LASTEXITCODE -eq 0) { Ok "Signal analysis complete" } else { Warn "Signal analyzer had errors" }

    Write-Host "  Running weekly brief (Claude Sonnet)..." -ForegroundColor Gray
    docker compose exec -T api python scripts/analyze/weekly_brief.py 2>&1 | ForEach-Object { Write-Host "  $_" -ForegroundColor DarkGray }
    if ($LASTEXITCODE -eq 0) { Ok "Weekly brief generated" } else { Warn "Weekly brief had errors" }

    Test-Endpoint "GET /briefs/latest (populated)" "$API/briefs/latest" 200
    Test-Endpoint "GET /alerts (populated)"        "$API/alerts"
    Test-Endpoint "GET /insights/live (populated)" "$API/insights/live"
} else {
    Warn "Skipping AI analysis -- set ANTHROPIC_API_KEY in .env"
    Info "After adding the key, run:"
    Info "  docker compose exec api python scripts/analyze/signal_analyzer.py"
    Info "  docker compose exec api python scripts/analyze/weekly_brief.py"
}

# Check scheduler
$schedulerOut = docker compose ps scheduler 2>&1 | Out-String
if ($schedulerOut -match "running") {
    Ok "Scheduler service is running (jobs fire automatically)"
} else {
    Warn "Scheduler may not be running -- check: docker compose logs scheduler"
}

# ─────────────────────────────────────────────────────────────────────────────
Step "8/8  Summary"
# ─────────────────────────────────────────────────────────────────────────────

$total = $PASS + $FAIL
Write-Host ""
Write-Host "  Tests passed : $PASS / $total" -ForegroundColor Cyan
Write-Host "  Tests failed : $FAIL" -ForegroundColor Cyan
Write-Host ""

Write-Host "  Running services:" -ForegroundColor White
docker compose ps --format "table {{.Service}}`t{{.Status}}`t{{.Ports}}" 2>&1 | ForEach-Object {
    Write-Host "    $_" -ForegroundColor Gray
}

Write-Host ""
Write-Host "  Open these in your browser:" -ForegroundColor White
Write-Host "    Live Intel  -->  http://localhost:3000/live"      -ForegroundColor Green
Write-Host "    Problems    -->  http://localhost:3000/problems" -ForegroundColor Green
Write-Host "    Sectors     -->  http://localhost:3000/sectors"  -ForegroundColor Green
Write-Host "    Companies   -->  http://localhost:3000/companies" -ForegroundColor Green
Write-Host "    API Docs    -->  http://localhost:8001/docs"      -ForegroundColor Green
Write-Host "    Signals     -->  http://localhost:8001/signals"   -ForegroundColor Green
Write-Host "    Briefs      -->  http://localhost:8001/briefs"    -ForegroundColor Green
Write-Host ""

Write-Host "  Scheduler runs automatically:" -ForegroundColor White
Write-Host "    Every 2h   -- RSS news feeds"          -ForegroundColor Gray
Write-Host "    Daily 6am  -- FRED economic data"      -ForegroundColor Gray
Write-Host "    Daily 6:30 -- Sector ETF prices"       -ForegroundColor Gray
Write-Host "    Daily 8am  -- AI signal analysis"      -ForegroundColor Gray
Write-Host "    Monday 7am -- Weekly strategic brief"  -ForegroundColor Gray
Write-Host ""
Write-Host "  Watch scheduler live:  docker compose logs scheduler -f" -ForegroundColor Gray
Write-Host ""

if ($FAIL -le 2) {
    Start-Process "http://localhost:3000/live"
    Write-Host "  Browser opened to http://localhost:3000/live" -ForegroundColor Green
} else {
    Write-Host "  Fix the failures above before opening the app." -ForegroundColor Red
}
