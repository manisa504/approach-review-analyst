import { useState } from 'react'

const W = 720, H = 206, L = 52, R = 12, T = 18, B = 38

export default function Chart({ name, unit, values, low, high, cited, chosen }) {
  const [at, setAt] = useState(null)
  const all = [...values, ...low, ...high]
  const min = Math.min(...all), max = Math.max(...all)
  const x = s => L + (s * (W - L - R)) / 159
  const y = v => T + ((max - v) * (H - T - B)) / (max - min)
  const line = a => a.map((v, s) => `${x(s)},${y(v)}`)
  const digits = max - min < 5 ? 1 : 0
  const second = at ?? chosen
  const go = s => setAt(Math.max(0, Math.min(159, s)))
  const move = e => {
    const box = e.currentTarget.getBoundingClientRect()
    go(Math.round((((e.clientX - box.left) * W) / box.width - L) * 159 / (W - L - R)))
  }
  const key = e => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key]
    if (step) { e.preventDefault(); go((second ?? 0) + step) }
  }
  return (
    <figure>
      <figcaption><b>{name}</b>, in {unit}</figcaption>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" tabIndex="0" aria-label={`${name} for 160 seconds. Use the left and right arrow keys to read each second.`}
        onPointerMove={move} onPointerLeave={() => setAt(null)} onKeyDown={key} onBlur={() => setAt(null)}>
        {[min, (min + max) / 2, max].map(v => (
          <g key={v}><line className="grid" x1={L} x2={W - R} y1={y(v)} y2={y(v)} /><text x={L - 6} y={y(v) + 4} textAnchor="end">{v.toFixed(digits)}</text></g>
        ))}
        {[0, 40, 80, 120, 159].map(s => <text key={s} x={x(s)} y={H - 8} textAnchor={s === 159 ? 'end' : 'middle'}>{s === 0 ? '0 s' : s}</text>)}
        <polygon className="band" points={[...line(low), ...line(high).reverse()].join(' ')} />
        <polyline className="trace" points={line(values).join(' ')} />
        {second != null && <line className="cross" x1={x(second)} x2={x(second)} y1={T} y2={H - B} />}
        {cited.map(s => <circle key={s} className={s === chosen ? 'dot chosen' : 'dot'} cx={x(s)} cy={y(values[s])} r={s === chosen ? 8 : 5} />)}
      </svg>
      <p className="quiet" aria-live="polite">
        {second == null ? 'Point at the chart to read each second.' : `Second ${second}: ${values[second]}. Normal: ${low[second]} to ${high[second]}.`}
      </p>
    </figure>
  )
}
