import { useState, useEffect } from 'react'
import { api } from '../api'
import LayerTabs from '../components/LayerTabs'
import Badge from '../components/Badge'
import Spinner from '../components/Spinner'
import EmptyState from '../components/EmptyState'

const CATEGORIES = ['targeting', 'timing', 'risk']
const CARD_BORDER = { targeting: 'border-l-indigo-400', timing: 'border-l-violet-400', risk: 'border-l-red-400' }

export default function Insights() {
  const [layers, setLayers] = useState([])
  const [selected, setSelected] = useState(null)
  const [insights, setInsights] = useState([])
  const [catFilter, setCatFilter] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api.layers().then((data) => {
      setLayers(data)
      setSelected(data[0])
    })
  }, [])

  useEffect(() => {
    if (!selected) return
    setLoading(true)
    api.insights(selected.id).then((data) => {
      setInsights(data)
      setLoading(false)
    })
  }, [selected])

  const visible = catFilter ? insights.filter((i) => i.category === catFilter) : insights

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">So-What Insights</h1>
        <p className="text-slate-500 text-sm mt-1">Actionable takeaways for B2B sellers</p>
      </div>

      <div className="flex flex-wrap gap-4 items-center">
        <LayerTabs layers={layers} selected={selected} onChange={setSelected} />
        <div className="flex gap-1">
          <button
            onClick={() => setCatFilter(null)}
            className={`px-3 py-1.5 text-xs rounded-md font-medium border transition-colors ${!catFilter ? 'bg-slate-800 text-white border-slate-800' : 'bg-white text-slate-500 border-slate-200 hover:border-slate-400'}`}
          >
            All
          </button>
          {CATEGORIES.map((c) => (
            <button
              key={c}
              onClick={() => setCatFilter(catFilter === c ? null : c)}
              className={`px-3 py-1.5 text-xs rounded-md font-medium border transition-colors ${catFilter === c ? 'bg-slate-800 text-white border-slate-800' : 'bg-white text-slate-500 border-slate-200 hover:border-slate-400'}`}
            >
              {c}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <Spinner />
      ) : visible.length === 0 ? (
        <div className="mt-6"><EmptyState /></div>
      ) : (
        <div className="mt-6 grid grid-cols-1 md:grid-cols-2 gap-4">
          {visible.map((ins) => (
            <div
              key={ins.id}
              className={`bg-white rounded-xl border border-slate-200 border-l-4 ${CARD_BORDER[ins.category] ?? 'border-l-slate-300'} p-5 shadow-sm`}
            >
              <div className="flex items-center gap-2 mb-2">
                <Badge type={ins.category} />
                <span className="text-xs text-slate-400">
                  {layers.find((l) => l.id === ins.geo_layer_id)?.name}
                </span>
              </div>
              <p className="text-sm text-slate-800 leading-relaxed">{ins.insight_text}</p>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
