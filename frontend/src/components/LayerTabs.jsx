export default function LayerTabs({ layers, selected, onChange }) {
  return (
    <div className="flex gap-1 bg-slate-100 p-1 rounded-lg w-fit">
      {layers.map((l) => (
        <button
          key={l.id}
          onClick={() => onChange(l)}
          className={`px-4 py-1.5 rounded-md text-sm font-medium transition-colors ${
            selected?.id === l.id
              ? 'bg-white shadow text-indigo-600 font-semibold'
              : 'text-slate-500 hover:text-slate-800'
          }`}
        >
          {l.name}
        </button>
      ))}
    </div>
  )
}
