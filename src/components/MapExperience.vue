<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'
import 'leaflet/dist/leaflet.css'

const props = defineProps({ properties: { type: Array, required: true } })
const emit = defineEmits(['select', 'location'])
const mapNode = ref(null)
const mapNotice = ref('Map data © OpenStreetMap contributors')
const locationBusy = ref(false)
let map
let markers = []

const coordinates = {
  1: [-8.6478, 115.1385],
  2: [-8.8172, 115.1074],
  3: [-8.6902, 115.1686],
  4: [-8.7901, 115.1608],
  5: [-8.5069, 115.2625],
  6: [-8.6782, 115.2632],
}

function markerIcon(home) {
  return L.divIcon({
    className: 'appart-map-icon',
    html: `<span>$${home.price}</span>`,
    iconSize: [64, 34],
    iconAnchor: [32, 34],
  })
}

function renderMarkers() {
  if (!map) return
  markers.forEach((marker) => marker.remove())
  markers = props.properties.map((home) => {
    const location = home.latitude && home.longitude
      ? [home.latitude, home.longitude]
      : coordinates[home.id] || [-8.65, 115.2]
    const marker = L.marker(location, { icon: markerIcon(home) })
      .addTo(map)
      .bindTooltip(`${home.name} · ${home.location}`)
      .on('click', () => emit('select', home))
    return marker
  })
  if (markers.length) map.fitBounds(L.featureGroup(markers).getBounds().pad(0.18), { maxZoom: 12 })
}

function locateGuest() {
  if (!navigator.geolocation) {
    mapNotice.value = 'This browser does not support location sharing.'
    return
  }
  locationBusy.value = true
  navigator.geolocation.getCurrentPosition(
    ({ coords }) => {
      const point = [coords.latitude, coords.longitude]
      map.setView(point, 12)
      L.circleMarker(point, { radius: 8, color: '#ffffff', weight: 3, fillColor: '#dc694b', fillOpacity: 1 })
        .addTo(map)
        .bindTooltip('Your approximate location')
        .openTooltip()
      mapNotice.value = 'Showing stays near your location.'
      emit('location', point)
      locationBusy.value = false
    },
    () => {
      mapNotice.value = 'Location access was unavailable. Showing Bali stays.'
      locationBusy.value = false
    },
    { enableHighAccuracy: false, timeout: 8000, maximumAge: 300000 },
  )
}

onMounted(() => {
  map = L.map(mapNode.value, { zoomControl: false, scrollWheelZoom: false }).setView([-8.65, 115.2], 10)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
  }).addTo(map)
  L.control.zoom({ position: 'bottomright' }).addTo(map)
  renderMarkers()
  requestAnimationFrame(() => map.invalidateSize())
})

watch(() => props.properties, renderMarkers, { deep: true })
onBeforeUnmount(() => map?.remove())
</script>

<template>
  <section class="connected-map" aria-label="Map of available stays">
    <div ref="mapNode" class="leaflet-map"></div>
    <div class="map-overlay-card"><span class="map-pin-mark">⌖</span><b>Find your place</b><small>Explore homes on the map</small><button :disabled="locationBusy" @click="locateGuest">{{ locationBusy ? 'Finding you…' : '⌖ Use my location' }}</button></div>
    <div class="map-overlay-status">{{ mapNotice }}</div>
  </section>
</template>
