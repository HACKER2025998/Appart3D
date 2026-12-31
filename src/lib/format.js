// Argent et dates. Les prix sont stockés en dollars ; les autres devises sont une conversion indicative.
import { store } from './store.js'
import { i18n } from './i18n.js'

// Taux indicatifs pour 1 USD, à remplacer par ceux du prestataire de paiement. Le franc CFA suit l'euro (1 EUR = 655,957 XOF).
const EUR = 0.86
export const RATES = { USD: 1, EUR, XOF: EUR * 655.957, GHS: 11, NGN: 1450, GBP: 0.75 }
export const locale = () => ({ ee: 'fr', kbp: 'fr' })[i18n.lang] || i18n.lang

export function money(cents, currency = store.currency) {
  const v = cents / 100 * RATES[currency]
  const big = ['XOF', 'NGN'].includes(currency)
  const digits = big || Number.isInteger(+v.toFixed(2)) || v >= 1000 ? 0 : currency === 'USD' ? 2 : 0
  return new Intl.NumberFormat(locale(), { style: 'currency', currency, currencyDisplay: 'narrowSymbol', minimumFractionDigits: digits, maximumFractionDigits: digits }).format(big ? Math.round(v / 100) * 100 : v)
}
export const usd = cents => new Intl.NumberFormat(locale(), { style: 'currency', currency: 'USD', currencyDisplay: 'narrowSymbol' }).format(cents / 100)

// Les dates de séjour sont des jours civils « AAAA-MM-JJ », jamais des instants : pas de décalage horaire possible.
export const iso = d => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
export const day = s => { const [y, m, d] = s.slice(0, 10).split('-').map(Number); return new Date(y, m - 1, d) }
export const addDays = (s, n) => { const d = day(s); d.setDate(d.getDate() + n); return iso(d) }
export const nights = (a, b) => Math.round((day(b) - day(a)) / 864e5)
export const today = () => iso(new Date())
export const date = (s, o = { day: 'numeric', month: 'short', year: 'numeric' }) => new Intl.DateTimeFormat(locale(), o).format(day(s))
export const range = (a, b) => new Intl.DateTimeFormat(locale(), { day: 'numeric', month: 'short' }).formatRange(day(a), day(b))
