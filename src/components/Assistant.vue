<!-- Assistant de la vitrine. Il fonctionne sans serveur : il reconnaît ville, budget, type, voyageurs et quelques questions.
     Pour brancher un vrai modèle, remplacer la fonction answer() par un appel à l'API. -->
<script setup>
import { nextTick, onBeforeUnmount, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from './Icon.vue'
import { api } from '../lib/api.js'
import { i18n, t } from '../lib/i18n.js'
import { locale, money, RATES } from '../lib/format.js'
import { store } from '../lib/store.js'
const router = useRouter(), open = ref(false), text = ref(''), log = ref([]), list = ref(), hearing = ref(false), speak = ref(false)
const Speech = window.SpeechRecognition || window.webkitSpeechRecognition
let rec, homes
const plain = s => s.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')

async function answer(q) {
  homes ||= await api('/homes')
  const s = plain(q)
  if (/\b(pay|paie|payer|payment|paiement|money|card|carte)/.test(s)) return { text: t('bot_pay') }
  if (/\b(cancel|annul)/.test(s)) return { text: t('bot_cancel') }
  if (/\b(otp|code|password|mot de passe|login|connexion)/.test(s)) return { text: t('bot_login') }
  let found = homes
  const city = homes.map(h => h.city).find(c => s.includes(plain(c))), type = ['villa', 'loft', 'apartment'].find(k => s.includes(k) || s.includes(plain(t('type_' + k)))) || (/\bappart/.test(s) && 'apartment')
  const num = [...s.matchAll(/(\d[\d ]*)\s*(\p{L}*)/gu)].map(m => [+m[1].replace(/ /g, ''), m[2]])
  const people = num.find(([n, w]) => n <= 12 && /^(pe|gue|voy|inv|adult)/.test(w))?.[0], beds = num.find(([n, w]) => n <= 9 && /^(bed|cham|room)/.test(w))?.[0], budget = num.find(([n]) => n >= 30)?.[0]
  if (city) found = found.filter(h => h.city === city)
  if (type) found = found.filter(h => h.type === type)
  if (/\b(pool|piscine)/.test(s)) found = found.filter(h => h.amenities.includes('pool'))
  if (people) found = found.filter(h => h.guests >= people)
  if (beds) found = found.filter(h => h.beds >= beds)
  if (budget) found = found.filter(h => h.price_night * RATES[store.currency] <= budget)
  if (found.length === homes.length && !/\b(all|home|tout|logement|stay|3d|visit)/.test(s)) return { text: t('bot_help') }
  return found.length ? { text: t('bot_found', { n: found.length }), homes: found.slice(0, 3) } : { text: t('bot_none') }
}
async function send(q = text.value) {
  q = q.trim(); if (!q) return
  text.value = ''; log.value.push({ me: true, text: q })
  const a = await answer(q).catch(() => ({ text: t('e_network') }))
  log.value.push(a)
  if (speak.value && window.speechSynthesis) { const u = new SpeechSynthesisUtterance(a.text); u.lang = locale(); speechSynthesis.cancel(); speechSynthesis.speak(u) }
  await nextTick(); list.value?.scrollTo({ top: 1e6, behavior: 'smooth' })
}
function listen() {
  if (hearing.value) return rec.stop()
  rec = new Speech(); rec.lang = locale(); rec.interimResults = true
  rec.onresult = e => { text.value = [...e.results].map(r => r[0].transcript).join(''); if (e.results[e.results.length - 1].isFinal) { speak.value = true; send() } }
  rec.onend = rec.onerror = () => { hearing.value = false }
  rec.start(); hearing.value = true
}
function show() { open.value = !open.value; if (!log.value.length) log.value.push({ text: t('bot_hello') }) }
onBeforeUnmount(() => { rec?.abort(); window.speechSynthesis?.cancel() })
</script>
<template>
  <div class="bot" :lang="i18n.lang">
    <Transition name="fade">
      <section v-if="open" role="dialog" :aria-label="$t('assistant')" @keydown.esc="open = false">
        <header class="row between"><b>{{ $t('assistant') }}</b><button class="round" :aria-label="$t('close')" @click="open = false"><Icon name="close" /></button></header>
        <div ref="list" class="log" aria-live="polite"><div v-for="(m, i) in log" :key="i" :class="{ me: m.me }"><p>{{ m.text }}</p><button v-for="h in m.homes" :key="h.id" class="h" @click="router.push('/homes/' + h.slug)"><img :src="h.photos[0]" alt="" /><span><b>{{ h.name }}</b><small class="soft">{{ h.city }} · {{ money(h.price_night * 100) }}</small></span></button></div></div>
        <div v-if="log.length < 2" class="sug"><button v-for="k in ['bot_s1', 'bot_s2', 'bot_s3']" :key="k" class="chip" @click="send($t(k))">{{ $t(k) }}</button></div>
        <form @submit.prevent="send()"><input v-model="text" class="input" :placeholder="hearing ? $t('bot_listening') : $t('bot_placeholder')" :aria-label="$t('bot_placeholder')" /><button v-if="Speech" type="button" class="round" :class="{ hearing }" :aria-label="$t('bot_speak')" @click="listen"><Icon name="mic" /></button><button class="round go" :aria-label="$t('send')"><Icon name="send" /></button></form>
      </section>
    </Transition>
    <button class="fab" :aria-label="$t('assistant')" :aria-expanded="open" @click="show"><Icon :name="open ? 'close' : 'chat'" size="24" /></button>
  </div>
</template>
<style scoped>
.bot { position: fixed; z-index: 45; bottom: max(20px, env(safe-area-inset-bottom)); inset-inline-end: 20px } .fab { width: 56px; height: 56px; border-radius: 50%; background: var(--ink); color: #fff; display: grid; place-items: center; box-shadow: var(--shadow); transition: transform .3s var(--ease) } .fab:hover { transform: scale(1.06) }
section { position: absolute; bottom: 70px; inset-inline-end: 0; width: min(380px, calc(100vw - 32px)); height: min(540px, calc(100dvh - 130px)); background: #fff; border-radius: 22px; box-shadow: var(--shadow); border: 1px solid var(--line); display: flex; flex-direction: column; overflow: hidden } header { padding: 10px 10px 10px 20px; border-bottom: 1px solid var(--line) }
.log { flex: 1; overflow-y: auto; padding: 18px; display: flex; flex-direction: column; gap: 12px } .log > div { display: grid; gap: 8px; max-width: 88%; justify-items: start } .log p { background: var(--mist); padding: 11px 15px; border-radius: 16px 16px 16px 5px; font-size: 15px } .log .me { align-self: flex-end } .me p { background: var(--ink); color: #fff; border-radius: 16px 16px 5px 16px } .h { display: flex; gap: 12px; align-items: center; text-align: start; border: 1px solid var(--line); border-radius: 13px; padding: 6px 14px 6px 6px; width: 100% } .h:hover { border-color: var(--ink) } .h img { width: 70px; height: 52px; object-fit: cover; border-radius: 9px } .h span { display: grid }
.sug { padding: 0 16px 12px; display: flex; flex-wrap: wrap; gap: 7px } .sug .chip:hover { background: var(--sky) } form { display: flex; gap: 6px; padding: 12px; border-top: 1px solid var(--line) } .go { background: var(--ink); color: #fff; flex: none } .go:hover { background: #1d4653 } .hearing { background: var(--red); color: #fff; animation: beat 1s infinite alternate } @keyframes beat { to { box-shadow: 0 0 0 8px rgb(214 72 59 / .2) } }
</style>
