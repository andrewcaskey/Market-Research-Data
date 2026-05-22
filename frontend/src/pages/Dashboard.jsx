import { useState, useEffect } from 'react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell,
  LineChart, Line, CartesianGrid, Legend,
} from 'recharts'
import { api } from '../api'
import LayerTabs from '../components/LayerTabs'
import MetricCard from '../components/MetricCard'
import TimeRangeSelector from '../components/TimeRangeSelector'
import Badge from '../components/Badge'
import Spinner from '../components/Spinner'

const DYNAMIC_COLORS = { growth: '#16a34a', declining: '#ef4444', risk: '#f59e0b' }
const MACRO_COLORS = ['#6366f1', '#0ea5e9', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6', '#64748b']

function MacroSeriesChart({ series }) {
  if (!series?.length) return null

  const dateMap = {}
  series.forEach((s) => {
    s.series?.forEach((pt) => {
      if (!dateMap[pt.date]) dateMap[pt.date] = { date: pt.date.slice(0, 7) }
      dateMap[pt.date][s.metric_name] = pt.value
    })
  })
  const data = Object.values(dateMap).sort((a, b) => a.date.localeCompare(b.date))

  return (
    <ResponsiveContainer width="100%" height={200}>
      <LineChart data={data} margin={{ top: 4, right: 12, bottom: 0, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
        <XAxis dataKey="date" tick={{ fontSize: 10 }} tickLine={false} />
        <YAxis tick={{ fontSize: 10 }} tickLine={false} width={32} />
        <Tooltip
          contentStyle={{ fontSize: 11, borderRadius: 8, border: '1px solid #e2e8f0' }}
          labelStyle={{ fontWeight: 600 }}
        />
        <Legend iconType="circle" iconSize={8} wrapperStyle={{ fontSize: 10, paddingTop: 8 }} />
        {series.map((s, i) => (
          <Line
            key={s.metric_name}
            type="monotone"
            dataKey={s.metric_name}
            stroke={MACRO_COLORS[i % MACRO_COLORS.length]}
            strokeWidth={1.5}
            dot={false}
            isAnimationActive={false}
          />
        ))}
      </LineChart>
    </ResponsiveContainer>
  )
}

export default function Dashboard() {
  const [layers, setLayers]             = useState([])
  const [selected, setSelected]         = useState(null)
  const [metrics, setMetrics]           = useState([])
  const [dynamics, setDynamics]         = useState([])
  const [insights, setInsights]         = useState([])
  const [macroSeries, setMacroSeries]   = useState([])
  const [range, setRange]               = useState('1y')
  const [loading, setLoading]           = useState(true)
  const [macroLoading, setMacroLoading] = useState(false)

  useEffect(() => {
    api.layers().then((data) => {
      setLayers(data)
      setSelected(data[0])
    })
  }, [])

  useEffect(() => {
    if (!selected) return
    setLoading(true)
    Promise.all([
      api.metrics(selected.id),
      api.dynamics(selected.id),
      api.insights(selected.id),
    ]).then(([m, d, i]) => {
      setMetrics(m)
      setDynamics(d)
      setInsights(i)
      setLoading(false)
    })
  }, [selected])

  useEffect(() => {
    setMacroLoading(true)
    api.macroSeries(range)
      .then((data) => { setMacroSeries(data); setMacroLoading(false) })
      .catch(() => setMacroLoading(false))
  }, [range])

  const dynamicsChart = ['growth', 'declining', 'risk'].map((type) => ({
    type,
    count: dynamics.filter((d) => d.type === type).length,
  }))

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Market Dashboard</h1>
        <p className="text-slate-500 text-sm mt-1">
          2026 B2B Market Map — {selected?.description}
        </p>
      </div>

      <div className="flex flex-wrap items-center gap-4 mb-6">
        <LayerTabs layers={layers} selected={selected} onChange={setSelected} />
      </div>

      {loading ? (
        <Spinner />
      ) : (
        <>
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {metrics.map((m) => (
              <MetricCard
                key={m.id}
                label={m.metric_name}
                value={m.value}
                unit={m.unit}
                year={m.year}
                is_dated={m.is_dated}
              />
            ))}
          </div>

          <div className="mt-6 grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Macro time-series */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-sm font-semibold text-slate-700">Macro Indicators</h2>
                <TimeRangeSelector value={range} onChange={setRange} />
              </div>
              {macroLoading ? (
                <div className="flex items-center justify-center h-48 text-slate-300 text-sm">Loading…</div>
              ) : macroSeries.length === 0 ? (
                <div className="flex items-center justify-center h-48 text-slate-300 text-sm">
                  No macro series data yet — seed your FRED ingestion first.
                </div>
              ) : (
                <MacroSeriesChart series={macroSeries} />
              )}
              <p className="text-[10px] text-slate-400 mt-2">
                Sources: FRED (T10Y2Y, VIXCLS, BAMLH0A0HYM2, DFF, DCOILWTICO, DTWEXBGS)
              </p>
            </div>

            {/* Dynamics bar chart */}
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
              <h2 className="text-sm font-semibold text-slate-700 mb-4">Market Dynamics Breakdown</h2>
              <ResponsiveContainer width="100%" height={180}>
                <BarChart data={dynamicsChart} barCategoryGap="40%">
                  <XAxis dataKey="type" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
                  <Tooltip contentStyle={{ fontSize: 11, borderRadius: 8 }} />
                  <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                    {dynamicsChart.map((entry) => (
                      <Cell key={entry.type} fill={DYNAMIC_COLORS[entry.type]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="mt-6 bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
            <h2 className="text-sm font-semibold text-slate-700 mb-4">So-What Insights</h2>
            {insights.length === 0 ? (
              <p className="text-sm text-slate-400">No insights for this layer.</p>
            ) : (
              <ul className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {insights.map((ins) => (
                  <li key={ins.id} className="flex gap-3 items-start">
                    <Badge type={ins.category} />
                    <p className="text-sm text-slate-700 leading-snug">{ins.insight_text}</p>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
    </div>
  )
}
