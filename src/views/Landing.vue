<!-- Accueil : scène plein écran encadrée, recherche, sélection, visite 3D, étapes, carte, présentation et contact. -->
<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import Logo from '../components/Logo.vue'
import Icon from '../components/Icon.vue'
import LangPicker from '../components/LangPicker.vue'
import SearchBar from '../components/SearchBar.vue'
import HomeCard from '../components/HomeCard.vue'
import HomesMap from '../components/HomesMap.vue'
import { api, post } from '../lib/api.js'
import { distance, store, toast } from '../lib/store.js'
import { err, t } from '../lib/i18n.js'

const homes = ref([]), about = ref(true), menu = ref(false), stage = ref(), room = ref(0), night = ref(false)
const form = reactive({ name: store.user?.name || '', email: store.user?.email || '', body: '' }), sending = ref(false)
const sorted = computed(() => store.place ? [...homes.value].sort((a, b) => distance(store.place.at, [a.latitude, a.longitude]) - distance(store.place.at, [b.latitude, b.longitude])) : homes.value)
const cities = computed(() => [...new Set(sorted.value.map(h => h.city))])
const SHOTS = [['atlantic-residence', '1', 'living'], ['atlantic-residence', '2', 'kitchen'], ['atlantic-residence', '3', 'bedroom'], ['atlantic-residence', '4', 'bathroom']]
const LINKS = [['/', 'nav_home'], ['/homes', 'nav_homes'], ['/#tour', 'nav_tour'], ['/#about', 'nav_about'], ['/#contact', 'nav_contact']]

api('/homes').then(h => { homes.value = h }).catch(e => toast(err(e), 'bad'))

// parallaxe légère du ciel : l'image glisse un peu moins vite que la page
let raf = 0
const still = matchMedia('(prefers-reduced-motion: reduce)').matches
const onScroll = () => { if (!raf && !still) raf = requestAnimationFrame(() => { raf = 0; stage.value?.style.setProperty('--y', Math.min(scrollY, innerHeight) * 0.16 + 'px') }) }
let timer
onMounted(() => { addEventListener('scroll', onScroll, { passive: true }); if (!still) timer = setInterval(() => { room.value = (room.value + 1) % SHOTS.length }, 4500) })
onBeforeUnmount(() => { removeEventListener('scroll', onScroll); clearInterval(timer) })
const show = i => { room.value = i; clearInterval(timer) }

