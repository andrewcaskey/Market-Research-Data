import { useState, useEffect } from 'react'
import { api } from '../api'
import LayerTabs from '../components/LayerTabs'
import Badge from '../components/Badge'
import Spinner from '../components/Spinner'
import EmptyState from '../components/EmptyState'

const TYPES = ['growth', 'declining', 'risk']
const BORDER = { growth: 'border-green-400', declining: 'border-red-400', risk: 'border-amber-400' }
const HEADER_BG = { growth: 'bg-green-50', declining: 'bg-red-50', risk: 'bg-amber-50' }

export default function Dynamics() {
  const [layers, setLayers] = useState([])
  const [selected, setSelected] = useState(null)
  const [dynamics, setDynamics] = useState([])
  const [typeFilter, setTypeFilter] = useState(null)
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
    api.dynamics(selected.id).then((data) => {
      setDynamics(data)
      setLoading(false)
    })
  }, [selected])

  const visible = typeFilter ? dynamics.filter((d) => d.type === typeFilter) : dynamics
  const grouped = TYPES.reduce((acc, t) => {
    acc[t] = visible.filter((d) => d.type === t)
    return acc
  }, {})

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Market Dynamics</h1>
        <p className="text-slate-500 text-sm mt-1">Growth drivers, declining sectors, and key risks</p>
      </div>

      <div className="flex flex-wrap gap-4 items-center">
        <LayerTabs layers={layers} selected={selected} onChange={setSelected} />
        <div className="flex gap-1">
          <button
            onClick={() => setTypeFilter(null)}
            className={`px-3 py-1.5 text-xs rounded-md font-medium border transition-colors ${!typeFilter ? 'bg-slate-800 text-white border-slate-800' : 'bg-white text-slate-500 border-slate-200 hover:border-slate-400'}`}
          >
            All
          </button>
          {TYPES.map((t) => (
            <button
              key={t}
              onClick={() => setTypeFilter(typeFilter === t ? null : t)}
              className={`px-3 py-1.5 text-xs rounded-md font-medium border transition-colors ${typeFilter === t ? 'bg-slate-800 text-white border-slate-800' : 'bg-white text-slate-500 border-slate-200 hover:border-slate-400'}`}
            >
              {t}
            </button>
          ))}
        </div>
      </div>

      {loading ? (
        <Spinner />
      ) : visible.length === 0 ? (
        <div className="mt-6"><EmptyState /></div>
      ) : (
        <div className="mt-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
          {TYPES.map((type) =>
            grouped[type].length === 0 ? null : (
              <div key={type}>
                <div className={`flex items-center gap-2 px-4 py-2.5 rounded-t-xl ${HEADER_BG[type]} border border-b-0 border-slate-200`}>
                  <Badge type={type} />
                  <span className="text-xs font-semibold text-slate-600">{grouped[type].length} items</span>
                </div>
                <div className="border border-slate-200 rounded-b-xl overflow-hidden divide-y divide-slate-100">
                  {grouped[type].map((d) => (
                    <div key={d.id} className={`px-4 py-3 bg-white border-l-4 ${BORDER[type]} hover:bg-slate-50 transition-colors`}>
                      <p className="text-sm text-slate-800 leading-snug">{d.description}</p>
                      {d.time_horizon && (
                        <p className="text-xs text-slate-400 mt-1">{d.time_horizon}</p>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )
          )}
        </div>
      )}
    </div>
  )
}
