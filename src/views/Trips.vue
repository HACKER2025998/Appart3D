<!-- Réservations du client : à venir, passées, annulation et avis. -->
<script setup>
import { computed, reactive, ref } from 'vue'
import Icon from '../components/Icon.vue'
import Modal from '../components/Modal.vue'
import { api, post } from '../lib/api.js'
import { refreshNotes, toast } from '../lib/store.js'
import { date, money, today } from '../lib/format.js'
import { err, t } from '../lib/i18n.js'
const list = ref(null), tab = ref('next'), ask = ref(null), rate = ref(null), review = reactive({ rating: 5, comment: '' })
const load = () => api('/bookings').then(x => { list.value = x }).catch(e => { list.value = []; toast(err(e), 'bad') })
load()
const now = today(), next = b => ['confirmed', 'pending'].includes(b.status) && b.end_date >= now
const shown = computed(() => (list.value || []).filter(b => next(b) === (tab.value === 'next')))
async function cancel() { try { await post(`/bookings/${ask.value.id}/cancel`); toast(t('cancelled_ok')); refreshNotes() } catch (e) { toast(err(e), 'bad') } ask.value = null; load() }
async function send() { try { await post(`/bookings/${rate.value.id}/review`, review); toast(t('review_ok')) } catch (e) { toast(err(e), 'bad') } rate.value = null; load() }
</script>
<template>
  <main class="wrap">
    <div class="row between"><h1>{{ $t('nav_trips') }}</h1><div class="tabs" role="tablist"><button v-for="k in ['next', 'past']" :key="k" role="tab" :aria-selected="tab === k" :class="{ on: tab === k }" @click="tab = k">{{ $t('trips_' + k) }}</button></div></div>
    <div v-if="!list" class="skeleton" style="height: 180px" />
    <div v-else-if="!shown.length" class="empty"><Icon name="bag" size="38" /><h3>{{ $t('trips_empty') }}</h3><RouterLink class="btn dark" to="/homes">{{ $t('nav_homes') }}</RouterLink></div>
    <article v-for="b in shown" :key="b.id" class="card"><RouterLink :to="'/homes/' + b.slug"><img :src="b.photo" alt="" /></RouterLink><div class="m"><p class="chip" :class="b.status">{{ $t('st_' + b.status) }}</p><h3>{{ b.property_name }}</h3><p class="soft">{{ b.city }}, {{ b.country }}</p><p>{{ date(b.start_date) }} – {{ date(b.end_date) }}</p><p class="small soft">{{ $t('n_nights', { n: b.nights }) }} · {{ $t('n_guests', { n: b.guests }) }} · {{ b.reference }}</p></div>
      <div class="a"><b>{{ money(b.total_cents) }}</b><RouterLink v-if="b.status === 'pending'" class="btn blue small" :to="'/checkout/' + b.id">{{ $t('pay_now') }}</RouterLink><RouterLink class="btn ghost small" :to="'/tour/' + b.slug"><Icon name="cube" size="17" />{{ $t('visit_3d') }}</RouterLink><button v-if="['confirmed', 'pending'].includes(b.status) && b.start_date > now" class="btn red small" @click="ask = b">{{ $t('cancel') }}</button><button v-if="b.status === 'confirmed' && b.end_date <= now && !b.my_rating" class="btn dark small" @click="rate = b">{{ $t('leave_review') }}</button><span v-if="b.my_rating" class="row small" style="gap: 2px"><Icon v-for="n in b.my_rating" :key="n" name="star" size="15" /></span></div></article>
    <Modal v-if="ask" :title="$t('cancel_title')" @close="ask = null"><p>{{ $t('cancel_text', { home: ask.property_name }) }}</p><div class="row"><button class="btn red" @click="cancel">{{ $t('cancel_yes') }}</button><button class="btn ghost" @click="ask = null">{{ $t('keep_it') }}</button></div></Modal>
    <Modal v-if="rate" :title="$t('leave_review')" @close="rate = null"><form class="rv" @submit.prevent="send"><div class="row"><button v-for="n in 5" :key="n" type="button" :aria-label="n + '/5'" :style="{ opacity: n <= review.rating ? 1 : .25 }" @click="review.rating = n"><Icon name="star" size="34" /></button></div><textarea v-model="review.comment" class="input" maxlength="1000" :placeholder="$t('review_placeholder')" /><button class="btn dark">{{ $t('send') }}</button></form></Modal>
  </main>
</template>
<style scoped>
main { padding-top: 42px; min-height: 60vh; display: grid; gap: 20px; align-content: start } h1 { font-size: clamp(32px, 4vw, 46px) } .tabs { background: var(--mist); border-radius: 99px; padding: 5px; display: flex } .tabs button { padding: 9px 20px; border-radius: 99px } .tabs .on { background: #fff; box-shadow: 0 2px 8px #12303a1f; font-weight: 550 } article { display: grid; grid-template-columns: 230px 1fr auto; gap: 24px; padding: 14px; align-items: center } article img { border-radius: 11px; aspect-ratio: 3/2; object-fit: cover } .m { display: grid; gap: 4px; justify-items: start } .a { display: grid; gap: 9px; justify-items: end; padding-inline-end: 10px } .a b { font-size: 20px } .rv { display: grid; gap: 16px; justify-items: start }
@media (max-width: 760px) { article { grid-template-columns: 1fr } .a { justify-items: start; padding: 0; display: flex; flex-wrap: wrap; align-items: center } .a b { width: 100% } }
</style>
