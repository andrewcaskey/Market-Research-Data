import { SCORE_STYLES } from '../data/sectorMetrics'

export default function HealthScore({ score = 'unknown', size = 'md' }) {
  const s = SCORE_STYLES[score] ?? SCORE_STYLES.unknown
  const sz = size === 'sm' ? 'text-xs px-1.5 py-0.5 gap-1' : 'text-xs px-2 py-1 gap-1.5'
  return (
    <span className={`inline-flex items-center rounded-full border font-semibold ${sz} ${s.bg} ${s.text}`}>
      <span className={`w-1.5 h-1.5 rounded-full shrink-0 ${s.dot}`} />
      {s.label}
    </span>
  )
}
