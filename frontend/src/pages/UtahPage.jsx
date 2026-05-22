import { useState, useEffect } from 'react'
import { api } from '../api'
import Spinner from '../components/Spinner'

const INTENSITY_COLOR = {
  'Very High': 'bg-red-100 text-red-700',
  'High': 'bg-orange-100 text-orange-700',
  'Medium-High': 'bg-amber-100 text-amber-700',
  'Emerging / Medium-Low': 'bg-green-100 text-green-700',
}

export default function UtahPage() {
  const [corridors, setCorridors] = useState([])
  const [employers, setEmployers] = useState([])
  const [selected, setSelected] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([api.corridors(), api.employers()]).then(([c, e]) => {
      setCorridors(c)
      setEmployers(e)
      setLoading(false)
    })
  }, [])

  const visibleEmployers = selected
    ? employers.filter((e) => e.corridor_id === selected)
    : employers

  if (loading) return <div className="p-8"><Spinner /></div>

  return (
    <div className="p-8 max-w-7xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Utah Sales Map</h1>
        <p className="text-slate-500 text-sm mt-1">Sales corridors and anchor employers</p>
      </div>

      {/* Corridors */}
      <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wide mb-3">Sales Corridors</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-8">
        {corridors.map((c) => (
          <button
            key={c.id}
            onClick={() => setSelected(selected === c.id ? null : c.id)}
            className={`text-left bg-white rounded-xl border p-5 shadow-sm hover:shadow-md transition-all ${selected === c.id ? 'border-indigo-400 ring-2 ring-indigo-100' : 'border-slate-200'}`}
          >
            <div className="flex items-start justify-between gap-2 mb-2">
              <h3 className="font-semibold text-slate-800">{c.corridor_name}</h3>
              <span className={`text-xs font-semibold px-2 py-0.5 rounded-full shrink-0 ${INTENSITY_COLOR[c.competitive_intensity] ?? 'bg-slate-100 text-slate-600'}`}>
                {c.competitive_intensity}
              </span>
            </div>
            <div className="flex flex-wrap gap-1.5 mb-3">
              {(c.dominant_sectors || []).map((s) => (
                <span key={s} className="text-xs bg-slate-100 text-slate-600 px-2 py-0.5 rounded-full">{s}</span>
              ))}
            </div>
            <p className="text-xs text-slate-500 leading-relaxed">{c.entry_tactics}</p>
            {c.notes && <p className="text-xs text-indigo-600 mt-2 font-medium">{c.notes}</p>}
          </button>
        ))}
      </div>

      {/* Employers */}
      <div className="flex items-center justify-between mb-3">
        <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wide">
          Anchor Employers {selected ? `— ${corridors.find(c => c.id === selected)?.corridor_name}` : '(All)'}
        </h2>
        {selected && (
          <button onClick={() => setSelected(null)} className="text-xs text-indigo-600 hover:underline">
            Show all
          </button>
        )}
      </div>
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="bg-slate-50 border-b border-slate-100">
              <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Employer</th>
              <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Industry</th>
              <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Corridor</th>
              <th className="text-left px-5 py-3 text-xs font-semibold text-slate-500 uppercase tracking-wide">Notes</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {visibleEmployers.map((e) => (
              <tr key={e.id} className="hover:bg-slate-50">
                <td className="px-5 py-4 font-semibold text-slate-800">{e.employer_name}</td>
                <td className="px-5 py-4 text-slate-600">{e.industry}</td>
                <td className="px-5 py-4 text-slate-500">{corridors.find(c => c.id === e.corridor_id)?.corridor_name ?? '—'}</td>
                <td className="px-5 py-4 text-slate-500 text-xs max-w-xs">{e.notes}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
