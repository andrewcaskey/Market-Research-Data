const BASE = '/api'

async function get(path) {
  const res = await fetch(`${BASE}${path}`)
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
  return res.json()
}

export const api = {
  // ── existing ──────────────────────────────────────────────
  layers: () => get('/layers'),

  metrics: (layerId, dated) => {
    const q = dated !== undefined ? `?dated=${dated}` : ''
    return get(`/layers/${layerId}/metrics${q}`)
  },

  sectors: (layerId) => get(`/layers/${layerId}/sectors`),

  dynamics: (layerId, type) => {
    const q = type ? `?type=${type}` : ''
    return get(`/layers/${layerId}/dynamics${q}`)
  },

  insights: (layerId, category) => {
    const q = category ? `?category=${category}` : ''
    return get(`/layers/${layerId}/insights${q}`)
  },

  corridors: () => get('/utah/corridors'),

  employers: (corridorId) => {
    const q = corridorId !== undefined ? `?corridor=${corridorId}` : ''
    return get(`/utah/employers${q}`)
  },

  comparesector: (name) => get(`/sectors/compare?name=${encodeURIComponent(name)}`),

  search: (q) => get(`/search?q=${encodeURIComponent(q)}`),

  // ── sector metrics integration ────────────────────────────
  sectorHealth: (sectorName) =>
    get(`/sector-metrics/health?sector=${encodeURIComponent(sectorName)}`),

  sectorHistory: (sectorName, dbMetricName, range = '1y') =>
    get(
      `/sector-metrics/history?sector=${encodeURIComponent(sectorName)}&metric=${encodeURIComponent(dbMetricName)}&range=${range}`
    ),

  sectorSnapshot: (sectorName, range = '1y') =>
    get(
      `/sector-metrics/snapshot?sector=${encodeURIComponent(sectorName)}&range=${range}`
    ),

  macroSeries: (range = '1y') => get(`/macro/series?range=${range}`),

  // ── company metrics ───────────────────────────────────────
  companies: (opts = {}) => {
    const p = new URLSearchParams()
    if (opts.sector) p.set('sector', opts.sector)
    if (opts.state)  p.set('state',  opts.state)
    if (opts.score)  p.set('score',  opts.score)
    if (opts.q)      p.set('q',      opts.q)
    if (opts.limit)  p.set('limit',  opts.limit)
    if (opts.offset) p.set('offset', opts.offset)
    const qs = p.toString()
    return get(`/companies${qs ? `?${qs}` : ''}`)
  },

  company: (id) => get(`/companies/${id}`),

  companyHistory: (id, metric, range = '3y') =>
    get(`/companies/${id}/history?metric=${encodeURIComponent(metric)}&range=${range}`),

  companyPeers: (id) => get(`/companies/${id}/peers`),

  ingestCompany: (body) => {
    return fetch(`${BASE}/companies/ingest`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(res => {
      if (!res.ok) throw new Error(`${res.status} ${res.statusText}`)
      return res.json()
    })
  },

  // ── Live intelligence ─────────────────────────────────────────────────────
  signals: (opts = {}) => {
    const p = new URLSearchParams()
    if (opts.source)      p.set('source', opts.source)
    if (opts.signal_type) p.set('signal_type', opts.signal_type)
    if (opts.sector)      p.set('sector', opts.sector)
    if (opts.geo)         p.set('geo', opts.geo)
    if (opts.limit)       p.set('limit', opts.limit)
    if (opts.offset)      p.set('offset', opts.offset)
    const qs = p.toString()
    return get(`/signals${qs ? `?${qs}` : ''}`)
  },

  liveInsights: (opts = {}) => {
    const p = new URLSearchParams()
    if (opts.sector)    p.set('sector', opts.sector)
    if (opts.sentiment) p.set('sentiment', opts.sentiment)
    if (opts.days)      p.set('days', opts.days)
    if (opts.limit)     p.set('limit', opts.limit)
    const qs = p.toString()
    return get(`/insights/live${qs ? `?${qs}` : ''}`)
  },

  alerts: (opts = {}) => {
    const p = new URLSearchParams()
    if (opts.urgency)           p.set('urgency', opts.urgency)
    if (opts.sector)            p.set('sector', opts.sector)
    if (opts.include_dismissed) p.set('include_dismissed', opts.include_dismissed)
    if (opts.limit)             p.set('limit', opts.limit)
    const qs = p.toString()
    return get(`/alerts${qs ? `?${qs}` : ''}`)
  },

  dismissAlert: (id) =>
    fetch(`${BASE}/alerts/${id}/dismiss`, { method: 'PATCH' }).then(res => {
      if (!res.ok) throw new Error(`${res.status}`)
      return res.json()
    }),

  latestBrief: () => get('/briefs/latest').catch(() => null),

  briefs: (opts = {}) => {
    const p = new URLSearchParams()
    if (opts.limit) p.set('limit', opts.limit)
    const qs = p.toString()
    return get(`/briefs${qs ? `?${qs}` : ''}`)
  },

  // ── Problems ──────────────────────────────────────────────────────────────
  problems: (opts = {}) => {
    const p = new URLSearchParams()
    if (opts.problem_type) p.set('problem_type', opts.problem_type)
    if (opts.urgency)      p.set('urgency', opts.urgency)
    if (opts.status)       p.set('status', opts.status)
    if (opts.sector)       p.set('sector', opts.sector)
    const qs = p.toString()
    return get(`/problems${qs ? `?${qs}` : ''}`)
  },

  problemDetail: (id) => get(`/problems/${id}`),

  linkProblemCompany: (id, body) =>
    fetch(`${BASE}/problems/${id}/companies`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(res => { if (!res.ok) throw new Error(`${res.status}`); return res.json() }),

  updateProblemStatus: (id, status) =>
    fetch(`${BASE}/problems/${id}/status`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    }).then(res => { if (!res.ok) throw new Error(`${res.status}`); return res.json() }),

  unlinkProblemCompany: (problemId, companyId) =>
    fetch(`${BASE}/problems/${problemId}/companies/${companyId}`, { method: 'DELETE' })
      .then(res => { if (!res.ok) throw new Error(`${res.status}`); return res.json() }),
}
