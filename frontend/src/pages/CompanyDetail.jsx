import { useState, useEffect } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer,
  ReferenceLine, CartesianGrid,
} from 'recharts'
import { api } from '../api'
import { SECTOR_METRICS, SCORE_STYLES } from '../data/sectorMetrics'
import HealthScore from '../components/HealthScore'
import TimeRangeSelector from '../components/TimeRangeSelector'
import Spinner from '../components/Spinner'

// ── Gauge bar: company value vs benchmark band ───────────────────────────────
function BenchmarkGauge({ value, goodThreshold, inverted, unit, score }) {
  if (value == null) return <span className="text-slate-300 text-xs">no data</span>

  const s = SCORE_STYLES[score] ?? SCORE_STYLES.unknown
  const fmt = v => {
    if (v == null) return '—'
    if (Math.abs(v) >= 1000) return `${(v / 1000).toFixed(1)}k`
    return parseFloat(v.toFixed(2)).toString()
  }

  return (
    <div className="flex items-center gap-2 w-full">
      <span className={`text-lg font-bold font-mono leading-none ${s.text}`}>
        {fmt(value)}
        <span className="text-xs font-normal ml-0.5 text-slate-400">{unit}</span>
      </span>
      <div className="flex-1 flex items-center gap-1 min-w-0">
        <div className="flex-1 h-1.5 rounded-full bg-slate-100 relative overflow-hidden">
          <div
            className="h-full rounded-full transition-all duration-500"
            style={{
              width: '100%',
              background: score === 'healthy' ? '#10b981' : score === 'caution' ? '#f59e0b' : score === 'risk' ? '#ef4444' : '#94a3b8',
              opacity: 0.7,
            }}
          />
        </div>
        {goodThreshold != null && (
          <span className="text-[10px] text-slate-400 shrink-0">
            {inverted ? '≤' : '≥'}{fmt(goodThreshold)} = healthy
          </span>
        )}
      </div>
    </div>
  )
}

