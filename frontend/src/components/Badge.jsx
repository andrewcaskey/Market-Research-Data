const styles = {
  growth:    'bg-green-100 text-green-700 border-green-200',
  declining: 'bg-red-100 text-red-700 border-red-200',
  risk:      'bg-amber-100 text-amber-700 border-amber-200',
  targeting: 'bg-indigo-100 text-indigo-700 border-indigo-200',
  timing:    'bg-violet-100 text-violet-700 border-violet-200',
  default:   'bg-slate-100 text-slate-600 border-slate-200',
}

export default function Badge({ type, label }) {
  const cls = styles[type] ?? styles.default
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-xs font-semibold border ${cls}`}>
      {label ?? type}
    </span>
  )
}
