<!-- Paiement SIMULÉ. Les champs de carte sont décoratifs, préremplis et jamais envoyés : seul le moyen choisi part vers l'API. -->
<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { useRoute } from 'vue-router'
import Icon from '../components/Icon.vue'
import { api, post } from '../lib/api.js'
import { refreshNotes, store } from '../lib/store.js'
import { money, range, usd } from '../lib/format.js'
import { err } from '../lib/i18n.js'
const route = useRoute(), b = ref(null), error = ref(''), method = ref('card'), busy = ref(false), now = ref(Date.now())
const clock = setInterval(() => { now.value = Date.now() }, 1000)
onBeforeUnmount(() => clearInterval(clock))
api('/bookings/' + route.params.id).then(x => { b.value = x }).catch(e => { error.value = err(e) })
const left = computed(() => { const s = b.value ? Math.max(0, Math.floor((Date.parse(b.value.created_at) + 18e5 - now.value) / 1000)) : 0; return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}` })
async function pay() {
  busy.value = true; error.value = ''
  await new Promise(r => setTimeout(r, 1400))
  try { b.value = await post(`/bookings/${b.value.id}/pay`, { method: method.value }); refreshNotes(); scrollTo({ top: 0, behavior: 'smooth' }) } catch (e) { error.value = err(e) }
  busy.value = false
}
</script>
<template>
  <main class="wrap">
    <p v-if="!b && error" class="empty error">{{ error }}</p>
    <div v-else-if="!b" class="skeleton" style="height: 60vh; margin-top: 40px" />
    <section v-else-if="b.status === 'confirmed'" class="done"><span class="ok"><Icon name="check" size="38" /></span><h1>{{ $t('done_title') }}</h1><p class="soft">{{ $t('done_text', { home: b.property_name }) }}</p>
      <div class="card tk"><img :src="b.photo" alt="" /><div><h3>{{ b.property_name }}</h3><p class="soft">{{ b.city }}, {{ b.country }}</p><dl><div><dt>{{ $t('dates') }}</dt><dd>{{ range(b.start_date, b.end_date) }}</dd></div><div><dt>{{ $t('guests') }}</dt><dd>{{ b.guests }}</dd></div><div><dt>{{ $t('total') }}</dt><dd>{{ money(b.total_cents) }}</dd></div><div><dt>{{ $t('reference') }}</dt><dd>{{ b.reference }}</dd></div></dl></div></div>
      <div class="row"><RouterLink class="btn dark" to="/trips">{{ $t('nav_trips') }}</RouterLink><RouterLink class="btn ghost" :to="'/tour/' + b.slug">{{ $t('visit_3d') }}</RouterLink></div></section>
    <section v-else-if="b.status !== 'pending'" class="empty"><h2>{{ $t('e_checkout_expired') }}</h2><RouterLink class="btn dark" :to="'/homes/' + b.slug">{{ $t('choose_dates') }}</RouterLink></section>
    <div v-else class="cols">
      <form @submit.prevent="pay"><h1>{{ $t('checkout_title') }}</h1><p class="note">{{ $t('checkout_demo') }}</p>
        <fieldset><legend class="sr">{{ $t('pay_with') }}</legend><label v-for="[k, ic] in [['card', 'card'], ['mobile_money', 'phone'], ['bank', 'bank']]" :key="k" :class="{ on: method === k }"><input v-model="method" type="radio" name="m" :value="k" /><Icon :name="ic" size="24" />{{ $t('pay_' + k) }}</label></fieldset>
        <div class="card demo"><template v-if="method === 'card'"><label class="field">{{ $t('card_number') }}<input class="input" value="4242 4242 4242 4242" readonly dir="ltr" /></label><div class="two"><label class="field">{{ $t('card_expiry') }}<input class="input" value="12 / 30" readonly dir="ltr" /></label><label class="field">CVC<input class="input" value="123" readonly dir="ltr" /></label></div></template><label v-else-if="method === 'mobile_money'" class="field">{{ $t('phone') }}<input class="input" value="+228 90 00 00 00" readonly dir="ltr" /></label><p v-else class="soft">{{ $t('bank_text') }}</p></div>
        <p v-if="error" class="error" role="alert">{{ error }}</p>
        <button class="btn blue" :disabled="busy"><Icon name="lock" size="18" />{{ busy ? $t('paying') : $t('pay_amount', { p: money(b.total_cents) }) }}</button></form>
      <aside class="card"><img :src="b.photo" alt="" /><h3>{{ b.property_name }}</h3><p class="soft">{{ range(b.start_date, b.end_date) }} · {{ $t('n_nights', { n: b.nights }) }} · {{ $t('n_guests', { n: b.guests }) }}</p><dl><div><dt>{{ $t(b.rate === 'month' ? 'month_rate' : 'night_rate') }}</dt><dd>{{ money(b.subtotal_cents) }}</dd></div><div><dt>{{ $t('service_fee') }}</dt><dd>{{ money(b.fee_cents) }}</dd></div><div class="tot"><dt>{{ $t('total') }}</dt><dd>{{ money(b.total_cents) }}</dd></div></dl><p v-if="store.currency !== 'USD'" class="small soft">{{ $t('rate_note', { p: usd(b.total_cents) }) }}</p><p class="chip pending">{{ $t('held_for', { t: left }) }}</p></aside>
    </div>
  </main>
</template>
<style scoped>
main { padding-top: 42px } h1 { font-size: clamp(30px, 4vw, 44px) } .cols { display: grid; grid-template-columns: minmax(0, 1fr) 380px; gap: 60px; align-items: start } form { display: grid; gap: 22px; justify-items: start } form > * { width: 100% } form > .btn { width: auto; min-width: 240px } fieldset { border: 0; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px } fieldset label { border: 1.500px solid var(--line); border-radius: 15px; padding: 18px; display: grid; gap: 12px; cursor: pointer; font-weight: 550; transition: border-color .2s, background .2s } fieldset .on { border-color: var(--blue); background: #f0f7fd } fieldset input { position: absolute; opacity: 0 } fieldset label:has(:focus-visible) { outline: 2.500px solid var(--blue); outline-offset: 2px }
.demo { display: grid; gap: 16px } .demo .input { background: var(--mist); color: var(--soft) } .two { display: grid; grid-template-columns: 1fr 1fr; gap: 14px } aside { display: grid; gap: 10px } aside img, .tk img { border-radius: 12px; aspect-ratio: 3/2; object-fit: cover; width: 100% } dl { margin: 6px 0; display: grid; gap: 9px } dl div { display: flex; justify-content: space-between } dt { color: var(--soft) } dd { margin: 0 } .tot { font-weight: 650; font-size: 18px; border-top: 1px solid var(--line); padding-top: 11px } .chip { justify-self: start }
.done { max-width: 640px; margin: 20px auto; text-align: center; display: grid; gap: 16px; justify-items: center } .ok { width: 84px; height: 84px; border-radius: 50%; background: var(--green); color: #fff; display: grid; place-items: center; animation: pop .7s var(--ease) both } @keyframes pop { from { transform: scale(0) rotate(-40deg) } } .tk { display: grid; grid-template-columns: 200px 1fr; gap: 22px; text-align: start; width: 100%; margin: 14px 0; box-shadow: var(--shadow) }
@media (max-width: 900px) { .cols { grid-template-columns: 1fr } aside { order: -1 } aside img { display: none } } @media (max-width: 560px) { fieldset, .tk { grid-template-columns: 1fr } }
</style>
