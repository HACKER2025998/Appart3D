// État partagé : session, favoris, préférences, position et messages éphémères.
import { reactive, computed } from 'vue'
import { api, post, token } from './api.js'

const saved = key => { try { return JSON.parse(localStorage.getItem(key)) } catch { return null } }
// Devise et ville proposées d'après le fuseau horaire : aucune permission demandée au visiteur.
const zone = Intl.DateTimeFormat().resolvedOptions().timeZone || ''
const GUESS = [
  [/Lome|Porto-Novo|Ouagadougou|Abidjan|Dakar|Bamako|Niamey|Bissau/, 'XOF', [6.13, 1.22]], [/Accra/, 'GHS', [5.6, -0.19]], [/Lagos/, 'NGN', [6.45, 3.4]],
  [/London/, 'GBP', [51.5, -0.12]], [/^Europe/, 'EUR', [48.85, 2.35]], [/^Asia/, 'USD', [-8.65, 115.2]], [/^Africa/, 'USD', [6.13, 1.22]],
].find(([re]) => re.test(zone)) || [null, 'USD', null]

export const store = reactive({
  user: null,
  favorites: new Set(),
  currency: saved('a3d_currency') || GUESS[1],
  place: saved('a3d_place') || (GUESS[2] && { at: GUESS[2], exact: false }),
  notes: [],
  toasts: [],
})
export const unread = computed(() => store.notes.filter(n => !n.is_read).length)

export function toast(text, kind = 'ok') {
  const item = { id: Math.random(), text, kind }
  store.toasts.push(item)
  setTimeout(() => { store.toasts = store.toasts.filter(t => t.id !== item.id) }, 4200)
}

export function setCurrency(c) {
  store.currency = c
  localStorage.setItem('a3d_currency', JSON.stringify(c))
  if (store.user) api('/auth/me', { method: 'PATCH', body: { currency: c } }).catch(() => {})
}

// Position précise, uniquement après un clic du visiteur. Elle reste dans son navigateur.
export const locate = () => new Promise((ok, ko) => {
  if (!navigator.geolocation) return ko(new Error('geo_off'))
  navigator.geolocation.getCurrentPosition(p => {
    store.place = { at: [p.coords.latitude, p.coords.longitude], exact: true }
    localStorage.setItem('a3d_place', JSON.stringify(store.place))
    ok(store.place)
  }, () => ko(new Error('geo_off')), { timeout: 9000, maximumAge: 600000 })
})

export function distance([a, b], [c, d]) {
  const r = Math.PI / 180, h = Math.sin((c - a) * r / 2) ** 2 + Math.cos(a * r) * Math.cos(c * r) * Math.sin((d - b) * r / 2) ** 2
  return 12742 * Math.asin(Math.sqrt(h))
}

async function loadPersonal() {
  const [fav, notes] = await Promise.all([api('/favorites'), api('/notifications')])
  store.favorites = new Set(fav); store.notes = notes
}
export const refreshNotes = async () => { if (store.user) store.notes = await api('/notifications') }

export const session = { ready: Promise.resolve() }
export function restore() {
  if (token.get()) session.ready = api('/auth/me').then(async u => { store.user = u; await loadPersonal() }).catch(() => {})
}
export async function signIn({ token: t, user }) {
  token.set(t); store.user = user
  await loadPersonal().catch(() => {})
}
export async function signOut(everywhere = false) {
  await post('/auth/logout?everywhere=' + everywhere).catch(() => {})
  token.set(null); clear()
}
function clear() { store.user = null; store.favorites = new Set(); store.notes = [] }
window.addEventListener('a3d:signed-out', clear)

// Renvoie false si le visiteur doit d'abord se connecter.
export async function toggleFavorite(id) {
  if (!store.user) return false
  const had = store.favorites.has(id)
  had ? store.favorites.delete(id) : store.favorites.add(id)
  try { await api('/favorites/' + id, { method: had ? 'DELETE' : 'PUT' }) } catch { had ? store.favorites.add(id) : store.favorites.delete(id) }
  return true
}
