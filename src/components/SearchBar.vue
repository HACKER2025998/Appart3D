<!-- Recherche rapide de l'accueil : ville, dates, voyageurs. -->
<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from './Icon.vue'
import Calendar from './Calendar.vue'
import { range } from '../lib/format.js'
const props = defineProps({ cities: Array }), router = useRouter()
const city = ref(''), dates = ref({}), guests = ref(2), open = ref(false)
const go = () => router.push({ path: '/homes', query: { ...(city.value && { city: city.value }), ...(dates.value.end && { start: dates.value.start, end: dates.value.end }), guests: guests.value } })
const set = v => { dates.value = v; if (v.end) open.value = false }
</script>
<template>
  <form class="bar" @submit.prevent="go">
    <label><span>{{ $t('where') }}</span><select v-model="city"><option value="">{{ $t('anywhere') }}</option><option v-for="c in props.cities" :key="c">{{ c }}</option></select></label>
    <div class="d"><button type="button" :aria-expanded="open" @click="open = !open"><span>{{ $t('dates') }}</span><b>{{ dates.end ? range(dates.start, dates.end) : $t('any_dates') }}</b></button>
      <Transition name="fade"><div v-if="open" class="pop"><Calendar :model-value="dates" @update:model-value="set" /></div></Transition></div>
    <label><span>{{ $t('guests') }}</span><select v-model="guests"><option v-for="n in 8" :key="n" :value="n">{{ $t('n_guests', { n }) }}</option></select></label>
    <button class="btn blue"><Icon name="search" />{{ $t('search') }}</button>
  </form>
</template>
<style scoped>
.bar { display: grid; grid-template-columns: 1.2fr 1.2fr 1fr auto; align-items: center; background: #fff; border-radius: 22px; box-shadow: var(--shadow); padding: 12px 12px 12px 10px; position: relative; z-index: 5 } label, .d > button { display: grid; padding: 8px 20px; text-align: start; width: 100% } label, .d { border-inline-end: 1px solid var(--line) } span { font-size: 13.500px; color: var(--soft) } select { border: 0; appearance: none; background: none; font-weight: 550; padding: 0; width: 100%; font-size: 17px; cursor: pointer; line-height: 1.6 } b { font-weight: 550; font-size: 17px } .d { position: relative } .pop { position: absolute; top: calc(100% + 18px); left: 0; width: min(350px, calc(100vw - 48px)); background: #fff; border-radius: 20px; box-shadow: var(--shadow); padding: 20px; border: 1px solid var(--line) } .btn { min-height: 56px; border-radius: 15px; margin-inline-start: 12px }
@media (max-width: 760px) { .bar { grid-template-columns: 1fr 1fr; gap: 6px } label:first-child, .d { grid-column: 1/-1; border: 0; border-bottom: 1px solid var(--line) } label { border: 0 } .btn { margin: 0 } }
</style>
