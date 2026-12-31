<!-- Fiche d'un logement : galerie, visite 3D, équipements, carte, avis et réservation. -->
<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import BookingBox from '../components/BookingBox.vue'
import HomesMap from '../components/HomesMap.vue'
import { api } from '../lib/api.js'
import { store, toast, toggleFavorite } from '../lib/store.js'
import { date } from '../lib/format.js'
import { err, has, i18n, t } from '../lib/i18n.js'
const route = useRoute(), router = useRouter(), home = ref(null), missing = ref(false), big = ref(-1)
watch(() => route.params.slug, async s => { if (!s) return; home.value = null; try { home.value = await api('/homes/' + encodeURIComponent(s)); document.title = home.value.name + ' | Appart 3D' } catch (e) { missing.value = true; if (e.status !== 404) toast(err(e), 'bad') } }, { immediate: true })
const text = computed(() => { const d = home.value.description; return d[i18n.lang] || (['ee', 'kbp'].includes(i18n.lang) && d.fr) || d.en || Object.values(d)[0] || '' })
const move = n => { big.value = (big.value + n + home.value.photos.length) % home.value.photos.length }
const key = e => { if (big.value < 0) return; if (e.key === 'Escape') big.value = -1; if (e.key === 'ArrowRight') move(1); if (e.key === 'ArrowLeft') move(-1) }
onMounted(() => addEventListener('keydown', key)); onBeforeUnmount(() => { removeEventListener('keydown', key); document.title = 'Appart 3D' })
async function like() { if (!await toggleFavorite(home.value.id)) router.push({ path: '/login', query: { next: route.fullPath } }) }
async function share() { const d = { title: home.value.name, url: location.href }; if (navigator.share) await navigator.share(d).catch(() => {}); else { await navigator.clipboard.writeText(d.url); toast(t('link_copied')) } }
</script>
<template>
  <main class="wrap">
    <div v-if="missing" class="empty"><Icon name="home" size="36" /><h2>{{ $t('e_home_not_found') }}</h2><RouterLink class="btn dark" to="/homes">{{ $t('nav_homes') }}</RouterLink></div>
    <div v-else-if="!home" class="skeleton" style="height: 70vh; margin-top: 30px" />
    <template v-else>
      <div class="row between hd"><div><h1>{{ home.name }}</h1><p class="soft">{{ home.address ? home.address + ', ' : '' }}{{ home.city }}, {{ home.country }}</p></div><div class="row"><button class="btn ghost small" @click="share"><Icon name="send" size="18" />{{ $t('share') }}</button><button class="btn ghost small" :class="{ liked: store.favorites.has(home.id) }" @click="like"><Icon name="heart" size="18" />{{ $t(store.favorites.has(home.id) ? 'saved' : 'save') }}</button></div></div>
      <div class="gal" :class="{ few: home.photos.length < 5 }"><button v-for="(p, i) in home.photos.slice(0, 5)" :key="p" :aria-label="$t('photo_n', { n: i + 1 })" @click="big = i"><img :src="p" alt="" /></button><RouterLink v-if="home.tour" class="btn dark enter" :to="'/tour/' + home.slug"><Icon name="cube" />{{ $t('enter_tour') }}</RouterLink><button class="btn ghost small allp" @click="big = 0"><Icon name="photo" size="18" />{{ $t('all_photos', { n: home.photos.length }) }}</button></div>
      <div class="cols">
        <div class="txt">
          <ul class="facts"><li v-for="[ic, s] in [['area', $t('n_m2', { n: home.area })], ['bed', $t('n_bed', { n: home.beds })], ['bath', $t('n_bath', { n: home.baths })], ['guests', $t('n_guests', { n: home.guests })]]" :key="ic"><Icon :name="ic" size="24" />{{ s }}</li></ul>
          <p class="lead">{{ text }}</p>
          <RouterLink v-if="home.tour" class="walk" :to="'/tour/' + home.slug"><img :src="home.photos[1] || home.photos[0]" alt="" /><span><h3>{{ $t('walk_title') }}</h3><span>{{ $t('walk_text') }}</span></span><i class="round"><Icon name="right" /></i></RouterLink>
          <section><h2>{{ $t('amenities') }}</h2><ul class="am"><li v-for="a in home.amenities" :key="a"><Icon :name="has('am_' + a) ? a : 'check'" size="22" />{{ has('am_' + a) ? $t('am_' + a) : a }}</li></ul></section>
          <section><h2>{{ $t('location') }}</h2><div class="mp"><HomesMap :homes="[home]" single /></div></section>
          <section><h2>{{ $t('reviews') }}</h2><p v-if="!home.reviews.length" class="soft">{{ $t('no_reviews_text') }}</p><p v-else class="row rt"><Icon name="star" size="26" /><b>{{ home.rating.toFixed(2) }}</b><span class="soft">{{ $t('n_reviews', { n: home.review_count }) }}</span></p><article v-for="(r, i) in home.reviews" :key="i"><p class="row between"><b>{{ r.name }}</b><span class="soft small">{{ date(r.created_at) }}</span></p><p :aria-label="r.rating + '/5'" class="stars"><Icon v-for="n in r.rating" :key="n" name="star" size="16" /></p><p>{{ r.comment }}</p></article></section>
        </div>
        <aside><BookingBox :home="home" /></aside>
      </div>
      <Teleport to="body"><Transition name="fade"><div v-if="big >= 0" class="light" role="dialog" aria-modal="true" @click.self="big = -1"><img :src="home.photos[big]" :alt="home.name" /><button class="round x" :aria-label="$t('close')" @click="big = -1"><Icon name="close" /></button><button class="round l" :aria-label="$t('prev')" @click="move(-1)"><Icon name="left" /></button><button class="round r" :aria-label="$t('next')" @click="move(1)"><Icon name="right" /></button><p>{{ big + 1 }} / {{ home.photos.length }}</p></div></Transition></Teleport>
    </template>
  </main>
