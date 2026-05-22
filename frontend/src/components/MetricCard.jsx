export default function MetricCard({ label, value, unit, year, is_dated }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 flex flex-col gap-1 shadow-sm hover:shadow-md transition-shadow">
      <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide leading-none">
        {label}
        {is_dated && (
          <span className="ml-2 text-amber-500" title="Data older than 2023">⚠ dated</span>
        )}
      </p>
      <p className="text-2xl font-bold text-slate-900 leading-tight">{value ?? '—'}</p>
      <p className="text-xs text-slate-500">{unit}{year ? ` · ${year}` : ''}</p>
    </div>
  )
}
