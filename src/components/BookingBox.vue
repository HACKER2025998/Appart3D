<!-- Encadré de réservation : dates, voyageurs, devis de l'API puis création de la réservation. -->
<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from './Icon.vue'
import Calendar from './Calendar.vue'
import { api, post } from '../lib/api.js'
import { store } from '../lib/store.js'
import { money, range } from '../lib/format.js'
import { err } from '../lib/i18n.js'
const props = defineProps({ home: Object }), router = useRouter(), route = useRoute()
const dates = ref({ start: route.query.start || null, end: route.query.end || null }), guests = ref(Math.min(Number(route.query.guests) || 1, props.home.guests)), note = ref(''), price = ref(null), error = ref(''), busy = ref(false)
watch(dates, async d => {
  price.value = null; error.value = ''
  if (!d.end) return
  try { const p = await api(`/homes/${props.home.slug}/quote?start=${d.start}&end=${d.end}`); if (dates.value === d) price.value = p } catch (e) { error.value = err(e) }
}, { immediate: true })
async function book() {
  if (!store.user) return router.push({ path: '/login', query: { next: router.resolve({ path: route.path, query: { start: dates.value.start, end: dates.value.end, guests: guests.value } }).fullPath } })
  busy.value = true; error.value = ''
  try { const b = await post('/bookings', { property_id: props.home.id, ...dates.value, guests: guests.value, note: note.value }); router.push('/checkout/' + b.id) } catch (e) { error.value = err(e) }
  busy.value = false
}
</script>
<template>
  <form class="card" @submit.prevent="book">
    <div class="row between"><p><b class="big">{{ money(home.price_night * 100) }}</b> <span class="soft">{{ $t('per_night') }}</span></p><p class="small soft">{{ money(home.price_month * 100) }} {{ $t('per_month') }}</p></div>
    <Calendar v-model="dates" :busy="home.busy" />
    <p class="small soft">{{ $t('month_hint') }}</p>
    <label class="field">{{ $t('guests') }}<select v-model="guests" class="input"><option v-for="n in home.guests" :key="n" :value="n">{{ $t('n_guests', { n }) }}</option></select></label>
    <label class="field">{{ $t('note_label') }}<input v-model="note" class="input" maxlength="500" :placeholder="$t('note_placeholder')" /></label>
    <Transition name="fade"><dl v-if="price"><div><dt>{{ range(dates.start, dates.end) }} · {{ $t('n_nights', { n: price.nights }) }}<span v-if="price.rate === 'month'" class="chip on">{{ $t('month_rate') }}</span></dt><dd>{{ money(price.subtotal_cents) }}</dd></div><div><dt>{{ $t('service_fee') }}</dt><dd>{{ money(price.fee_cents) }}</dd></div><div class="tot"><dt>{{ $t('total') }}</dt><dd>{{ money(price.total_cents) }}</dd></div></dl></Transition>
    <p v-if="error || (price && !price.available)" class="error" role="alert">{{ error || $t('e_dates_taken') }}</p>
    <button class="btn blue full" :disabled="!price?.available || busy">{{ price ? $t('reserve') : $t('choose_dates') }}</button>
    <p class="small soft c"><Icon name="lock" size="15" />{{ $t('no_charge_yet') }}</p>
  </form>
</template>
<style scoped>
form { display: grid; gap: 16px; box-shadow: var(--shadow) } .big { font-size: 27px; font-weight: 600 } dl { margin: 0; display: grid; gap: 9px; border-top: 1px solid var(--line); padding-top: 15px } dl div { display: flex; justify-content: space-between; gap: 12px } dd { margin: 0; font-variant-numeric: tabular-nums } .tot { font-weight: 650; font-size: 18px; border-top: 1px solid var(--line); padding-top: 11px } .c { display: flex; gap: 6px; justify-content: center; align-items: center } .chip { margin-inline-start: 8px; padding: 1px 9px }
</style>
