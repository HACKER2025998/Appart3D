<!-- Visite 3D plein écran : commandes, plan, pièces, jour/soir et maquette. Le rendu est dans src/tour/engine.js. -->
<script setup>
import { computed, onBeforeUnmount, onMounted, ref, shallowRef } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Icon from '../components/Icon.vue'
import Logo from '../components/Logo.vue'
import { api } from '../lib/api.js'
import { money } from '../lib/format.js'
import { t } from '../lib/i18n.js'
const route = useRoute(), router = useRouter()
const canvas = ref(), page = ref(), home = ref(null), progress = ref(0), ready = ref(false), failed = ref(''), help = ref(true), evening = ref(false), mode = ref('walk'), map = ref(innerWidth > 760)
const engine = shallowRef(null), me = ref([0, 0, 0]), knob = ref([0, 0])
const touch = matchMedia('(pointer: coarse)').matches
const room = computed(() => { const [x, y] = me.value; return engine.value?.tour?.rooms.find(r => x > r.rect[0] && x < r.rect[2] && y > r.rect[1] && y < r.rect[3])?.key || 'outside' })
const plan = computed(() => { const T = engine.value?.tour; if (!ready.value || !T) return null; const R = T.rooms.map(r => r.rect), x0 = Math.min(...R.map(r => r[0])), y0 = Math.min(...R.map(r => r[1])), x1 = Math.max(...R.map(r => r[2])), y1 = Math.max(...R.map(r => r[3])); return { x0: x0 - .6, w: x1 - x0 + 1.2, y0: y0 - 2.4, h: y1 - y0 + 3, y1: y1 + .6, things: T.colliders.filter(c => c[2] - c[0] < 3.4 && c[3] - c[1] < 3.4 && c[0] > x0 - .1 && c[2] < x1 + .1 && c[1] > y0 - .1 && c[3] < y1 + .1), rooms: T.rooms } })
let dead = false
onMounted(async () => {
  try {
    home.value = await api('/homes/' + encodeURIComponent(route.params.slug))
    if (!home.value.tour) throw new Error('tour_missing')
    const { TourEngine } = await import('../tour/engine.js')
    if (dead) return
    const e = new TourEngine(canvas.value, { onProgress: p => { progress.value = Math.max(progress.value, p) }, onMove: (p, yaw) => { const m = me.value; if (Math.abs(m[0] - p[0]) + Math.abs(m[1] - p[1]) + Math.abs(m[2] - yaw) > .01) me.value = [p[0], p[1], yaw] }, onMode: s => { evening.value = s.evening; mode.value = s.mode } })
    engine.value = e
    await e.load(home.value.tour)
    ready.value = !dead
    if (import.meta.env.DEV || route.query.debug) window.__tour = e
  } catch (e) { console.error(e); if (!dead) failed.value = e.code === 'home_not_found' || e.message === 'tour_missing' ? t('tour_missing') : /WebGL/i.test(e.message) ? t('no_webgl') : t('tour_failed') }
})
onBeforeUnmount(() => { dead = true; engine.value?.dispose() })
const full = () => document.fullscreenElement ? document.exitFullscreen() : page.value.requestFullscreen?.()
function tap(e) { const p = plan.value, r = e.currentTarget.getBoundingClientRect(); const at = [p.x0 + (e.clientX - r.left) / r.width * p.w, p.y1 - (e.clientY - r.top) / r.height * p.h]; if (mode.value === 'orbit') engine.value.setMode('walk'); engine.value.walkTo(at, null, true) }
let base = null
function joy(e) { if (e.type === 'pointerdown') { base = [e.clientX, e.clientY]; e.currentTarget.setPointerCapture(e.pointerId) } if (!base) return; if (e.type === 'pointerup' || e.type === 'pointercancel') { base = null; knob.value = [0, 0] } else { let x = (e.clientX - base[0]) / 42, y = (e.clientY - base[1]) / 42; const n = Math.max(1, Math.hypot(x, y)); knob.value = [x / n, y / n] } if (engine.value) engine.value.stick = knob.value }
const leave = () => history.state.back ? router.back() : router.push(home.value ? '/homes/' + home.value.slug : '/homes')
</script>
<template>
  <main ref="page" class="tour">
    <canvas ref="canvas" :aria-label="$t('visit_3d')" tabindex="0" />
    <Transition name="fade"><div v-if="!ready" class="load" :style="home && { backgroundImage: `url(${home.photos[0]})` }"><div>
      <Logo /><template v-if="failed"><p>{{ failed }}</p><button class="btn dark" @click="leave">{{ $t('back') }}</button></template><template v-else><h1>{{ home?.name || '' }}</h1><p>{{ $t('tour_loading') }}</p><progress :value="progress" max="1" :aria-label="$t('tour_loading')" /></template>
    </div></div></Transition>
    <template v-if="ready">
      <div class="top"><button class="g sq" :aria-label="$t('back')" @click="leave"><Icon name="left" size="22" /></button><p class="g nm"><b>{{ home.name }}</b><span>{{ mode === 'orbit' ? $t('dollhouse') : $t('room_' + room) }}</span></p><span class="sp" />
        <button class="g sq" :title="$t(evening ? 'daylight' : 'evening') + ' (E)'" :aria-label="$t(evening ? 'daylight' : 'evening')" @click="engine.setEvening(!evening)"><Icon :name="evening ? 'sun' : 'moon'" size="22" /></button><button class="g sq" :class="{ on: mode === 'orbit' }" :title="$t('dollhouse')" :aria-label="$t('dollhouse')" @click="engine.setMode(mode === 'orbit' ? 'walk' : 'orbit')"><Icon name="cube" size="22" /></button><button class="g sq" :class="{ on: map }" :title="$t('floor_plan')" :aria-label="$t('floor_plan')" @click="map = !map"><Icon name="map" size="22" /></button><button class="g sq fs" :title="$t('fullscreen')" :aria-label="$t('fullscreen')" @click="full"><Icon name="full" size="22" /></button><button class="g sq" :title="$t('help')" :aria-label="$t('help')" @click="help = !help"><Icon name="help" size="22" /></button></div>
      <Transition name="fade"><div v-if="map && plan" class="g plan"><svg :viewBox="`0 0 ${plan.w} ${plan.h}`" :aria-label="$t('floor_plan')" role="img" @click="tap"><g :transform="`translate(${-plan.x0} ${plan.y1}) scale(1 -1)`"><rect v-for="r in plan.rooms" :key="r.key" :x="r.rect[0]" :y="r.rect[1]" :width="r.rect[2] - r.rect[0]" :height="r.rect[3] - r.rect[1]" class="rm" :class="{ on: r.key === room && mode === 'walk' }" /><rect v-for="(c, i) in plan.things" :key="i" :x="c[0]" :y="c[1]" :width="c[2] - c[0]" :height="c[3] - c[1]" class="th" /><g v-if="mode === 'walk'" :transform="`translate(${me[0]} ${me[1]}) rotate(${me[2] * 180 / Math.PI})`"><path d="M0 0 -1.300 2.200A2.600 2.600 0 0 0 1.300 2.200Z" class="cone" /><circle r=".26" class="dot" /></g></g></svg></div></Transition>
      <Transition name="fade"><div v-if="help" class="g help"><h3>{{ $t('help_title') }}</h3><ul v-if="!touch"><li><kbd>W</kbd><kbd>A</kbd><kbd>S</kbd><kbd>D</kbd>{{ $t('help_keys') }}</li><li><Icon name="target" />{{ $t('help_drag') }}</li><li><Icon name="walk" />{{ $t('help_click') }}</li><li><kbd>E</kbd>{{ $t('help_light') }}</li></ul><ul v-else><li><Icon name="target" />{{ $t('help_drag') }}</li><li><Icon name="walk" />{{ $t('help_tap') }}</li></ul><button class="btn dark full" @click="help = false">{{ $t('start_visit') }}</button></div></Transition>
      <div v-if="touch && mode === 'walk'" class="joy" @pointerdown="joy" @pointermove="joy" @pointerup="joy" @pointercancel="joy"><i :style="{ translate: `${knob[0] * 34}px ${knob[1] * 34}px` }" /></div>
      <div class="bottom"><div class="g rooms"><button v-for="r in engine.tour.rooms" :key="r.key" :class="{ on: r.key === room && mode === 'walk' }" @click="engine.gotoRoom(r.key)">{{ $t('room_' + r.key) }}</button></div><RouterLink class="btn blue" :to="'/homes/' + home.slug">{{ $t('book_from', { p: money(home.price_night * 100) }) }}</RouterLink></div>
    </template>
  </main>
