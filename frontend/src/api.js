async function request(url, options) {
  const res = await fetch(url, options)
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  return res.json()
}

export function fetchOverview() {
  return request('/api/overview')
}

export function fetchHistory(symbol, days) {
  return request(`/api/history/${symbol}?days=${days}`)
}

export function fetchAlerts() {
  return request('/api/alerts')
}

export function createAlert(payload) {
  return request('/api/alerts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
}

export function deleteAlert(id) {
  return request(`/api/alerts/${id}`, { method: 'DELETE' })
}

export function refreshMarket() {
  return request('/api/refresh', { method: 'POST' })
}
