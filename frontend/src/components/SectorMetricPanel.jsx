import { useState, useEffect } from 'react'
import { api } from '../api'
import { SECTOR_METRICS, resolveSector, scoreMetric, SCORE_STYLES } from '../data/sectorMetrics'
import HealthScore from './HealthScore'
import Sparkline from './Sparkline'
import TimeRangeSelector from './TimeRangeSelector'

export default function SectorMetricPanel({ sectorName }) {
  const [range, setRange]       = useState('1y')
  const [snapshot, setSnapshot] = useState(null)
  const [loading, setLoading]   = useState(true)

  const key = resolveSector(sectorName)
  const def = key ? SECTOR_METRICS[key] : null

  useEffect(() => {
    if (!sectorName) return
    setLoading(true)
    api.sectorSnapshot(sectorName, range)
      .then((data) => { setSnapshot(data); setLoading(false) })
      .catch(() => {
        setSnapshot({ health: [], history: {} })
        setLoading(false)
      })
  }, [sectorName, range])

  if (!def) {
    return (
      <div className="px-5 py-4 text-sm text-slate-400 italic">
        No metric reference found for "{sectorName}".
      </div>
    )
  }

  const liveByKey = {}
  snapshot?.health?.forEach((h) => { liveByKey[h.db_metric_name] = h })

  return (
    <div className="px-5 pb-6 pt-2 bg-slate-50 border-t border-slate-100">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-xs font-semibold text-slate-500 uppercase tracking-widest">
          Key Metrics — {key}
        </h3>
        <TimeRangeSelector value={range} onChange={setRange} />
      </div>

      {/* Metrics grid */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
        {def.metrics.map((metric) => {
          const live = liveByKey[metric.dbMetricName]
          const currentValue = live?.current_value ?? null
          const score = currentValue != null ? scoreMetric(metric, currentValue) : 'unknown'
          const history = snapshot?.history?.[metric.dbMetricName] ?? []
          const s = SCORE_STYLES[score]

          return (
            <div
              key={metric.key}
              className="bg-white rounded-lg border border-slate-200 p-3 flex flex-col gap-1.5 hover:shadow-sm transition-shadow"
            >
              <div className="flex items-start justify-between gap-1">
                <p className="text-xs font-semibold text-slate-600 leading-tight flex-1">{metric.name}</p>
                <HealthScore score={score} size="sm" />
              </div>

              <div className="flex items-baseline gap-1">
                {currentValue != null ? (
                  <>
                    <span className={`text-xl font-bold leading-none ${s.text}`}>
                      {typeof currentValue === 'number'
                        ? currentValue.toLocaleString(undefined, { maximumFractionDigits: 2 })
                        : currentValue}
                    </span>
                    <span className="text-xs text-slate-400">{metric.unit}</span>
                  </>
                ) : (
                  <span className="text-sm text-slate-300 italic">
                    {loading ? 'Loading…' : 'No data'}
                  </span>
                )}
              </div>

              <Sparkline series={history} color={def.color} height={48} />

              <p className="text-[10px] text-slate-400 leading-tight border-t border-slate-100 pt-1.5 mt-0.5">
                {metric.range}
              </p>
            </div>
          )
        })}
      </div>

      {/* Signals + Opportunities */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-widest mb-3">
            What Movements Signal
          </h4>
          <ul className="space-y-2">
            {def.signals.map((sig, i) => {
              const [lead, ...rest] = sig.split(':')
              return (
                <li key={i} className="flex gap-2 text-xs text-slate-600 leading-relaxed">
                  <span className="w-1.5 h-1.5 rounded-full mt-1.5 shrink-0" style={{ background: def.color }} />
                  <span>
                    <span className="font-semibold text-slate-800">{lead}:</span>
                    {rest.length > 0 && `:${rest.join(':')}`}
                  </span>
                </li>
              )
            })}
          </ul>
        </div>

        <div className="bg-white rounded-lg border border-slate-200 p-4">
          <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-widest mb-3">
            Entrepreneurial Opportunities
          </h4>
          <ul className="space-y-2.5">
            {def.opportunities.map((opp, i) => (
              <li key={i} className="text-xs leading-relaxed">
                <span
                  className="inline-block font-bold mr-1.5 rounded px-1 py-0.5 text-white text-[10px]"
                  style={{ background: def.color }}
                >
                  {opp.label}
                </span>
                <span className="text-slate-600">{opp.desc}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  )
}