</template>
<style scoped>
.tour { position: fixed; inset: 0; background: #dfe9f3; overflow: hidden; user-select: none; -webkit-user-select: none } canvas { width: 100%; height: 100%; display: block; touch-action: none; cursor: grab; outline: 0 } canvas:active { cursor: grabbing }
.load { position: absolute; inset: 0; z-index: 9; background: #cfdfee center/cover; display: grid; place-items: center } .load::before { content: ''; position: absolute; inset: 0; backdrop-filter: blur(22px); background: rgb(223 233 243 / .72) } .load > div { position: relative; display: grid; gap: 16px; justify-items: center; text-align: center; padding: 24px } .load h1 { font-size: clamp(32px, 5vw, 54px) } progress { appearance: none; width: min(320px, 70vw); height: 6px; border: 0; border-radius: 9px; overflow: hidden; background: #12303a22 } progress::-webkit-progress-bar { background: transparent } progress::-webkit-progress-value { background: var(--ink); border-radius: 9px; transition: width .3s } progress::-moz-progress-bar { background: var(--ink) }
.g { background: rgb(255 255 255 / .86); backdrop-filter: blur(14px); border-radius: 15px; box-shadow: 0 8px 30px -10px #12303a59 } .top { position: absolute; top: max(16px, env(safe-area-inset-top)); inset-inline: 16px; display: flex; gap: 8px } .sq { width: 48px; height: 48px; display: grid; place-items: center; flex: none; transition: background .2s, color .2s } .sq:hover { background: #fff } .sq.on, .sq.on:hover { background: var(--ink); color: #fff } .nm { padding: 0 18px; display: grid; align-content: center; line-height: 1.25 } .nm b { font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis } .nm span { font-size: 13.500px; color: var(--soft) } .sp { flex: 1 }
.plan { position: absolute; top: 80px; inset-inline-end: 16px; width: min(270px, 44vw); padding: 12px } .plan svg { width: 100%; display: block; cursor: pointer } .rm { fill: #fff; stroke: var(--ink); stroke-width: .1; transition: fill .3s } .rm.on { fill: #cfe5f8 } .th { fill: #12303a2b } .dot { fill: var(--blue); stroke: #fff; stroke-width: .1 } .cone { fill: rgb(11 118 209 / .3) }
.help { position: absolute; top: 50%; left: 50%; translate: -50% -50%; padding: 26px; width: min(380px, calc(100vw - 32px)); display: grid; gap: 18px } .help ul { display: grid; gap: 13px } .help li { display: flex; gap: 7px; align-items: center; font-size: 15.500px } .help li svg { margin-inline-end: 5px } kbd { font: 600 13px 'Figtree Variable'; border: 1px solid #12303a3d; border-bottom-width: 2.500px; border-radius: 7px; padding: 4px 9px; background: #fff } kbd:last-of-type { margin-inline-end: 5px }
.bottom { position: absolute; bottom: max(18px, env(safe-area-inset-bottom)); inset-inline: 16px; display: flex; justify-content: center; gap: 10px } .rooms { display: flex; gap: 3px; padding: 5px; border-radius: 99px; overflow-x: auto; scrollbar-width: none } .rooms button { flex: none; padding: 9px 17px; border-radius: 99px; white-space: nowrap; font-size: 15px; transition: background .2s, color .2s } .rooms button:hover { background: #12303a12 } .rooms .on, .rooms .on:hover { background: var(--ink); color: #fff } .bottom .btn { min-height: 50px }
.joy { position: absolute; bottom: 142px; inset-inline-start: 24px; width: 116px; height: 116px; border-radius: 50%; background: rgb(255 255 255 / .32); border: 1.500px solid rgb(255 255 255 / .75); touch-action: none; display: grid; place-items: center } .joy i { width: 50px; height: 50px; border-radius: 50%; background: #fff; box-shadow: 0 4px 16px #0003 }
@media (max-width: 760px) { .fs { display: none } .bottom { flex-direction: column; align-items: center } .bottom > * { max-width: 100% } .top { gap: 6px; inset-inline: 10px } .sq { width: 44px; height: 44px } .nm { padding: 0 13px } .plan { inset-inline-end: 10px } }
</style>