async function send() {
  sending.value = true
  try { await post('/messages', form); form.body = ''; toast(t('contact_sent')) } catch (e) { toast(err(e), 'bad') }
  sending.value = false
}
</script>
<template>
  <main>
    <div class="frame">
      <section ref="stage" class="stage">
        <div class="sky"><img src="/img/hero.webp" alt="" fetchpriority="high" width="2400" height="1500" /></div>
        <header>
          <RouterLink to="/"><Logo /></RouterLink>
          <nav :class="{ show: menu }" @click="menu = false"><template v-for="([to, k], i) in LINKS" :key="k"><i v-if="i" aria-hidden="true" /><RouterLink :to="to">{{ $t(k) }}</RouterLink></template></nav>
          <div class="who">
            <LangPicker class="lang" />
            <template v-if="store.user"><RouterLink v-if="store.user.is_admin" class="link hide" to="/admin">{{ $t('nav_admin') }}</RouterLink><RouterLink class="btn dark small" to="/trips">{{ $t('nav_trips') }}</RouterLink></template>
            <template v-else><RouterLink class="link hide" to="/login">{{ $t('login') }}</RouterLink><RouterLink class="btn dark small" to="/signup">{{ $t('register') }}</RouterLink></template>
            <button class="burger" :aria-label="$t('menu')" :aria-expanded="menu" @click="menu = !menu"><Icon :name="menu ? 'close' : 'menu'" size="24" /></button>
          </div>
        </header>
        <div class="title">
          <h1>{{ $t('hero_title') }}</h1>
          <p>{{ $t('hero_text') }}</p>
          <div class="row"><RouterLink class="btn dark" to="/homes">{{ $t('get_started') }}</RouterLink><RouterLink class="btn line" to="/tour/maison-baobab">{{ $t('visit_3d') }}</RouterLink></div>
        </div>
        <Transition name="fade"><aside v-if="about">
          <img src="/homes/sika-loft/1.webp" alt="" width="110" height="110" /><div><h2>{{ $t('about') }}</h2><p>{{ $t('about_short') }}</p><RouterLink class="link small" to="/#about">{{ $t('read_more') }}</RouterLink></div>
          <button :aria-label="$t('close')" @click="about = false"><Icon name="close" size="18" /></button>
        </aside></Transition>
        <a class="down" href="#stays" :aria-label="$t('nav_homes')"><Icon name="arrow" size="24" /></a>
      </section>
    </div>

    <section id="stays" class="wrap stays">
      <SearchBar :cities="cities" class="sb" />
      <div class="row between head"><div v-reveal><h2>{{ $t('near_title') }}</h2><p class="soft">{{ $t('near_text') }}</p></div><RouterLink v-reveal class="btn ghost" to="/homes">{{ $t('see_all') }}</RouterLink></div>
      <div class="grid"><template v-if="homes.length"><HomeCard v-for="(h, i) in sorted.slice(0, 6)" :key="h.id" v-reveal="i % 3 * 90" :home="h" /></template><template v-else><div v-for="i in 6" :key="i" class="skeleton" style="aspect-ratio: 1" /></template></div>
    </section>

    <section id="tour" class="tourband">
      <img v-for="([h, n, k], i) in SHOTS" :key="k" :src="`/homes/${h}/${n === '1' && night ? 'evening' : n}.webp`" :class="{ on: i === room }" alt="" loading="lazy" />
      <div class="wrap">
        <div v-reveal><h2>{{ $t('tour_title') }}</h2><p>{{ $t('tour_text') }}</p><RouterLink class="btn blue" to="/tour/atlantic-residence"><Icon name="cube" />{{ $t('enter_tour') }}</RouterLink></div>
        <div class="rooms"><button v-for="([, , k], i) in SHOTS" :key="k" :class="{ on: i === room }" @click="show(i)">{{ $t('room_' + k) }}</button><button class="n" :aria-pressed="night" :aria-label="$t('evening')" @click="night = !night; show(0)"><Icon :name="night ? 'sun' : 'moon'" size="18" /></button></div>
      </div>
    </section>

    <section class="wrap steps">
      <h2 v-reveal>{{ $t('steps_title') }}</h2>
      <ol><li v-for="(ic, i) in ['walk', 'calendar', 'home']" :key="ic" v-reveal="i * 110"><Icon :name="ic" size="30" /><h3>{{ $t('step' + (i + 1)) }}</h3><p class="soft">{{ $t('step' + (i + 1) + '_text') }}</p></li></ol>
    </section>

    <section class="wrap where">
      <div v-reveal class="wt"><h2>{{ $t('map_title') }}</h2><p class="soft">{{ $t('map_text') }}</p><ul><li v-for="c in cities" :key="c"><RouterLink :to="{ path: '/homes', query: { city: c } }"><span>{{ c }}</span><span class="soft small">{{ $t('n_homes', { n: homes.filter(h => h.city === c).length }) }}</span><Icon name="right" size="18" /></RouterLink></li></ul></div>
      <div class="mp"><HomesMap v-if="homes.length" :homes="homes" /></div>
    </section>

    <section id="about" class="about"><div class="wrap">
      <figure v-reveal><img src="/homes/agou-garden-villa/1.webp" alt="" loading="lazy" /><img src="/homes/agou-garden-villa/4.webp" alt="" loading="lazy" /></figure>
      <div v-reveal="120"><h2>{{ $t('about_title') }}</h2><p>{{ $t('about_1') }}</p><p>{{ $t('about_2') }}</p><RouterLink class="btn dark" to="/homes">{{ $t('nav_homes') }}</RouterLink></div>
    </div></section>

    <section id="contact" class="wrap contact">
      <div v-reveal><h2>{{ $t('contact_title') }}</h2><p class="soft">{{ $t('contact_text') }}</p></div>
      <form v-reveal="100" class="card" @submit.prevent="send">
        <div class="two"><label class="field">{{ $t('name') }}<input v-model="form.name" class="input" required minlength="2" maxlength="80" autocomplete="name" /></label><label class="field">{{ $t('email') }}<input v-model="form.email" class="input" type="email" required autocomplete="email" /></label></div>
        <label class="field">{{ $t('message') }}<textarea v-model="form.body" class="input" required minlength="5" maxlength="2000" /></label>
        <button class="btn dark" :disabled="sending">{{ $t('send') }}</button>
      </form>
    </section>
  </main>
