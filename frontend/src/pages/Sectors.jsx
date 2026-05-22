import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api'
import { resolveSector, SECTOR_METRICS } from '../data/sectorMetrics'
import LayerTabs from '../components/LayerTabs'
import SectorMetricPanel from '../components/SectorMetricPanel'
import Spinner from '../components/Spinner'
import EmptyState from '../components/EmptyState'

const SCORE_STYLES = {
  healthy: 'bg-emerald-100 text-emerald-700',
  caution: 'bg-amber-100 text-amber-700',
  risk:    'bg-red-100 text-red-600',
}

function KeyCompaniesPanel({ sectorName }) {
  const [companies, setCompanies] = useState([])
  const [loading, setLoading]     = useState(true)

  useEffect(() => {
    api.companies({ sector: sectorName, limit: 6 })
      .then(setCompanies)
      .finally(() => setLoading(false))
  }, [sectorName])

  if (loading) return <div className="px-6 py-3 text-xs text-slate-400">Loading companies…</div>
  if (companies.length === 0) return (
    <div className="px-6 py-3 text-xs text-slate-400 italic">
      No companies indexed yet for this sector.{' '}
      <Link to="/companies" className="text-indigo-600 hover:underline">Add via Companies →</Link>
    </div>
  )

  return (
    <div className="px-6 py-4">
      <p className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-3">Key Companies</p>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        {companies.map(c => (
          <Link
            key={c.id}
            to={`/companies/${c.id}`}
            className="flex items-center gap-2 bg-white border border-slate-200 rounded-lg px-3 py-2 hover:border-indigo-300 hover:shadow-sm transition-all"
          >
            <div className="flex-1 min-w-0">
              <div className="flex items-center gap-1.5">
                <span className="text-sm font-semibold text-slate-800 truncate">{c.name || c.ticker}</span>
                {c.ticker && <span className="text-xs text-slate-400 font-mono shrink-0">{c.ticker}</span>}
              </div>
              {c.hq_state && <p className="text-xs text-slate-400">{c.hq_state}</p>}
            </div>
            {c.overall_score && c.overall_score !== 'unknown' && (
              <span className={`text-xs font-medium px-1.5 py-0.5 rounded-full shrink-0 ${SCORE_STYLES[c.overall_score] || 'bg-slate-100 text-slate-500'}`}>
                {c.overall_score}
              </span>
            )}
          </Link>
        ))}
      </div>
    </div>
  )
}

function SectorHealthDots({ sectorName }) {
  const key = resolveSector(sectorName)
  const def = key ? SECTOR_METRICS[key] : null
  if (!def) return null
  return (
    <div className="flex gap-0.5 items-center">
      {def.metrics.slice(0, 5).map((_, i) => (
        <span key={i} className="w-1.5 h-1.5 rounded-full bg-slate-300" />
      ))}
      {def.metrics.length > 5 && (
        <span className="text-[10px] text-slate-400 ml-0.5">+{def.metrics.length - 5}</span>
      )}
    </div>
  )
}

