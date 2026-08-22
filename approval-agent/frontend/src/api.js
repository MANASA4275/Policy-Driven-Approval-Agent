const BASE = '/api'

async function handle(res) {
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = body.detail || detail
    } catch {
      // response wasn't JSON; keep statusText
    }
    const err = new Error(detail)
    err.status = res.status
    throw err
  }
  return res.json()
}

export const api = {
  listRules: () => fetch(`${BASE}/rules`).then(handle),
  createRule: (raw_text, priority) =>
    fetch(`${BASE}/rules`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ raw_text, priority }),
    }).then(handle),
  editRule: (id, raw_text, priority) =>
    fetch(`${BASE}/rules/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ raw_text, priority }),
    }).then(handle),
  deleteRule: (id) => fetch(`${BASE}/rules/${id}`, { method: 'DELETE' }).then(handle),
  listClaims: () => fetch(`${BASE}/claims`).then(handle),
  runBatch: () => fetch(`${BASE}/run`, { method: 'POST' }).then(handle),
}