// ── Metric detail card with expandable sparkline ──────────────────────────────
function MetricCard({ metric, companyId, sectorColor, defaultRange }) {
  const [expanded, setExpanded] = useState(false)
  const [history, setHistory]   = useState(null)
  const [range, setRange]       = useState(defaultRange)
  const s = SCORE_STYLES[metric.score] ?? SCORE_STYLES.unknown

  useEffect(() => {
    if (!expanded) return
    setHistory(null)
    api.companyHistory(companyId, metric.db_metric_name, range)
      .then(setHistory)
      .catch(() => setHistory([]))
  }, [expanded, range, companyId, metric.db_metric_name])

  const fmt = v => v != null ? parseFloat(Number(v).toFixed(2)).toLocaleString() : '—'

  return (
    <div className={`bg-white rounded-xl border overflow-hidden transition-shadow hover:shadow-md ${
      metric.score === 'risk' ? 'border-red-200' : metric.score === 'caution' ? 'border-amber-200' : 'border-slate-200'
    }`}>
      <button
        className="w-full p-4 text-left"
        onClick={() => setExpanded(e => !e)}
      >
        <div className="flex items-start justify-between gap-2 mb-3">
          <p className="text-xs font-semibold text-slate-600 leading-tight flex-1">
            {metric.metric_name}
          </p>
          <div className="flex items-center gap-1.5 shrink-0">
            <HealthScore score={metric.score} size="sm" />
            <span className={`text-xs transition-transform duration-200 text-slate-400 ${expanded ? 'rotate-180' : ''}`}>▾</span>
          </div>
        </div>

        <BenchmarkGauge
          value={metric.value}
          goodThreshold={metric.sector_benchmark_good}
          inverted={metric.inverted}
          unit={metric.unit}
          score={metric.score}
        />

        {metric.value != null && metric.sector_benchmark_good != null && (
          <p className="text-[10px] text-slate-400 mt-2">
            Benchmark: {metric.inverted ? '≤' : '≥'}{fmt(metric.sector_benchmark_good)}{metric.unit} for healthy
            {metric.sector_benchmark_warn != null && ` · risk at ${fmt(metric.sector_benchmark_warn)}`}
          </p>
        )}
        {metric.period && (
          <p className="text-[10px] text-slate-400 mt-0.5">{metric.period}</p>
        )}
      </button>

      {expanded && (
        <div className="border-t border-slate-100 px-4 pb-4 pt-3">
          <div className="flex items-center justify-between mb-3">
            <p className="text-[10px] text-slate-400 font-semibold uppercase tracking-widest">Historical</p>
            <TimeRangeSelector value={range} onChange={setRange} />
          </div>
          {!history ? (
            <div className="flex items-center justify-center h-32 text-slate-300 text-xs">Loading…</div>
          ) : history.length === 0 ? (
            <div className="flex items-center justify-center h-32 text-slate-300 text-xs">No history for this range</div>
          ) : (
            <ResponsiveContainer width="100%" height={120}>
              <LineChart
                data={history.map(p => ({ date: p.date?.slice(0, 7), value: p.value }))}
                margin={{ top: 4, right: 4, bottom: 0, left: 0 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="date" tick={{ fontSize: 9 }} tickLine={false} interval="preserveStartEnd" />
                <YAxis tick={{ fontSize: 9 }} tickLine={false} width={28} />
                {metric.sector_benchmark_good != null && (
                  <ReferenceLine
                    y={metric.sector_benchmark_good}
                    stroke="#10b981"
                    strokeDasharray="4 4"
                    strokeWidth={1}
                    label={{ value: 'target', position: 'insideTopRight', fontSize: 9, fill: '#10b981' }}
                  />
                )}
                {metric.sector_benchmark_warn != null && (
                  <ReferenceLine
                    y={metric.sector_benchmark_warn}
                    stroke="#ef4444"
                    strokeDasharray="4 4"
                    strokeWidth={1}
                    label={{ value: 'risk', position: 'insideTopRight', fontSize: 9, fill: '#ef4444' }}
                  />
                )}
                <Tooltip
                  contentStyle={{ fontSize: 10, borderRadius: 6, border: '1px solid #e2e8f0' }}
                  formatter={v => [`${fmt(v)}${metric.unit ? ' ' + metric.unit : ''}`, metric.metric_name]}
                />
                <Line
                  type="monotone" dataKey="value"
                  stroke={sectorColor} strokeWidth={2} dot={false}
                  activeDot={{ r: 3, strokeWidth: 0, fill: sectorColor }}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      )}
    </div>
  )
}

// ── Main page ──────────────────────────────────────────────────────────────────
export default function CompanyDetail() {
  const { id }  = useParams()
  const navigate = useNavigate()
  const [company, setCompany] = useState(null)
  const [peers, setPeers]     = useState([])
  const [loading, setLoading] = useState(true)
  const [tab, setTab]         = useState('all')

  useEffect(() => {
    setLoading(true)
    Promise.all([api.company(id), api.companyPeers(id)])
      .then(([c, p]) => { setCompany(c); setPeers(p); setLoading(false) })
      .catch(() => setLoading(false))
  }, [id])

  if (loading) return <div className="p-8"><Spinner /></div>
  if (!company) return <div className="p-8 text-slate-400">Company not found.</div>

  const def     = SECTOR_METRICS[company.sector_name]
  const accent  = def?.color ?? '#64748b'
  const overall = SCORE_STYLES[company.overall_score] ?? SCORE_STYLES.unknown

  const visibleMetrics = company.metrics.filter(m => {
    if (tab === 'risk')    return m.score === 'risk'
    if (tab === 'healthy') return m.score === 'healthy'
    return true
  })

  const riskCount    = company.metrics.filter(m => m.score === 'risk').length
  const cautionCount = company.metrics.filter(m => m.score === 'caution').length
  const healthyCount = company.metrics.filter(m => m.score === 'healthy').length

  return (
    <div className="max-w-7xl mx-auto">
      {/* Hero header */}
      <div className="bg-slate-900 px-8 pt-8 pb-6">
        <button
          onClick={() => navigate('/companies')}
          className="flex items-center gap-1.5 text-slate-400 hover:text-white text-xs font-medium mb-5 transition-colors"
        >
          ← All Companies
        </button>

        <div className="flex items-start justify-between gap-6">
          <div className="flex-1 min-w-0">
            <span
              className="inline-block text-xs font-semibold px-2.5 py-1 rounded-full mb-3"
              style={{ background: `${accent}25`, color: accent, border: `1px solid ${accent}50` }}
            >
              {company.sector_name}
            </span>

            <h1 className="text-3xl font-bold text-white leading-tight">{company.name}</h1>

            <div className="flex flex-wrap items-center gap-4 mt-3">
              {company.ticker && (
                <span className="font-mono text-sm font-bold text-slate-300 bg-slate-800 px-2.5 py-1 rounded">
                  {company.exchange ? `${company.exchange}: ` : ''}{company.ticker}
                </span>
              )}
              {company.hq_city && (
                <span className="text-sm text-slate-400">
                  ◎ {[company.hq_city, company.hq_state].filter(Boolean).join(', ')}
                </span>
              )}
              {company.founded_year && (
                <span className="text-sm text-slate-400">Est. {company.founded_year}</span>
              )}
              {company.employee_count && (
                <span className="text-sm text-slate-400">
                  {company.employee_count.toLocaleString()} employees
                </span>
              )}
              {company.cik && (
                <a
                  href={`https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=${company.cik}&type=10-K`}
                  target="_blank" rel="noreferrer"
                  className="text-xs text-indigo-400 hover:text-indigo-300 font-medium transition-colors"
                  onClick={e => e.stopPropagation()}
                >
                  View EDGAR filings ↗
                </a>
              )}
            </div>
          </div>

          <div className="shrink-0 flex flex-col items-end gap-2">
            <HealthScore score={company.overall_score} />
            {company.health_pct != null && (
              <div className="text-right">
                <span className={`text-4xl font-bold leading-none ${overall.text}`}>
                  {company.health_pct}%
                </span>
                <p className="text-xs text-slate-500 mt-0.5">metrics healthy</p>
              </div>
            )}
          </div>
        </div>

        {/* Metric summary strip */}
        <div className="flex gap-6 mt-6 pt-5 border-t border-slate-800">
          {[
            { label: 'Risk',    count: riskCount,              color: '#ef4444' },
            { label: 'Caution', count: cautionCount,           color: '#f59e0b' },
            { label: 'Healthy', count: healthyCount,           color: '#10b981' },
            { label: 'Total',   count: company.metrics.length, color: '#94a3b8' },
          ].map(({ label, count, color }) => (
            <div key={label}>
              <p className="text-2xl font-bold leading-none" style={{ color }}>{count}</p>
              <p className="text-xs text-slate-500 mt-0.5">{label}</p>
            </div>
          ))}

          <div className="flex-1 flex items-center">
            <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden flex">
              {healthyCount > 0 && (
                <div className="h-full bg-emerald-500"
                  style={{ width: `${(healthyCount / company.metrics.length) * 100}%` }} />
              )}
              {cautionCount > 0 && (
                <div className="h-full bg-amber-400"
                  style={{ width: `${(cautionCount / company.metrics.length) * 100}%` }} />
              )}
              {riskCount > 0 && (
                <div className="h-full bg-red-500"
                  style={{ width: `${(riskCount / company.metrics.length) * 100}%` }} />
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Body */}
      <div className="p-8">
        {company.description && (
          <p className="text-sm text-slate-600 leading-relaxed mb-6 max-w-3xl border-l-4 pl-4"
            style={{ borderColor: accent }}>
            {company.description}
          </p>
        )}

        <div className="flex items-center gap-3 mb-5">
          <h2 className="text-sm font-bold text-slate-700">Metric Scorecard</h2>
          <span className="text-xs text-slate-400">vs. {company.sector_name} sector benchmarks</span>

          <div className="ml-auto flex gap-1 bg-slate-100 p-1 rounded-lg">
            {[
              { key: 'all',     label: 'All' },
              { key: 'risk',    label: `Risk (${riskCount})` },
              { key: 'healthy', label: `Healthy (${healthyCount})` },
            ].map(t => (
              <button
                key={t.key}
                onClick={() => setTab(t.key)}
                className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
                  tab === t.key ? 'bg-white shadow text-indigo-600' : 'text-slate-500 hover:text-slate-800'
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        {visibleMetrics.length === 0 ? (
          <div className="py-12 text-center text-slate-400 text-sm">
            No metrics to display. Try a different filter.
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mb-10">
            {visibleMetrics.map(m => (
              <MetricCard
                key={m.db_metric_name}
                metric={m}
                companyId={company.id}
                sectorColor={accent}
                defaultRange="3y"
              />
            ))}
          </div>
        )}

        {/* Sector signals */}
        {def && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-10">
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-widest mb-4">
                Sector Signals to Watch
              </h3>
              <ul className="space-y-2.5">
                {def.signals.map((sig, i) => {
                  const [lead, ...rest] = sig.split(':')
                  return (
                    <li key={i} className="flex gap-2 text-xs text-slate-600 leading-relaxed">
                      <span className="w-1.5 h-1.5 rounded-full mt-1.5 shrink-0" style={{ background: accent }} />
                      <span>
                        <span className="font-semibold text-slate-800">{lead}:</span>
                        {rest.length > 0 && rest.join(':')}
                      </span>
                    </li>
                  )
                })}
              </ul>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-widest mb-4">
                Entrepreneurial Angles
              </h3>
              <ul className="space-y-3">
                {def.opportunities.map((opp, i) => (
                  <li key={i} className="text-xs leading-relaxed">
                    <span
                      className="inline-block font-bold mr-1.5 rounded px-1.5 py-0.5 text-white text-[10px]"
                      style={{ background: accent }}
                    >
                      {opp.label}
                    </span>
                    <span className="text-slate-600">{opp.desc}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        )}

        {/* Peers */}
        {peers.length > 0 && (
          <div>
            <h2 className="text-sm font-bold text-slate-700 mb-4">
              Peers in {company.sector_name}
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-3">
              {peers.map(p => {
                const ps = SCORE_STYLES[p.overall_score] ?? SCORE_STYLES.unknown
                return (
                  <button
                    key={p.id}
                    onClick={() => navigate(`/companies/${p.id}`)}
                    className="bg-white rounded-xl border border-slate-200 p-4 text-left hover:shadow-md hover:border-indigo-200 transition-all group"
                  >
                    <p className="text-sm font-semibold text-slate-800 group-hover:text-indigo-600 transition-colors leading-tight truncate">
                      {p.name}
                    </p>
                    {p.ticker && (
                      <p className="text-[10px] font-mono text-slate-400 mt-0.5">{p.ticker}</p>
                    )}
                    <div className="flex items-center justify-between mt-3">
                      <HealthScore score={p.overall_score} size="sm" />
                      {p.health_pct != null && (
                        <span className={`text-sm font-bold ${ps.text}`}>{p.health_pct}%</span>
                      )}
                    </div>
                  </button>
                )
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
