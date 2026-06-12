const get = (path) => fetch(path).then(r => {
  if (!r.ok) throw new Error(`${path} → ${r.status}`)
  return r.json()
})

export const api = {
  executive: () => get('/api/kpis/executive'),
  kpis: () => get('/api/kpis'),
  financial: () => get('/api/kpis/financial'),
  regions: () => get('/api/kpis/regions'),
  alerts: () => get('/api/alerts'),
  runRules: () => fetch('/api/alerts/run', { method: 'POST' }).then(r => r.json()),
  vehicles: () => get('/api/vehicles'),
  power: () => get('/api/power'),
  water: () => get('/api/water'),
  moves: () => get('/api/moves'),
  actions: () => get('/api/actions'),
  recommendations: () => get('/api/recommendations'),
  workflow: () => get('/api/workflow'),
  rules: () => get('/api/rules'),
  aiRecs: () => get('/api/ai/recommendations'),
}
