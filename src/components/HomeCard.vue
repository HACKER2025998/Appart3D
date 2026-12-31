<!-- Carte d'un logement : photo défilante, favori, résumé et prix. -->
<script setup>
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import Icon from './Icon.vue'
import { distance, store, toggleFavorite } from '../lib/store.js'
import { money } from '../lib/format.js'
const props = defineProps({ home: Object, active: Boolean })
const router = useRouter(), i = ref(0)
const saved = computed(() => store.favorites.has(props.home.id))
const km = computed(() => store.place?.exact ? Math.round(distance(store.place.at, [props.home.latitude, props.home.longitude])) : null)
async function like() { if (!await toggleFavorite(props.home.id)) router.push({ path: '/login', query: { next: router.currentRoute.value.fullPath } }) }
const step = n => { i.value = (i.value + n + props.home.photos.length) % props.home.photos.length }
</script>
<template>
  <article :class="{ active }">
    <RouterLink :to="'/homes/' + home.slug" class="pic">
      <img :key="i" :src="home.photos[i]" :alt="home.name" loading="lazy" width="600" height="400" />
      <span v-if="home.tag" class="tag" :class="home.tag"><Icon :name="{ pool: 'pool', sea: 'balcony', garden: 'garden' }[home.tag] || 'check'" size="14" />{{ $t('tag_' + home.tag) }}</span>
    </RouterLink>
    <button class="like" :class="{ saved }" :aria-pressed="saved" :aria-label="$t('save')" @click="like"><Icon name="heart" size="24" /></button>
    <button class="step a" :aria-label="$t('prev')" @click="step(-1)"><Icon name="left" size="16" /></button>
    <button class="step b" :aria-label="$t('next')" @click="step(1)"><Icon name="right" size="16" /></button>
    <RouterLink v-if="home.tour" :to="'/tour/' + home.slug" class="tour"><Icon name="cube" size="17" />{{ $t('visit_3d') }}</RouterLink>
    <RouterLink :to="'/homes/' + home.slug" class="txt">
      <h3>{{ home.name }}</h3>
      <p class="soft small">{{ home.address ? home.address + ', ' : '' }}{{ home.city }}, {{ home.country }}<template v-if="km !== null"> · {{ $t('km_away', { n: km }) }}</template></p>
      <p class="facts"><span class="chip"><Icon name="bed" size="15" />{{ $t('n_bed', { n: home.beds }) }}</span><span class="chip"><Icon name="bath" size="15" />{{ $t('n_bath', { n: home.baths }) }}</span><span class="chip"><Icon name="guests" size="15" />{{ home.guests }}</span></p>
      <p class="row between end"><span class="small row rate"><Icon name="star" size="16" /><template v-if="home.review_count"><b>{{ home.rating.toFixed(2) }}</b> ({{ home.review_count }})</template><template v-else>{{ $t('no_review') }}</template></span><span><b class="price">{{ money(home.price_night * 100) }}</b> <span class="soft small">{{ $t('per_night') }}</span></span></p>
    </RouterLink>
  </article>
</template>
<style scoped>
article { position: relative } .pic { display: block; border-radius: 14px; overflow: hidden; aspect-ratio: 3/2; position: relative; background: var(--mist); transition: box-shadow .25s } .active .pic { box-shadow: 0 0 0 3px var(--blue) }
img { width: 100%; height: 100%; object-fit: cover; transition: transform 1.1s var(--ease); animation: in .4s } article:hover img { transform: scale(1.045) } @keyframes in { from { opacity: .3 } }
.tag { position: absolute; top: 12px; inset-inline-start: 12px; display: flex; align-items: center; gap: 5px; background: var(--green); color: #fff; font-size: 13px; font-weight: 550; padding: 4px 11px 4px 8px; border-radius: 99px } .tag.pool, .tag.sea { background: var(--blue) } .tag.new { background: var(--ink) }
.like { position: absolute; top: 4px; inset-inline-end: 4px; width: 44px; height: 44px; display: grid; place-items: center; color: #fff } .like :deep(svg) { fill: rgb(18 24 28 / .55); stroke-width: 1.500; transition: transform .3s var(--ease) } .like:hover :deep(svg) { transform: scale(1.15) } .like.saved :deep(svg) { fill: var(--red); animation: pop .4s var(--ease) } @keyframes pop { 40% { transform: scale(1.35) } }
.step { position: absolute; top: 0; margin-top: calc(33.3% - 17px); width: 34px; height: 34px; border-radius: 50%; background: #fffffff0; display: grid; place-items: center; opacity: 0; transition: opacity .2s } .a { inset-inline-start: 10px } .b { inset-inline-end: 10px } article:hover .step, .step:focus-visible { opacity: 1 } [dir=rtl] .step { scale: -1 1 }
.tour { position: absolute; top: 0; margin-top: calc(66.67% - 46px); inset-inline-end: 12px; display: flex; gap: 7px; align-items: center; background: #ffffffeb; backdrop-filter: blur(8px); border-radius: 99px; padding: 6px 13px; font-size: 13.5px; font-weight: 550; transition: background .2s, color .2s } .tour:hover { background: var(--ink); color: #fff }
.txt { display: grid; gap: 7px; padding: 14px 4px 0 } h3 { font-size: 18px; font-weight: 600 } .facts { display: flex; gap: 7px; flex-wrap: wrap } .chip { font-size: 13px; padding: 4px 10px } .price { font-size: 18px; font-weight: 650 } .rate { gap: 5px } .end { margin-top: 2px; flex-wrap: nowrap }
@media (hover: none) { .step { opacity: 1; background: #ffffffb8 } }
</style>
