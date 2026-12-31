// Traductions : un fichier JSON par langue dans src/locales. Une clé absente retombe sur la langue de secours puis sur l'anglais.
import { reactive } from 'vue'
import en from '../locales/en.json'

export const LANGS = [
  ['en', 'English'], ['fr', 'Français'], ['ee', 'Eʋegbe'], ['kbp', 'Kabɩyɛ'], ['es', 'Español'], ['pt', 'Português'], ['de', 'Deutsch'], ['ar', 'العربية'], ['zh', '中文'],
]
const files = import.meta.glob('../locales/*.json')
const FALLBACK = { ee: 'fr', kbp: 'fr' }     // langues encore partielles : le français prend le relais
const loaded = reactive({ en })
const state = reactive({ lang: 'en' })

async function load(lang) {
  if (loaded[lang] || !files[`../locales/${lang}.json`]) return
  loaded[lang] = (await files[`../locales/${lang}.json`]()).default
}

export async function setLang(lang) {
  if (!LANGS.some(l => l[0] === lang)) lang = 'en'
  await Promise.all([load(lang), FALLBACK[lang] && load(FALLBACK[lang])])
  state.lang = lang
  document.documentElement.lang = lang
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr'
  localStorage.setItem('a3d_lang', lang)
}

export function t(key, vars) {
  let s = loaded[state.lang]?.[key] ?? loaded[FALLBACK[state.lang]]?.[key] ?? en[key] ?? key
  if (typeof s === 'string' && vars) for (const k in vars) s = s.replaceAll(`{${k}}`, vars[k])
  return s
}
export const err = e => (en['e_' + e.code] ? t('e_' + e.code) : t('e_server'))
export const has = key => key in en

export const i18n = {
  get lang() { return state.lang },
  ready: setLang(localStorage.getItem('a3d_lang') || 'en'),
  install(app) { app.config.globalProperties.$t = t },
}
