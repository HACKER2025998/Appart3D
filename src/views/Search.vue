<!-- Recherche : filtres en pastilles, grille de logements et carte synchronisée. Les filtres vivent dans l'adresse de la page. -->
<script setup>
import { computed, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import HomeCard from '../components/HomeCard.vue'
import HomesMap from '../components/HomesMap.vue'
import Calendar from '../components/Calendar.vue'
import { api } from '../lib/api.js'
import { distance, store, toast } from '../lib/store.js'
import { money, range } from '../lib/format.js'
import { err, t } from '../lib/i18n.js'
const route = useRoute(), router = useRouter()
const all = ref([]), loading = ref(true), open = ref(''), active = ref(null), hideMap = ref(false), mobileMap = ref(false)
const q = computed(() => ({ q: '', city: '', type: '', start: '', end: '', beds: 0, baths: 0, guests: 1, max: 0, sort: 'near', ...route.query, ...Object.fromEntries(['beds', 'baths', 'guests', 'max'].filter(k => route.query[k]).map(k => [k, Number(route.query[k]) || 0])) }))
const set = patch => { const n = { ...route.query, ...patch }; for (const k in n) if (!n[k] || (k === 'guests' && +n[k] === 1)) delete n[k]; router.replace({ query: n }) }
const draft = reactive({ start: q.value.start, end: q.value.end })
watch(() => [q.value.start, q.value.end], async ([start, end]) => {
  Object.assign(draft, { start, end }); loading.value = true
  try { all.value = await api('/homes' + (start && end ? `?start=${start}&end=${end}` : '')) } catch (e) { toast(err(e), 'bad'); all.value = [] }
  loading.value = false
}, { immediate: true })
const cities = computed(() => [...new Set(all.value.map(h => h.city))])
const top = computed(() => Math.max(300, ...all.value.map(h => h.price_night)))
const plain = s => String(s).toLowerCase().normalize('NFD').replace(/\p{M}/gu, '')
const term = ref(q.value.q)
const homes = computed(() => {
  const f = q.value, words = plain(f.q).split(/\s+/).filter(Boolean), list = all.value.filter(h => words.every(w => plain([h.name, h.city, h.country, h.address].join(' ')).includes(w)) && (!f.city || h.city === f.city) && (!f.type || h.type === f.type) && h.beds >= f.beds && h.baths >= f.baths && h.guests >= f.guests && (!f.max || h.price_night <= f.max))
  const far = h => store.place ? distance(store.place.at, [h.latitude, h.longitude]) : 0
  return list.sort({ near: (a, b) => far(a) - far(b), low: (a, b) => a.price_night - b.price_night, high: (a, b) => b.price_night - a.price_night, new: (a, b) => b.id - a.id, rating: (a, b) => (b.rating || 0) - (a.rating || 0) }[f.sort] || (() => 0))
})
const chips = computed(() => { const f = q.value; return [f.q && ['“' + f.q + '”', { q: '' }], f.city && [f.city, { city: '' }], f.type && [t('type_' + f.type), { type: '' }], f.start && f.end && [range(f.start, f.end), { start: '', end: '' }], f.max && ['≤ ' + money(f.max * 100), { max: 0 }], f.beds && [t('n_bed', { n: f.beds }) + '+', { beds: 0 }], f.baths && [t('n_bath', { n: f.baths }) + '+', { baths: 0 }], f.guests > 1 && [t('n_guests', { n: f.guests }), { guests: 0 }]].filter(Boolean) })
const PILLS = [['city', 'pin'], ['type', 'home'], ['dates', 'calendar'], ['price', 'price'], ['beds', 'bed'], ['baths', 'bath'], ['guests', 'guests']]
const label = k => { const f = q.value; return { city: f.city || t('anywhere'), type: f.type ? t('type_' + f.type) : t('any_type'), dates: f.start && f.end ? range(f.start, f.end) : t('any_dates'), price: f.max ? '≤ ' + money(f.max * 100) : t('any_price'), beds: f.beds ? t('n_bed', { n: f.beds }) + '+' : t('beds'), baths: f.baths ? t('n_bath', { n: f.baths }) + '+' : t('baths'), guests: t('n_guests', { n: f.guests }) }[k] }
function dates(v) { Object.assign(draft, v); if (v.end) { set({ start: v.start, end: v.end }); open.value = '' } }
const pick = id => { active.value = id; document.getElementById('h' + id)?.scrollIntoView({ block: 'center', behavior: 'smooth' }) }
</script>
<template>
  <main @keydown.esc="open = ''">
    <div class="filters">
      <div v-for="[k, ic] in PILLS" :key="k" class="f">
        <button class="pill" :class="{ on: open === k }" :aria-expanded="open === k" @click="open = open === k ? '' : k"><Icon :name="ic" />{{ label(k) }}<Icon name="down" size="16" /></button>
        <Transition name="fade"><div v-if="open === k" class="pop" :class="k">
          <Calendar v-if="k === 'dates'" :model-value="draft" @update:model-value="dates" />
          <div v-else-if="k === 'price'" class="price"><b>≤ {{ money((q.max || top) * 100) }}</b><input type="range" min="50" :max="top" step="5" :value="q.max || top" :aria-label="$t('any_price')" @change="set({ max: +$event.target.value >= top ? 0 : +$event.target.value })" /></div>
          <div v-else-if="k === 'city' || k === 'type'" class="opts"><button v-for="o in ['', ...(k === 'city' ? cities : ['apartment', 'loft', 'villa'])]" :key="o" :class="{ on: q[k] === o }" @click="set({ [k]: o }); open = ''">{{ o ? (k === 'type' ? $t('type_' + o) : o) : $t(k === 'city' ? 'anywhere' : 'any_type') }}<Icon v-if="q[k] === o" name="check" size="18" /></button></div>
          <div v-else class="count"><button class="round" :aria-label="$t('less')" :disabled="q[k] <= (k === 'guests' ? 1 : 0)" @click="set({ [k]: q[k] - 1 })"><Icon name="minus" /></button><b>{{ q[k] || $t('any') }}</b><button class="round" :aria-label="$t('more')" :disabled="q[k] >= 8" @click="set({ [k]: +q[k] + 1 })"><Icon name="plus" /></button></div>
        </div></Transition>
      </div>
      <form class="find" role="search" @submit.prevent="set({ q: term.trim() })"><input v-model="term" type="search" :placeholder="$t('find_placeholder')" :aria-label="$t('find_placeholder')" /><button class="btn blue" :aria-label="$t('search')"><Icon name="search" /></button></form>
      <div v-if="open" class="veil" @click="open = ''" />
    </div>
    <div class="body" :class="{ hideMap, mobileMap }">
      <section>
        <div class="row between head"><h1>{{ q.city ? $t('homes_in', { city: q.city }) : $t('all_homes') }} <span class="soft">{{ loading ? '' : homes.length }}</span></h1><label class="sort"><Icon name="sort" /><span class="soft">{{ $t('sort_by') }}</span><select :value="q.sort" @change="set({ sort: $event.target.value })"><option v-for="s in ['near', 'low', 'high', 'new', 'rating']" :key="s" :value="s">{{ $t('sort_' + s) }}</option></select></label></div>
        <TransitionGroup v-if="chips.length" name="fade" tag="div" class="chips"><button v-for="[l, p] in chips" :key="l" class="tagx" @click="set(p)">{{ l }}<Icon name="close" size="13" /></button><button key="clear" class="link small" @click="router.replace({ query: {} })">{{ $t('clear') }}</button></TransitionGroup>
        <div v-if="loading" class="grid"><div v-for="i in 6" :key="i" class="skeleton" style="aspect-ratio: 1" /></div>
        <div v-else-if="homes.length" class="grid"><HomeCard v-for="h in homes" :id="'h' + h.id" :key="h.id" :home="h" :active="active === h.id" @mouseenter="active = h.id" @mouseleave="active = null" /></div>
        <div v-else class="empty"><Icon name="search" size="34" /><h3>{{ $t('none_title') }}</h3><p class="soft">{{ $t('none_text') }}</p><button class="btn ghost" @click="router.replace({ query: {} })">{{ $t('clear') }}</button></div>
      </section>
      <aside><HomesMap :homes="homes" :active="active" @pick="pick" @located="set({ sort: 'near' })"><button class="fold" :aria-label="$t('toggle_map')" @click="hideMap = !hideMap"><Icon name="left" size="18" /></button></HomesMap></aside>
    </div>
    <button v-if="hideMap" class="btn dark showmap" @click="hideMap = false"><Icon name="map" />{{ $t('map') }}</button>
    <button class="btn dark mm" @click="mobileMap = !mobileMap"><Icon :name="mobileMap ? 'menu' : 'map'" />{{ $t(mobileMap ? 'list' : 'map') }}</button>
  </main>
</template>
<style scoped>
.filters { display: flex; gap: 9px; padding: 16px 28px; border-bottom: 1px solid var(--line); flex-wrap: wrap; position: relative; z-index: 30; background: #fff } .f { position: relative } .pill { display: flex; align-items: center; gap: 9px; height: 48px; border: 1px solid var(--line); border-radius: 11px; padding: 0 14px; font-weight: 550; font-size: 15.500px; white-space: nowrap; transition: border-color .2s; background: #fff } .pill:hover, .pill.on { border-color: var(--ink) } .pill svg:last-child { margin-inline-start: 6px; transition: rotate .25s } .on svg:last-child { rotate: 180deg }
.find { display: flex; flex: 1; min-width: 130px; max-width: 340px; margin-inline-start: auto; border: 1px solid var(--line); border-radius: 11px; overflow: hidden; height: 48px } .find:focus-within { border-color: var(--blue) } .find input { flex: 1; border: 0; outline: 0; padding: 0 14px; background: none } .find .btn { border-radius: 9px; margin: 3px; min-height: 40px; padding: 0 14px }
.f, .pop { z-index: 2 } .pop { position: absolute; top: 56px; inset-inline-start: 0; background: #fff; border: 1px solid var(--line); border-radius: 16px; box-shadow: var(--shadow); padding: 12px; min-width: 230px } .pop.dates { width: 340px; max-width: calc(100vw - 32px); padding: 18px } .opts { display: grid } .opts button { display: flex; justify-content: space-between; text-align: start; padding: 11px 12px; border-radius: 10px } .opts button:hover { background: var(--mist) } .opts .on { font-weight: 600 } .count { display: flex; justify-content: space-between; align-items: center } .count .round { border: 1px solid var(--line) } .count .round:disabled { opacity: .35 } .price { padding: 8px; display: grid; gap: 14px } input[type=range] { accent-color: var(--blue); width: 100% } .veil { position: fixed; inset: 0; z-index: 1 }
.body { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: 28px; padding: 26px 28px 40px } .hideMap { grid-template-columns: 1fr } .hideMap aside { display: none } aside { position: sticky; top: 100px; height: calc(100vh - 126px) } h1 { font-size: 28px; font-weight: 600 } h1 span { font-weight: 400 } .sort { display: flex; align-items: center; gap: 8px; border: 1px solid var(--line); border-radius: 11px; padding: 0 14px; height: 46px } .sort select { border: 0; background: none; font-weight: 600; cursor: pointer; padding: 8px 0 } .chips { display: flex; gap: 9px; flex-wrap: wrap; margin-top: 18px; align-items: center } .tagx { display: flex; gap: 8px; align-items: center; border: 1px solid var(--line); border-radius: 99px; padding: 6px 13px; font-size: 14.500px; font-weight: 500 } .tagx:hover { border-color: var(--ink) }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 270px), 1fr)); gap: 32px 22px; margin-top: 24px } .fold { position: absolute; z-index: 2; top: 12px; inset-inline-start: 12px; width: 42px; height: 42px; border-radius: 11px; background: #fff; display: grid; place-items: center; box-shadow: 0 4px 14px #12303a26 } [dir=ltr] .fold { rotate: 180deg } .showmap { position: fixed; bottom: 24px; left: 50%; translate: -50% 0; z-index: 20 } .mm { display: none }
@media (max-width: 980px) { .f { flex: none } .find { order: -1; flex: none; width: 200px; margin: 0 } .filters { flex-wrap: nowrap; overflow-x: auto; padding: 12px 16px; scrollbar-width: none } .filters:has(.pop) { z-index: 60 } .f:has(.pop) { position: static } .pop { position: fixed; inset: auto 0 0; border-radius: 22px 22px 0 0; padding: 22px 20px max(26px, env(safe-area-inset-bottom)) } .pop.dates { width: auto; max-width: none; padding: 22px 20px 30px } .veil { background: rgb(18 48 58 / .35) } .body { grid-template-columns: 1fr; padding: 20px 16px 90px } aside { display: none } .mobileMap section { display: none } .mobileMap aside { display: block; height: calc(100dvh - 190px); position: static } .fold, .showmap { display: none } .mm { display: flex; position: fixed; bottom: 22px; left: 50%; translate: -50% 0; z-index: 20 } }
</style>
