import { useState, useRef } from 'react'
import { api } from '../api'
import Badge from '../components/Badge'
import Spinner from '../components/Spinner'

const TABLE_LABELS = {
  macro_metrics: 'Macro Metric',
  industry_sectors: 'Industry Sector',
  market_dynamics: 'Market Dynamic',
  so_what_insights: 'Insight',
  sales_corridors: 'Sales Corridor',
  anchor_employers: 'Anchor Employer',
}

function highlight(text, query) {
  if (!query) return text
  const idx = text.toLowerCase().indexOf(query.toLowerCase())
  if (idx === -1) return text
  return (
    <>
      {text.slice(0, idx)}
      <mark className="bg-yellow-200 rounded px-0.5">{text.slice(idx, idx + query.length)}</mark>
      {text.slice(idx + query.length)}
    </>
  )
}

export default function SearchPage() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const timer = useRef(null)

  function handleChange(e) {
    const val = e.target.value
    setQuery(val)
    clearTimeout(timer.current)
    if (val.length < 2) { setResults([]); setSearched(false); return }
    timer.current = setTimeout(() => {
      setLoading(true)
      setSearched(true)
      api.search(val).then((data) => {
        setResults(data)
        setLoading(false)
      }).catch(() => setLoading(false))
    }, 350)
  }

  const grouped = results.reduce((acc, r) => {
    if (!acc[r.table]) acc[r.table] = []
    acc[r.table].push(r)
    return acc
  }, {})

  return (
    <div className="p-8 max-w-4xl mx-auto">
      <div className="mb-6">
        <h1 className="text-2xl font-bold text-slate-900">Search</h1>
        <p className="text-slate-500 text-sm mt-1">Full-text search across all tables</p>
      </div>

      <div className="relative">
        <span className="absolute left-4 top-1/2 -translate-y-1/2 text-slate-400 text-lg">⌕</span>
        <input
          type="text"
          value={query}
          onChange={handleChange}
          placeholder="Search for sectors, metrics, employers, insights..."
          className="w-full pl-11 pr-4 py-3 bg-white border border-slate-200 rounded-xl shadow-sm text-sm focus:outline-none focus:ring-2 focus:ring-indigo-300 focus:border-indigo-400 transition"
        />
      </div>

      {loading && <Spinner />}

      {!loading && searched && results.length === 0 && (
        <div className="mt-8 text-center text-slate-400 text-sm">No results for "{query}"</div>
      )}

      {!loading && Object.entries(grouped).map(([table, rows]) => (
        <div key={table} className="mt-6">
          <h2 className="text-xs font-semibold text-slate-400 uppercase tracking-widest mb-2 flex items-center gap-2">
            {TABLE_LABELS[table] ?? table}
            <span className="bg-slate-100 text-slate-500 px-1.5 py-0.5 rounded-full text-xs">{rows.length}</span>
          </h2>
          <div className="space-y-2">
            {rows.map((r) => (
              <div key={`${r.table}-${r.id}`} className="bg-white border border-slate-200 rounded-lg px-4 py-3 shadow-sm">
                <p className="text-sm font-medium text-slate-800">
                  {highlight(r.matched_text, query)}
                </p>
                <div className="flex flex-wrap gap-3 mt-1.5">
                  {Object.entries(r.record).map(([k, v]) =>
                    v != null ? (
                      <span key={k} className="text-xs text-slate-400">
                        <span className="text-slate-500 font-medium">{k}:</span> {String(v)}
                      </span>
                    ) : null
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      ))}
    </div>
  )
}
