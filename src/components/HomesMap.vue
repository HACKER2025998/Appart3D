<!-- Carte Leaflet : plan OpenStreetMap adouci ou satellite, prix en marqueurs, fiche au clic, position du visiteur. -->
<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'
import Icon from './Icon.vue'
import { money } from '../lib/format.js'
import { locate, store, toast } from '../lib/store.js'
import { t } from '../lib/i18n.js'
const props = defineProps({ homes: Array, active: Number, single: Boolean })
const emit = defineEmits(['pick', 'located'])
const el = ref(), sat = ref(false), chosen = ref(null)
let map, layer, pins = L.layerGroup(), me
const markers = new Map()

function base() {
  layer?.remove()
  layer = sat.value
    ? L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', { maxZoom: 18, attribution: 'Imagery © Esri, Maxar, Earthstar Geographics' })
    : L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' })
  layer.addTo(map)
  map.getPane('tilePane').classList.toggle('plain', !sat.value)
}
function draw(fit = true) {
  pins.clearLayers(); markers.clear()
  for (const h of props.homes) {
    const tag = document.createElement('div')
    tag.className = 'pin'; tag.textContent = money(h.price_night * 100)
    const m = L.marker([h.latitude, h.longitude], { icon: L.divIcon({ html: tag, className: '', iconSize: [0, 0] }), title: h.name, alt: h.name })
    m.on('click', () => { if (!props.single) { chosen.value = h; emit('pick', h.id); map.panTo(m.getLatLng()) } })
    pins.addLayer(m); markers.set(h.id, tag)
  }
  if (!props.homes.some(h => h.id === chosen.value?.id)) chosen.value = null
  mark()
  if (fit) frame()
}
// cadre sur les logements proches du visiteur ; un logement isolé à l'autre bout du monde ne dézoome pas la carte
function frame() {
  if (!props.homes.length) return
  const c = store.place?.at || [props.homes[0].latitude, props.homes[0].longitude]
  const near = props.homes.filter(h => Math.abs(h.latitude - c[0]) + Math.abs(h.longitude - c[1]) < 4)
  map.fitBounds(L.latLngBounds((near.length ? near : props.homes).map(h => [h.latitude, h.longitude])).pad(0.25), { maxZoom: props.single ? 15 : 14 })
}
function mark() { for (const [id, tag] of markers) { tag.classList.toggle('on', id === props.active || id === chosen.value?.id); tag.parentElement && (tag.parentElement.style.zIndex = id === props.active ? 9999 : '') } }
function showMe() {
  if (!store.place?.exact) return
  me?.remove()
  me = L.circleMarker(store.place.at, { radius: 8, color: '#fff', weight: 3, fillColor: '#0b76d1', fillOpacity: 1 }).addTo(map)
}
async function near() {
  try { await locate(); showMe(); map.flyTo(store.place.at, 12); emit('located') } catch { toast(t('e_geo_off'), 'bad') }
}
let ro
onMounted(() => {
  map = L.map(el.value, { zoomControl: false, scrollWheelZoom: !props.single }).setView([6.13, 1.22], 12)
  L.control.zoom({ position: 'topright' }).addTo(map)
  pins.addTo(map); base(); draw(); showMe()
  map.on('click', () => { chosen.value = null })
  ro = new ResizeObserver(() => map.invalidateSize()); ro.observe(el.value)
})
onBeforeUnmount(() => { ro.disconnect(); map.remove() })
watch(sat, base)
watch(() => props.homes.map(h => h.id).join(), () => draw())
watch(() => store.currency, () => draw(false))
watch([() => props.active, chosen], mark)
</script>
<template>
  <div class="map">
    <div ref="el" class="leaf" />
    <div class="mode"><button :class="{ on: !sat }" @click="sat = false"><Icon name="map" size="17" />{{ $t('map') }}</button><button :class="{ on: sat }" @click="sat = true"><Icon name="globe" size="17" />{{ $t('satellite') }}</button></div>
    <button class="round me" :title="$t('near_me')" :aria-label="$t('near_me')" @click="near"><Icon name="target" /></button>
    <slot />
    <Transition name="fade">
      <RouterLink v-if="chosen" :to="'/homes/' + chosen.slug" class="pop">
        <img :src="chosen.photos[0]" alt="" /><span><b>{{ chosen.name }}</b><span class="soft small">{{ chosen.city }}, {{ chosen.country }}</span><span class="row between small"><span class="row" style="gap:4px"><Icon name="star" size="15" />{{ chosen.review_count ? chosen.rating.toFixed(2) : $t('no_review') }}</span><span><b>{{ money(chosen.price_night * 100) }}</b> {{ $t('per_night') }}</span></span></span>
      </RouterLink>
    </Transition>
  </div>
</template>
<style scoped>
.map { position: relative; height: 100%; min-height: 280px; border-radius: 18px; overflow: hidden; isolation: isolate; border: 1px solid var(--line) } .leaf { position: absolute; inset: 0; z-index: 0 }
.mode { position: absolute; top: 12px; inset-inline-end: 12px; z-index: 2; background: #fff; border-radius: 11px; display: flex; padding: 4px; box-shadow: 0 4px 14px #12303a26 } .mode button { display: flex; align-items: center; gap: 7px; padding: 7px 13px; border-radius: 8px; font-size: 14px; font-weight: 550 } .mode .on { background: var(--blue); color: #fff }
.leaf :deep(.leaflet-top.leaflet-right) { margin-top: 56px } .me { position: absolute; bottom: 24px; inset-inline-start: 14px; z-index: 2; box-shadow: 0 4px 14px #12303a33 }
.pop { position: absolute; z-index: 3; bottom: 24px; inset-inline: 70px 60px; max-width: 380px; margin-inline: auto; background: #fff; border-radius: 16px; padding: 8px; display: flex; gap: 14px; box-shadow: var(--shadow) } .pop img { width: 112px; height: 84px; object-fit: cover; border-radius: 11px } .pop > span { flex: 1; display: flex; flex-direction: column; justify-content: center; gap: 3px; padding-inline-end: 8px }
</style>
