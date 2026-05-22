import { LineChart, Line, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts'

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div className="bg-slate-800 text-white text-xs px-2 py-1.5 rounded shadow-lg">
      <p className="font-semibold">{payload[0].value?.toFixed(2)}</p>
      <p className="text-slate-400">{label}</p>
    </div>
  )
}

export default function Sparkline({ series = [], color = '#6366f1', benchmark, height = 56 }) {
  if (!series.length) {
    return (
      <div className="flex items-center justify-center text-slate-300 text-xs" style={{ height }}>
        no data
      </div>
    )
  }

  const data = series.map((p) => ({
    date: p.date?.slice(0, 7) ?? p.date,
    value: p.value,
  }))

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 4, right: 2, bottom: 0, left: 2 }}>
        {benchmark !== undefined && (
          <ReferenceLine y={benchmark} stroke="#94a3b8" strokeDasharray="3 3" strokeWidth={1} />
        )}
        <Tooltip content={<CustomTooltip />} />
        <Line
          type="monotone"
          dataKey="value"
          stroke={color}
          strokeWidth={1.5}
          dot={false}
          activeDot={{ r: 3, strokeWidth: 0, fill: color }}
          isAnimationActive={false}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
