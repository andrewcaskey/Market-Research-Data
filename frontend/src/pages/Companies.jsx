import { useState, useEffect, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import { SECTOR_METRICS, SCORE_STYLES } from '../data/sectorMetrics'
import HealthScore from '../components/HealthScore'
import Spinner from '../components/Spinner'
import EmptyState from '../components/EmptyState'

const SECTORS = ['All', ...Object.keys(SECTOR_METRICS)]
const SCORES  = ['all', 'healthy', 'caution', 'risk']

// ── Score donut (simple CSS arc) ────────────────────────────────────────────
function ScoreRing({ pct, score }) {
  const s = SCORE_STYLES[score] ?? SCORE_STYLES.unknown
  const r = 16
  const circ = 2 * Math.PI * r
  const fill = circ * ((pct ?? 0) / 100)
  return (
    <svg width="44" height="44" viewBox="0 0 44 44" className="shrink-0">
      <circle cx="22" cy="22" r={r} fill="none" stroke="#e2e8f0" strokeWidth="4" />
      <circle
        cx="22" cy="22" r={r} fill="none"
        stroke={score === 'healthy' ? '#10b981' : score === 'caution' ? '#f59e0b' : score === 'risk' ? '#ef4444' : '#94a3b8'}
        strokeWidth="4"
        strokeDasharray={`${fill} ${circ}`}
        strokeLinecap="round"
        transform="rotate(-90 22 22)"
        style={{ transition: 'stroke-dasharray 0.4s ease' }}
      />
      <text x="22" y="26" textAnchor="middle" fontSize="10" fontWeight="700"
        fill={score === 'healthy' ? '#059669' : score === 'caution' ? '#d97706' : score === 'risk' ? '#dc2626' : '#94a3b8'}>
        {pct != null ? `${pct}%` : '—'}
      </text>
    </svg>
  )
}

// ── Ingest modal ─────────────────────────────────────────────────────────────
function IngestModal({ onClose, onSuccess }) {
  const [form, setForm] = useState({ cik: '', ticker: '', sector_override: '' })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [done, setDone] = useState(false)

  async function handleSubmit() {
    if (!form.cik && !form.ticker) { setError('Provide a CIK or ticker'); return }
    setLoading(true); setError(null)
    try {
      const body = {}
      if (form.cik)             body.cik = form.cik.trim()
      if (form.ticker)          body.ticker = form.ticker.trim().toUpperCase()
      if (form.sector_override) body.sector_override = form.sector_override
      await api.ingestCompany(body)
      setDone(true)
      setTimeout(() => { onSuccess(); onClose() }, 1800)
    } catch (e) {
      setError(e.message)
      setLoading(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 backdrop-blur-sm">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-md mx-4 overflow-hidden">
        <div className="bg-slate-900 px-6 py-5">
          <h2 className="text-white font-bold text-base">Add Company from EDGAR</h2>
          <p className="text-slate-400 text-xs mt-1">
            Pulls 10-K/10-Q filings and computes all sector metrics automatically
          </p>
        </div>
        <div className="p-6 space-y-4">
          {done ? (
            <div className="flex flex-col items-center py-4 gap-2">
              <span className="text-3xl">✓</span>
              <p className="text-sm font-semibold text-emerald-600">Ingestion started</p>
              <p className="text-xs text-slate-400">Data will appear in ~30 seconds</p>
            </div>
          ) : (
            <>
              <div>
                <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">
                  SEC CIK Number
                </label>
                <input
                  value={form.cik}
                  onChange={e => setForm(f => ({ ...f, cik: e.target.value }))}
                  placeholder="e.g. 0000320193"
                  className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300 font-mono"
                />
              </div>
              <div className="flex items-center gap-3">
                <div className="flex-1 h-px bg-slate-100" />
                <span className="text-xs text-slate-400 font-medium">or</span>
                <div className="flex-1 h-px bg-slate-100" />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">
                  Ticker Symbol
                </label>
                <input
                  value={form.ticker}
                  onChange={e => setForm(f => ({ ...f, ticker: e.target.value }))}
                  placeholder="e.g. AAPL"
                  className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300 uppercase"
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-500 mb-1.5 uppercase tracking-wide">
                  Sector Override <span className="text-slate-400 normal-case font-normal">(optional)</span>
                </label>
                <select
                  value={form.sector_override}
                  onChange={e => setForm(f => ({ ...f, sector_override: e.target.value }))}
                  className="w-full border border-slate-200 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300 bg-white"
                >
                  <option value="">Auto-detect from SIC code</option>
                  {Object.keys(SECTOR_METRICS).map(s => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              </div>
              {error && (
                <p className="text-xs text-red-600 bg-red-50 border border-red-200 rounded-lg px-3 py-2">{error}</p>
              )}
              <div className="flex gap-3 pt-2">
                <button
                  onClick={onClose}
                  className="flex-1 px-4 py-2.5 text-sm font-medium text-slate-600 bg-slate-100 hover:bg-slate-200 rounded-lg transition-colors"
                >
                  Cancel
                </button>
                <button
                  onClick={handleSubmit}
                  disabled={loading}
                  className="flex-1 px-4 py-2.5 text-sm font-semibold text-white bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 rounded-lg transition-colors"
                >
                  {loading ? 'Starting…' : 'Start Ingestion'}
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────
export default function Companies() {
  const navigate = useNavigate()
  const [companies, setCompanies] = useState([])
  const [loading, setLoading]     = useState(true)
  const [sector, setSector]       = useState('All')
  const [scoreFilter, setScore]   = useState('all')
  const [search, setSearch]       = useState('')
  const [showModal, setShowModal] = useState(false)
  const searchTimer = useRef(null)
  const [debouncedSearch, setDebouncedSearch] = useState('')

  function load(opts = {}) {
    setLoading(true)
    api.companies({
      sector: opts.sector !== 'All'  ? opts.sector : undefined,
      score:  opts.score  !== 'all'  ? opts.score  : undefined,
      q:      opts.q      || undefined,
    }).then(data => {
      setCompanies(data)
      setLoading(false)
    }).catch(() => setLoading(false))
  }

  useEffect(() => { load({ sector, score: scoreFilter, q: debouncedSearch }) }, [sector, scoreFilter, debouncedSearch])

  function handleSearch(val) {
    setSearch(val)
    clearTimeout(searchTimer.current)
    searchTimer.current = setTimeout(() => setDebouncedSearch(val), 350)
  }

  return (
    <div className="p-8 max-w-7xl mx-auto">
      {/* Header */}
      <div className="flex items-start justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Companies</h1>
          <p className="text-slate-500 text-sm mt-1">
            Company-level metrics scored against sector benchmarks
          </p>
        </div>
        <button
          onClick={() => setShowModal(true)}
          className="flex items-center gap-2 px-4 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white text-sm font-semibold rounded-lg transition-colors shadow-sm"
        >
          <span className="text-base leading-none">+</span>
          Add from EDGAR
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap gap-3 mb-6">
        <div className="relative flex-1 min-w-48 max-w-72">
          <span className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400 text-sm">⌕</span>
          <input
            type="text"
            value={search}
            onChange={e => handleSearch(e.target.value)}
            placeholder="Search companies…"
            className="w-full pl-9 pr-3 py-2 bg-white border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300"
          />
        </div>

        <div className="flex gap-1 bg-slate-100 p-1 rounded-lg flex-wrap">
          {SECTORS.map(s => (
            <button
              key={s}
              onClick={() => setSector(s)}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors whitespace-nowrap ${
                sector === s ? 'bg-white shadow text-indigo-600' : 'text-slate-500 hover:text-slate-800'
              }`}
              style={sector === s && SECTOR_METRICS[s] ? { color: SECTOR_METRICS[s].color } : {}}
            >
              {s}
            </button>
          ))}
        </div>

        <div className="flex gap-1 bg-slate-100 p-1 rounded-lg">
          {SCORES.map(sc => (
            <button
              key={sc}
              onClick={() => setScore(sc)}
              className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors capitalize ${
                scoreFilter === sc ? 'bg-white shadow text-indigo-600' : 'text-slate-500 hover:text-slate-800'
              }`}
            >
              {sc}
            </button>
          ))}
        </div>
      </div>

      {/* Table */}
      {loading ? (
        <Spinner />
      ) : companies.length === 0 ? (
        <EmptyState message="No companies match your filters. Try adding one from EDGAR." />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="grid grid-cols-12 bg-slate-50 border-b border-slate-100 px-5 py-3">
            <div className="col-span-1" />
            <div className="col-span-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Company</div>
            <div className="col-span-2 text-xs font-semibold text-slate-500 uppercase tracking-wide">Sector</div>
            <div className="col-span-2 text-xs font-semibold text-slate-500 uppercase tracking-wide">Location</div>
            <div className="col-span-2 text-xs font-semibold text-slate-500 uppercase tracking-wide">Health Score</div>
            <div className="col-span-2 text-xs font-semibold text-slate-500 uppercase tracking-wide">Metric Breakdown</div>
          </div>

          <div className="divide-y divide-slate-100">
            {companies.map(c => {
              const def    = SECTOR_METRICS[c.sector_name]
              const accent = def?.color ?? '#64748b'
              return (
                <button
                  key={c.id}
                  onClick={() => navigate(`/companies/${c.id}`)}
                  className="w-full grid grid-cols-12 items-center px-5 py-4 text-left hover:bg-slate-50 transition-colors group"
                >
                  <div className="col-span-1 flex items-center">
                    <span className="w-1 h-8 rounded-full block" style={{ background: accent }} />
                  </div>

                  <div className="col-span-3">
                    <p className="font-semibold text-slate-800 text-sm group-hover:text-indigo-600 transition-colors leading-tight">
                      {c.name}
                    </p>
                    {c.ticker && (
                      <span className="inline-block mt-0.5 text-[10px] font-bold font-mono bg-slate-100 text-slate-500 px-1.5 py-0.5 rounded">
                        {c.ticker}
                      </span>
                    )}
                  </div>

                  <div className="col-span-2">
                    <span
                      className="text-xs font-medium px-2 py-0.5 rounded-full"
                      style={{ background: `${accent}18`, color: accent, border: `1px solid ${accent}30` }}
                    >
                      {c.sector_name}
                    </span>
                  </div>

                  <div className="col-span-2 text-sm text-slate-500">
                    {[c.hq_city, c.hq_state].filter(Boolean).join(', ') || '—'}
                  </div>

                  <div className="col-span-2 flex items-center gap-2.5">
                    <ScoreRing pct={c.health_pct} score={c.overall_score} />
                    <HealthScore score={c.overall_score} size="sm" />
                  </div>

                  <div className="col-span-2">
                    <div className="flex items-center gap-1">
                      {c.healthy_count > 0 && (
                        <div
                          className="h-2 rounded-full bg-emerald-400"
                          style={{ width: `${Math.max(12, (c.healthy_count / (c.metrics_tracked || 1)) * 80)}px` }}
                          title={`${c.healthy_count} healthy`}
                        />
                      )}
                      {c.caution_count > 0 && (
                        <div
                          className="h-2 rounded-full bg-amber-400"
                          style={{ width: `${Math.max(8, (c.caution_count / (c.metrics_tracked || 1)) * 80)}px` }}
                          title={`${c.caution_count} caution`}
                        />
                      )}
                      {c.risk_count > 0 && (
                        <div
                          className="h-2 rounded-full bg-red-400"
                          style={{ width: `${Math.max(8, (c.risk_count / (c.metrics_tracked || 1)) * 80)}px` }}
                          title={`${c.risk_count} at risk`}
                        />
                      )}
                    </div>
                    <p className="text-[10px] text-slate-400 mt-1">
                      {c.metrics_tracked} metrics tracked
                    </p>
                  </div>
                </button>
              )
            })}
          </div>
        </div>
      )}

      {showModal && (
        <IngestModal
          onClose={() => setShowModal(false)}
          onSuccess={() => load({ sector, score: scoreFilter, q: debouncedSearch })}
        />
      )}
    </div>
  )
}
