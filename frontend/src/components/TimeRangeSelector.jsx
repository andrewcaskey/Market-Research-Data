const RANGES = [
  { key: '1y',  label: '1 Year' },
  { key: '3y',  label: '3 Years' },
  { key: '10y', label: '10 Years' },
]

export default function TimeRangeSelector({ value, onChange, className = '' }) {
  return (
    <div className={`flex gap-1 bg-slate-100 p-1 rounded-lg w-fit ${className}`}>
      {RANGES.map((r) => (
        <button
          key={r.key}
          onClick={() => onChange(r.key)}
          className={`px-3 py-1.5 rounded-md text-xs font-semibold transition-colors ${
            value === r.key
              ? 'bg-white shadow text-indigo-600'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          {r.label}
        </button>
      ))}
    </div>
  )
}
