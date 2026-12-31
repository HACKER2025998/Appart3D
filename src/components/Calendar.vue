<!-- Calendrier de plage : grise les nuits prises. v-model = { start, end } en « AAAA-MM-JJ ». -->
<script setup>
import { computed, ref } from 'vue'
import Icon from './Icon.vue'
import { addDays, day, iso, locale, today } from '../lib/format.js'
const props = defineProps({ modelValue: Object, busy: { type: Array, default: () => [] }, months: { type: Number, default: 1 } })
const emit = defineEmits(['update:modelValue'])
const shift = ref(0), hover = ref(null)
const now = today()
const taken = d => props.busy.some(b => d >= b.start_date && d < b.end_date)
const crosses = (a, b) => props.busy.some(x => x.start_date < b && x.end_date > a)
const start = computed(() => props.modelValue?.start), end = computed(() => props.modelValue?.end)
const picking = computed(() => start.value && !end.value)

const grid = computed(() => Array.from({ length: props.months }, (_, k) => {
  const first = new Date(); first.setDate(1); first.setMonth(first.getMonth() + shift.value + k)
  const m = first.getMonth(), lead = (first.getDay() + 6) % 7, days = []
  for (const d = new Date(first); d.getMonth() === m; d.setDate(d.getDate() + 1)) days.push(iso(d))
  return { label: new Intl.DateTimeFormat(locale(), { month: 'long', year: 'numeric' }).format(first), lead, days }
}))
const week = computed(() => Array.from({ length: 7 }, (_, i) => new Intl.DateTimeFormat(locale(), { weekday: 'narrow' }).format(new Date(2024, 0, 1 + i))))
// une nuit prise reste choisissable comme jour de départ
const off = d => d < now || (picking.value && d > start.value ? crosses(start.value, d) : taken(d))
function pick(d) {
  if (picking.value && d > start.value) emit('update:modelValue', { start: start.value, end: d })
  else emit('update:modelValue', { start: d, end: null })
}
const cls = d => {
  const to = end.value || (picking.value && hover.value > start.value && !crosses(start.value, hover.value) ? hover.value : null)
  return { start: d === start.value, end: d === to, mid: start.value && to && d > start.value && d < to, past: d < now }
}
</script>
<template>
  <div class="cal" @mouseleave="hover = null">
    <button type="button" class="nav prev" :disabled="shift <= 0" :aria-label="$t('prev')" @click="shift--"><Icon name="left" /></button>
    <button type="button" class="nav next" :disabled="shift > 22" :aria-label="$t('next')" @click="shift++"><Icon name="right" /></button>
    <div v-for="m in grid" :key="m.label" class="month">
      <p>{{ m.label }}</p>
      <div class="days">
        <span v-for="(w, i) in week" :key="'w' + i" class="w">{{ w }}</span>
        <span v-for="i in m.lead" :key="'l' + i" />
        <button v-for="d in m.days" :key="d" type="button" :disabled="off(d)" :class="cls(d)" :aria-label="d" @click="pick(d)" @mouseenter="hover = d"><span>{{ day(d).getDate() }}</span></button>
      </div>
    </div>
  </div>
</template>
<style scoped>
.cal { position: relative; display: flex; gap: 32px; flex-wrap: wrap } .month { flex: 1 1 260px }
p { text-align: center; font-weight: 600; line-height: 36px; text-transform: capitalize; margin-bottom: 8px }
.nav { position: absolute; top: 0; width: 36px; height: 36px; display: grid; place-items: center; border-radius: 50% } .nav:hover { background: var(--mist) } .nav:disabled { opacity: .25 }
.prev { inset-inline-start: 0 } .next { inset-inline-end: 0 } [dir=rtl] .nav { scale: -1 1 }
.days { display: grid; grid-template-columns: repeat(7, 1fr); row-gap: 3px } .w { text-align: center; font-size: 13px; color: var(--faint); line-height: 28px }
.days button { aspect-ratio: 1; max-height: 44px; width: 100%; display: grid; place-items: center; font-variant-numeric: tabular-nums; font-size: 15px }
.days button span { width: 100%; max-width: 40px; aspect-ratio: 1; display: grid; place-items: center; border-radius: 50% }
.days button:not(:disabled):hover span { box-shadow: inset 0 0 0 1.500px var(--ink) }
.days button:disabled { color: #b9c5cb; text-decoration: line-through; cursor: not-allowed } .past:disabled { text-decoration: none }
.mid { background: #e4f0fa } .start span, .end span { background: var(--blue); color: #fff }
.start:not(.end):has(~ .mid) { background: linear-gradient(90deg, transparent 50%, #e4f0fa 50%) } .mid + .end { background: linear-gradient(90deg, #e4f0fa 50%, transparent 50%) }
[dir=rtl] .start:not(.end):has(~ .mid) { background: linear-gradient(-90deg, transparent 50%, #e4f0fa 50%) } [dir=rtl] .mid + .end { background: linear-gradient(-90deg, #e4f0fa 50%, transparent 50%) }
</style>