</template>
<style scoped>
.hd { padding: 34px 0 22px } h1 { font-size: clamp(32px, 4vw, 48px); margin-bottom: 6px } .liked { color: var(--red) } .liked :deep(svg) { fill: var(--red) }
.gal { position: relative; display: grid; grid-template-columns: 2fr 1fr 1fr; grid-template-rows: 1fr 1fr; gap: 10px; height: min(560px, 62vh); border-radius: 24px; overflow: hidden } .gal > button:not(.btn) { overflow: hidden; background: var(--mist) } .gal > button:first-child { grid-row: span 2 } .gal img { width: 100%; height: 100%; object-fit: cover; transition: transform .9s var(--ease) } .gal button:hover img { transform: scale(1.04) } .few { grid-template-columns: 1fr; grid-template-rows: 1fr } .few > button:nth-child(n+2):not(.btn) { display: none } .enter { position: absolute; bottom: 20px; inset-inline-start: 20px; box-shadow: var(--shadow) } .allp { position: absolute; bottom: 20px; inset-inline-end: 20px }
.cols { display: grid; grid-template-columns: minmax(0, 1fr) 400px; gap: 64px; margin-top: 38px; align-items: start } aside { position: sticky; top: 96px } .facts { display: flex; gap: 14px 34px; flex-wrap: wrap; padding-bottom: 26px; border-bottom: 1px solid var(--line) } .facts li { display: flex; gap: 10px; align-items: center; font-size: 17px } .lead { font-size: 19px; line-height: 1.6; margin: 28px 0; max-width: 60ch } section { margin-top: 52px } section h2 { font-size: 27px; margin-bottom: 20px } .am { display: grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap: 16px } .am li { display: flex; gap: 12px; align-items: center } .mp { height: 340px }
.walk { display: flex; align-items: center; gap: 20px; background: var(--sky); border-radius: 20px; padding: 12px; transition: background .25s } .walk:hover { background: #cfdfee } .walk img { width: 150px; height: 104px; object-fit: cover; border-radius: 13px } .walk > span { flex: 1; display: grid; gap: 4px } article { padding: 20px 0; border-top: 1px solid var(--line); display: grid; gap: 7px } .stars { display: flex } .rt { font-size: 22px; margin-bottom: 18px }
.light { position: fixed; inset: 0; z-index: 80; background: rgb(10 20 24 / .93); display: grid; place-items: center } .light img { max-width: 94vw; max-height: 86vh; border-radius: 12px } .light .round { position: absolute; color: var(--ink) } .x { top: 20px; inset-inline-end: 20px } .l { left: 16px; top: 50% } .r { right: 16px; top: 50% } .light p { position: absolute; bottom: 16px; color: #fff }
@media (max-width: 980px) { .cols { grid-template-columns: 1fr; gap: 40px } aside { position: static } } @media (max-width: 640px) { .gal { grid-template-columns: 1fr; grid-template-rows: 1fr; height: 300px } .gal > button:nth-child(n+2):not(.btn) { display: none } .walk img { width: 92px; height: 84px } .walk .round { display: none } .enter { bottom: 14px; inset-inline-start: 14px } .allp { bottom: 18px; inset-inline-end: 14px } }
</style>
