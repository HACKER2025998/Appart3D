// Tous les appels à FastAPI passent ici. Les erreurs portent un code (ex. « dates_taken ») traduit par err() dans i18n.js.
const KEY = 'a3d_token'
export const token = {
  get: () => localStorage.getItem(KEY),
  set: v => (v ? localStorage.setItem(KEY, v) : localStorage.removeItem(KEY)),
}

export async function api(path, { method = 'GET', body, raw } = {}) {
  const t = token.get()
  let res
  try {
    res = await fetch('/api' + path, {
      method,
      headers: { ...(raw ? { 'Content-Type': 'application/octet-stream' } : body ? { 'Content-Type': 'application/json' } : {}), ...(t ? { Authorization: 'Bearer ' + t } : {}) },
      body: raw || (body ? JSON.stringify(body) : undefined),
    })
  } catch {
    throw Object.assign(new Error('network'), { code: 'network' })
  }
  const data = await res.json().catch(() => ({}))
  if (res.ok) return data
  const code = typeof data.detail === 'string' ? data.detail : res.status === 422 ? 'form_invalid' : 'server'
  if (res.status === 401 && t && code === 'session_expired') { token.set(null); window.dispatchEvent(new Event('a3d:signed-out')) }
  throw Object.assign(new Error(code), { code, status: res.status })
}
export const post = (path, body) => api(path, { method: 'POST', body: body || {} })
