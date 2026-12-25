// The number checker of the demo. It runs in the browser and compares each cited number with the trace.
export function source(data, item, n) {
  const [low, high] = data.bands[n.variable]
  const x = item.traces[n.variable]
  if (n.field === 'value') return x[n.second]
  if (n.field === 'low') return low[n.second]
  if (n.field === 'high') return high[n.second]
  if (n.field === 'second') return n.second
  return x.filter((v, s) => v < low[s] || v > high[s]).length
}

export const right = (data, item, n) => Number(n.written) === source(data, item, n)

export const wrong = (data, item, draft) =>
  draft.flat().filter(part => typeof part === 'object' && !right(data, item, part))

export const frozen = item => Object.keys(item.traces).filter(v => item.traces[v].every(x => x === item.traces[v][0]))
