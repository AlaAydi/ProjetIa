const API_BASE = '';

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.error || `Erreur HTTP ${res.status}`);
  }
  return data;
}

export const api = {
  health: () => request('/api/health'),
  getCity: (seed, mode) => request(`/api/city?seed=${encodeURIComponent(seed)}&mode=${encodeURIComponent(mode)}`),
  runSearch: (payload) =>
    request('/api/search', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  runBattle: (payload) =>
    request('/api/search/battle', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  triggerEvent: (payload) =>
    request('/api/events/trigger', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  compareUtility: (payload) =>
    request('/api/utility/compare', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getFinalSimulation: (seed) => request(`/api/simulation/final?seed=${encodeURIComponent(seed)}`),
  getTheory: () => request('/api/theory'),
  renderMatplotlib: (payload) =>
    request('/api/city/matplotlib', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
};