export default function Sectors() {
  const [layers, setLayers]     = useState([])
  const [selected, setSelected] = useState(null)
  const [sectors, setSectors]   = useState([])
  const [loading, setLoading]   = useState(true)
  const [expanded, setExpanded] = useState(null)

  useEffect(() => {
    api.layers().then((data) => {
      setLayers(data)
      setSelected(data[0])
    })
  }, [])

  useEffect(() => {
    if (!selected) return
    setLoading(true)
    setExpanded(null)
    api.sectors(selected.id).then((data) => {
      setSectors(data)
      setLoading(false)
    })
  }, [selected])

  function toggleExpand(id) {
    setExpanded((prev) => (prev === id ? null : id))
  }

  return (
    <div className="p-4 sm:p-6 md:p-8 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-xl sm:text-2xl font-bold text-slate-900">Industry Sectors</h1>
        <p className="text-slate-500 text-sm mt-1">
          Sector breakdowns by geographic layer — click any row to expand key metrics, signals, and opportunities
        </p>
      </div>

      <LayerTabs layers={layers} selected={selected} onChange={setSelected} />

      {loading ? (
        <Spinner />
      ) : sectors.length === 0 ? (
        <div className="mt-6">
          <EmptyState message="No sector data for this layer." />
        </div>
      ) : (
        <div className="mt-6 bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden divide-y divide-slate-100">
          {/* Header — desktop only */}
          <div className="hidden md:grid grid-cols-12 bg-slate-50 border-b border-slate-100">
            <div className="col-span-1 px-4 py-3" />
            <div className="col-span-3 px-2 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Sector</div>
            <div className="col-span-2 px-2 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Market Size</div>
            <div className="col-span-2 px-2 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Growth Rate</div>
            <div className="col-span-3 px-2 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Key Trends</div>
            <div className="col-span-1 px-2 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Metrics</div>
          </div>

          {sectors.map((s) => {
            const isOpen = expanded === s.id
            const key = resolveSector(s.sector_name)
            const def = key ? SECTOR_METRICS[key] : null
            const accentColor = def?.color ?? '#64748b'

            return (
              <div key={s.id} className="divide-y divide-slate-100">

                {/* ── Mobile card row ──────────────────────────────── */}
                <button
                  onClick={() => toggleExpand(s.id)}
                  className={`md:hidden w-full text-left px-4 py-4 flex items-start gap-3 transition-colors ${
                    isOpen ? 'bg-indigo-50' : 'hover:bg-slate-50'
                  }`}
                >
                  <span className="w-1 h-full min-h-[40px] rounded-full shrink-0 mt-0.5" style={{ background: accentColor }} />
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center justify-between gap-2">
                      <p className="font-semibold text-slate-800 text-sm">{s.sector_name}</p>
                      <span className={`text-slate-400 text-xs transition-transform duration-200 shrink-0 ${isOpen ? 'rotate-90' : ''}`}>▶</span>
                    </div>
                    <div className="flex flex-wrap gap-x-4 gap-y-0.5 mt-1">
                      {s.market_size && (
                        <span className="text-xs text-slate-500">
                          <span className="text-slate-400">Size: </span>
                          {s.market_size}{s.market_size_unit ? ` ${s.market_size_unit}` : ''}
                        </span>
                      )}
                      {s.growth_rate && (
                        <span className="text-xs text-slate-500">
                          <span className="text-slate-400">Growth: </span>
                          {s.growth_rate}{s.growth_rate_period ? ` (${s.growth_rate_period})` : ''}
                        </span>
                      )}
                    </div>
                    <div className="flex flex-wrap gap-1 mt-2">
                      {[s.trend_1, s.trend_2, s.trend_3].filter(Boolean).map((t, i) => (
                        <span
                          key={i}
                          className="inline-block text-xs px-2 py-0.5 rounded-full font-medium"
                          style={{ background: `${accentColor}18`, color: accentColor, border: `1px solid ${accentColor}30` }}
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                </button>

                {/* ── Desktop grid row ─────────────────────────────── */}
                <button
                  onClick={() => toggleExpand(s.id)}
                  className={`hidden md:grid w-full grid-cols-12 items-center text-left transition-colors ${
                    isOpen ? 'bg-indigo-50' : 'hover:bg-slate-50'
                  }`}
                >
                  <div className="col-span-1 flex items-center gap-1.5 px-4 py-4">
                    <span className="w-1 h-7 rounded-full shrink-0" style={{ background: accentColor }} />
                    <span className={`text-slate-400 text-xs transition-transform duration-200 ${isOpen ? 'rotate-90' : ''}`}>▶</span>
                  </div>
                  <div className="col-span-3 px-2 py-4">
                    <p className="font-semibold text-slate-800 text-sm">{s.sector_name}</p>
                    {def && <p className="text-[10px] text-slate-400 mt-0.5">{def.metrics.length} tracked metrics</p>}
                  </div>
                  <div className="col-span-2 px-2 py-4">
                    <p className="text-sm text-slate-600">
                      {s.market_size ?? '—'}
                      {s.market_size_unit && <span className="ml-1 text-xs text-slate-400">{s.market_size_unit}</span>}
                    </p>
                  </div>
                  <div className="col-span-2 px-2 py-4">
                    <p className="text-sm text-slate-600">
                      {s.growth_rate ?? '—'}
                      {s.growth_rate_period && <span className="ml-1 text-xs text-slate-400">({s.growth_rate_period})</span>}
                    </p>
                  </div>
                  <div className="col-span-3 px-2 py-4">
                    <div className="flex flex-wrap gap-1">
                      {[s.trend_1, s.trend_2, s.trend_3].filter(Boolean).map((t, i) => (
                        <span
                          key={i}
                          className="inline-block text-xs px-2 py-0.5 rounded-full font-medium"
                          style={{ background: `${accentColor}18`, color: accentColor, border: `1px solid ${accentColor}30` }}
                        >
                          {t}
                        </span>
                      ))}
                    </div>
                  </div>
                  <div className="col-span-1 px-2 py-4">
                    <SectorHealthDots sectorName={s.sector_name} />
                  </div>
                </button>

                {isOpen && (
                  <div>
                    <KeyCompaniesPanel sectorName={s.sector_name} />
                    <SectorMetricPanel sectorName={s.sector_name} />
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
