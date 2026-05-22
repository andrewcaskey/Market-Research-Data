export default function EmptyState({ message = 'No data available' }) {
  return (
    <div className="flex flex-col items-center justify-center py-16 text-slate-400">
      <span className="text-4xl mb-3">◎</span>
      <p className="text-sm">{message}</p>
    </div>
  )
}