</template>
<style scoped>
/* cadre flou autour de la scène, comme une photo posée sur son propre ciel */
.frame { padding: clamp(10px, 2.6vw, 38px); background: linear-gradient(180deg, #a9c3dd, #cfe0ef 45%, #e6eef5 80%, #fff) } .stage { position: relative; height: calc(100svh - clamp(20px, 5.2vw, 76px)); min-height: 620px; border-radius: 26px; overflow: hidden; background: #9db6cf; isolation: isolate }
.sky { position: absolute; inset: 0; z-index: -1; transform: translateY(var(--y, 0)) } .sky img { width: 100%; height: 100%; object-fit: cover; object-position: 50% 100%; animation: settle 2.6s var(--ease) both; transform-origin: 60% 80% } @keyframes settle { from { transform: scale(1.09) } }
header { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; padding: 0 clamp(18px, 6vw, 88px); height: 78px; background: linear-gradient(rgb(255 255 255 / .16), rgb(255 255 255 / .1)); border-bottom: 1px solid rgb(18 48 58 / .1); backdrop-filter: blur(3px); position: relative; z-index: 3 }
nav { display: flex; align-items: center; gap: 18px; font-size: 16px } nav i { width: 4px; height: 4px; border-radius: 50%; background: var(--ink) } nav a { transition: opacity .2s; padding: 6px 0 } nav a:hover { opacity: .6 } .who { display: flex; gap: 14px; align-items: center; justify-content: flex-end } .burger { display: none }
.title { text-align: center; display: grid; justify-items: center; gap: 18px; padding: clamp(34px, 7.5vh, 84px) 20px 0 } h1 { font-size: clamp(42px, 6.3vw, 86px); font-weight: 400; letter-spacing: -.035em; line-height: 1.02; max-width: 12ch; color: #143440 } .title p { max-width: 44ch; font-size: 17px } .title .row { justify-content: center; margin-top: 4px }
.title > * { animation: up 1s var(--ease) both } .title p { animation-delay: .12s } .title .row { animation-delay: .22s } @keyframes up { from { opacity: 0; transform: translateY(26px) } }
aside { position: absolute; inset-inline-start: clamp(14px, 6vw, 88px); bottom: clamp(16px, 5vh, 52px); width: min(500px, calc(100% - 100px)); background: rgb(255 255 255 / .82); backdrop-filter: blur(16px); border-radius: 24px; padding: 11px; display: flex; gap: 18px; align-items: center; animation: up 1s .45s var(--ease) both } aside img { flex: none; width: 110px; height: 110px; object-fit: cover; border-radius: 17px } aside h2 { font-size: 26px; font-weight: 400 } aside p { font-size: 15px; margin: 6px 0 5px; line-height: 1.45; padding-inline-end: 14px } aside > button { position: absolute; top: 8px; inset-inline-end: 8px; width: 40px; height: 40px; display: grid; place-items: center }
.down { position: absolute; bottom: clamp(16px, 5vh, 52px); inset-inline-end: clamp(16px, 6vw, 88px); width: 58px; height: 58px; border-radius: 50%; background: #fff; display: grid; place-items: center; box-shadow: var(--shadow); transition: transform .3s var(--ease) } .down:hover { transform: translateY(5px) }
.stays { padding-top: 34px } .sb { max-width: 980px; margin-inline: auto } .head { margin: 78px 0 30px } .head p { margin-top: 10px } .grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 320px), 1fr)); gap: 38px 26px }
.tourband { position: relative; margin-top: 110px; height: min(780px, 92vh); min-height: 540px; overflow: hidden; background: #1a2529; color: #fff } .tourband > img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: 0; transition: opacity 1.2s } .tourband > img.on { opacity: 1; animation: drift 9s linear both } @keyframes drift { from { transform: scale(1) } to { transform: scale(1.07) } } .tourband::after { content: ''; position: absolute; inset: 0; background: linear-gradient(0deg, rgb(8 18 22 / .86), rgb(8 18 22 / .28) 55%, rgb(8 18 22 / .1)) } .tourband .wrap { position: relative; z-index: 2; height: 100%; display: flex; align-items: flex-end; justify-content: space-between; gap: 32px; padding-bottom: 60px; flex-wrap: wrap; align-content: flex-end } .tourband h2 { max-width: 15ch } .tourband p { max-width: 46ch; margin: 16px 0 26px; font-size: 17px }
.rooms { display: flex; gap: 6px; background: rgb(255 255 255 / .16); backdrop-filter: blur(14px); border-radius: 99px; padding: 6px; overflow-x: auto; max-width: 100% } .rooms button { flex: none; padding: 9px 18px; border-radius: 99px; white-space: nowrap; transition: background .25s, color .25s } .rooms .on { background: #fff; color: var(--ink) } .rooms .n { display: grid; place-items: center; padding: 9px 13px }
.steps { padding-top: 110px } ol { list-style: none; margin: 40px 0 0; padding: 0; display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px } li h3 { margin: 20px 0 8px; font-weight: 550 } .steps li { background: var(--mist); border-radius: 22px; padding: 30px } .steps li:nth-child(2) { background: var(--sky) }
.where { padding-top: 110px; display: grid; grid-template-columns: 1fr 1.7fr; gap: 48px; align-items: center } .wt p { margin: 14px 0 22px } .wt li a { display: flex; gap: 14px; align-items: center; padding: 14px 4px; border-bottom: 1px solid var(--line); font-size: 18px; transition: padding .3s var(--ease) } .wt li a:hover { padding-inline-start: 12px } .wt li span:first-child { flex: 1 } .mp { height: 500px }
.about { margin-top: 110px; background: var(--sky); padding: 100px 0 } .about .wrap { display: grid; grid-template-columns: 1.15fr 1fr; gap: 72px; align-items: center } .about p { margin: 18px 0; font-size: 17px; max-width: 52ch } figure { position: relative; padding: 0 0 60px } [dir=ltr] figure { padding-right: 60px } figure img { border-radius: 22px; aspect-ratio: 3/2; object-fit: cover; width: 100% } figure img + img { position: absolute; width: 46%; bottom: 0; inset-inline-end: 0; border: 8px solid var(--sky) }
.contact { padding-top: 100px; display: grid; grid-template-columns: 1fr 1.25fr; gap: 60px } .contact h2 + p { margin-top: 14px; max-width: 38ch } form.card { display: grid; gap: 18px; justify-items: start; padding: 30px } form .field { width: 100% } .two { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; width: 100% }
@media (max-width: 1120px) { header { grid-template-columns: auto 1fr; height: 68px } .burger { display: grid } nav { display: none; position: absolute; top: 100%; inset-inline: 10px; background: #fffffff5; border-radius: 18px; padding: 14px 24px; flex-direction: column; align-items: stretch; gap: 0; font-size: 19px } nav.show { display: flex } nav i { display: none } nav a { padding: 12px 0 } }
@media (max-width: 860px) { .where, .about .wrap, .contact { grid-template-columns: 1fr; gap: 36px } ol { grid-template-columns: 1fr } .tourband .wrap { padding-bottom: 32px } .steps, .where, .contact { padding-top: 76px } .about { padding: 72px 0 } }
@media (max-width: 640px) { .lang, .hide { display: none } .stage { border-radius: 20px } header { padding: 0 14px } .sky img { object-position: 46% 100% } aside img { width: 74px; height: 92px } aside p { font-size: 14px } aside h2 { font-size: 21px } .down { display: none } aside { width: calc(100% - 28px) } .two { grid-template-columns: 1fr } .head { margin-top: 56px } }
</style>
