<script setup>
import { computed, ref } from 'vue'
import { properties } from './data/properties'

const locale = ref('EN')
const accountOpen = ref(false)
const tourHome = ref(null)
const saved = ref([])
const selectedType = ref('All stays')
const searchLocation = ref('Bali, Indonesia')
const dates = ref('Jun 15 – 20')
const guests = ref('2 guests')
const showAdmin = ref(false)
const showMap = ref(false)
const assistantOpen = ref(false)
const menuOpen = ref(false)
const translations = {
  EN: { explore: 'Find a place that feels like yours.', intro: 'Beautiful stays, thoughtfully selected. Explore every corner before you arrive.', search: 'Find your next stay', destination: 'Where to?', dates: 'When', guests: 'Who', popular: 'Stays made for', anywhere: 'slow mornings', seeAll: 'View all stays', tour: 'Explore in 3D', homes: 'homes to fall for', map: 'Explore the map', member: 'Member savings', signIn: 'Sign in', join: 'Join Appart3D', admin: 'Admin preview' },
  FR: { explore: 'Trouvez un lieu qui vous ressemble.', intro: 'Des séjours choisis avec soin. Explorez chaque recoin avant votre arrivée.', search: 'Trouver votre séjour', destination: 'Où ?', dates: 'Quand', guests: 'Voyageurs', popular: 'Des séjours pour', anywhere: 'ralentir', seeAll: 'Voir tous les séjours', tour: 'Visiter en 3D', homes: 'lieux à découvrir', map: 'Explorer la carte', member: 'Avantages membres', signIn: 'Connexion', join: 'Rejoindre Appart3D', admin: 'Aperçu admin' },
  EWE: { explore: 'Nɔƒe si le wò ŋutɔ la dim.', intro: 'Nɔƒe nyuiwo, míewɔe kple dzidzɔ. Kpɔ nɔƒe sia nɔƒe hafi nàva.', search: 'Di nɔƒe', destination: 'Afika?', dates: 'Ɣekaɣie', guests: 'Ame kae', popular: 'Nɔƒe siwo le', anywhere: 'didi', seeAll: 'Kpɔ nɔƒe katã', tour: 'Kpɔ le 3D me', homes: 'nɔƒe nyuiwo', map: 'Kpɔ nɔnɔƒe', member: 'Xexlẽvi ƒe viɖe', signIn: 'Ge ɖe eme', join: 'Kpe ɖe Appart3D ŋu', admin: 'Admin kpɔɖeŋu' },
  KAB: { explore: 'Wɔ yɔɔ kɩŋ nɛ kɩna.', intro: 'Yɔɔ kɩŋ nɛ yɔɔtɔ. Kpɔ yɔɔ kɩŋ pɛɛ kɩnɛ yɔɔ.', search: 'Yɔɔ kɩŋ yɔɔ', destination: 'Kɩŋ?', dates: 'Ɣeka', guests: 'Baa', popular: 'Yɔɔ kɩŋ yɔɔ', anywhere: 'yɔɔ', seeAll: 'Kpɔ yɔɔ kɩŋ', tour: 'Kpɔ 3D', homes: 'yɔɔ kɩŋ', map: 'Kpɔ map', member: 'Xexlẽvi', signIn: 'Ge ɖe eme', join: 'Kpe Appart3D', admin: 'Admin' },
}
const t = computed(() => translations[locale.value] || translations.EN)
const filteredProperties = computed(() => selectedType.value === 'All stays' ? properties : properties.filter(home => home.type === selectedType.value))
const toggleSaved = (id) => saved.value.includes(id) ? saved.value = saved.value.filter(item => item !== id) : saved.value.push(id)
const photo = (id, width = 900) => `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${width}&q=85`
</script>

<template>
  <div class="site-shell">
    <header class="topbar">
      <a class="brand" href="#top" aria-label="Appart3D home"><span class="brand-mark">A<span>3</span></span><span>APPART<span class="brand-3d">3D</span></span></a>
      <nav class="main-nav" :class="{ 'nav-open': menuOpen }"><a href="#stays">{{ t.homes }}</a><a href="#experience">3D experience</a><a href="#about">Our approach</a></nav>
      <div class="top-actions"><button class="language" @click="locale = locale === 'EN' ? 'FR' : locale === 'FR' ? 'EWE' : locale === 'EWE' ? 'KAB' : 'EN'">{{ locale }} <span>⌄</span></button><button class="quiet-button" @click="accountOpen = true">{{ t.signIn }}</button><button class="join-button" @click="accountOpen = true">{{ t.join }} <span>↗</span></button><button class="menu-toggle" @click="menuOpen = !menuOpen" aria-label="Toggle menu">☰</button></div>
    </header>

    <main id="top">
      <section class="hero" id="about">
        <img class="hero-image" :src="photo('photo-1600607687939-ce8a6c25118c', 2200)" alt="Warm modern villa opening onto a sunlit garden" />
        <div class="hero-shade"></div>
        <div class="hero-copy"><div class="eyebrow light"><span class="eyebrow-dot"></span> A NEW WAY TO STAY</div><h1>{{ t.explore }}</h1><p>{{ t.intro }}</p><a class="hero-link" href="#stays">{{ t.seeAll }} <span>↘</span></a></div>
        <div class="hero-note"><span class="note-icon">✳</span><span>Chosen with care<br /><b>Made to be lived in.</b></span></div>
        <div class="hero-count"><b>01</b><span> / 06</span><div class="count-line"></div></div>
        <div class="hero-bottom"><span>01 — YOUR NEXT CHAPTER</span><span>SCROLL TO DISCOVER ↓</span></div>
      </section>

      <section class="search-wrap" aria-label="Search stays"><div class="search-bar"><div class="search-title"><span class="search-kicker">START EXPLORING</span><strong>{{ t.search }}</strong></div><label class="search-field"><span class="field-icon">⌖</span><span><small>{{ t.destination }}</small><input v-model="searchLocation" aria-label="Destination" /></span></label><label class="search-field"><span class="field-icon">▦</span><span><small>{{ t.dates }}</small><input v-model="dates" aria-label="Dates" /></span></label><label class="search-field"><span class="field-icon">♙</span><span><small>{{ t.guests }}</small><input v-model="guests" aria-label="Guests" /></span></label><button class="search-submit" aria-label="Search">↗</button></div><div class="search-foot"><span>Try <b>Ubud</b>, <b>ocean view</b>, or <b>slow living</b></span><span class="availability"><i></i> LIVE AVAILABILITY</span></div></section>

      <section class="stays-section" id="stays"><div class="section-head"><div><div class="eyebrow"><span class="eyebrow-dot"></span> THE APPART3D COLLECTION</div><h2>{{ t.popular }}<br /><em>{{ t.anywhere }}</em></h2></div><div class="section-intro"><p>Spaces with a little more soul. Find your own pace in places made for the moments in between.</p><a class="text-link" href="#stays">{{ t.seeAll }} <span>↗</span></a></div></div>
        <div class="filter-row"><div class="filters"><button v-for="kind in ['All stays', 'Villa', 'Apartment', 'Bungalow']" :key="kind" class="filter-pill" :class="{ active: selectedType === kind }" @click="selectedType = kind">{{ kind === 'All stays' ? '✳  ' : '' }}{{ kind }}</button></div><button class="map-toggle" @click="showMap = !showMap">⌖ {{ showMap ? 'Hide map' : t.map }} <span>↗</span></button></div>
        <div v-if="showMap" class="map-preview"><div class="map-grid"></div><div class="map-label"><span>⌖</span><b>{{ searchLocation }}</b><small>{{ filteredProperties.length }} stays nearby</small></div><button v-for="(home, index) in filteredProperties.slice(0, 4)" :key="home.id" class="map-pin" :style="{ left: `${18 + index * 19}%`, top: `${24 + (index % 2) * 38}%` }" @click="tourHome = home">${{ home.price }}</button><div class="map-credit">MAP PREVIEW · LOCATION SEARCH</div></div>
        <div class="property-grid"><article v-for="(home, index) in filteredProperties" :key="home.id" class="property-card"><div class="property-photo" :class="`tone-${home.tone}`"><img :src="photo(home.image, 900)" :alt="home.name + ' interior'" loading="lazy" /><span class="photo-index">0{{ index + 1 }} / 0{{ filteredProperties.length }}</span><button class="save-button" :class="{ saved: saved.includes(home.id) }" @click="toggleSaved(home.id)" :aria-label="saved.includes(home.id) ? 'Remove saved stay' : 'Save stay'">{{ saved.includes(home.id) ? '♥' : '♡' }}</button><button class="tour-chip" @click="tourHome = home">◉ {{ t.tour }}</button><span class="tag">{{ home.tag }}</span></div><div class="property-meta"><div class="property-name"><div><h3>{{ home.name }}</h3><p>{{ home.location }}</p></div><span class="rating">★ {{ home.rating }}</span></div><div class="property-details"><span>{{ home.beds }} beds · {{ home.baths }} baths · {{ home.guests }} guests</span><span><b>${{ home.price }}</b> / night</span></div></div></article></div>
        <div class="collection-end"><span>SHOWING {{ filteredProperties.length }} THOUGHTFUL STAYS</span><button class="outline-button">{{ t.seeAll }} <span>↗</span></button></div>
      </section>

      <section class="experience-section" id="experience"><div class="experience-image"><img :src="photo('photo-1600210492486-724fe5c67fb0', 1500)" alt="Living room with natural textures and an open plan" loading="lazy" /><div class="experience-stamp">A MORE<br />PERSONAL<br /><i>kind of stay</i></div></div><div class="experience-copy"><div class="eyebrow light"><span class="eyebrow-dot"></span> STEP INSIDE BEFORE YOU ARRIVE</div><h2>See the details.<br /><em>Feel the place.</em></h2><p>Walk through the living room, find the sunlit corner, peek into the kitchen. Our immersive 3D tours let you get to know a home before you make it yours.</p><button class="light-button" @click="tourHome = properties[0]">Explore a home in 3D <span>↗</span></button><div class="experience-caption"><span>01 / IMMERSIVE HOME TOURS</span><span>YOUR STAY, IN EVERY DETAIL</span></div></div></section>

      <section class="bottom-cta"><span class="eyebrow"><span class="eyebrow-dot"></span> MADE FOR MEMBERS</span><h2>Good stays.<br /><em>Even better benefits.</em></h2><p>Join for 10% off your stays, preferred breakfast rates and a little more room to feel at home.</p><button class="join-button dark" @click="accountOpen = true">{{ t.join }} <span>↗</span></button><span class="cta-scribble">stay a little<br />longer ↗</span></section>
    </main>

    <footer class="footer"><a class="brand" href="#top"><span class="brand-mark">A<span>3</span></span><span>APPART<span class="brand-3d">3D</span></span></a><span>Considered places. Memorable stays.</span><div><a href="#stays">Explore</a><a href="#about">About</a><button @click="showAdmin = !showAdmin">{{ t.admin }}</button></div><small>© 2026 APPART3D</small></footer>
    <div v-if="showAdmin" class="admin-panel"><button class="modal-close" @click="showAdmin = false">×</button><div class="eyebrow"><span class="eyebrow-dot"></span> APPART3D OPERATIONS</div><h2>Admin overview</h2><p class="admin-sub">A first look at the tools behind every thoughtful stay.</p><div class="admin-stats"><div><span>ACTIVE STAYS</span><b>24</b><small>Across 3 destinations</small></div><div><span>UPCOMING ARRIVALS</span><b>18</b><small>Next 7 days</small></div><div><span>GUEST SATISFACTION</span><b>4.9 <i>★</i></b><small>From 1,284 reviews</small></div></div><div class="admin-rows"><div><span>Property portfolio</span><b>Manage listings <i>↗</i></b></div><div><span>Bookings & calendar</span><b>View reservations <i>↗</i></b></div><div><span>Guest support</span><b>Open inbox <i>↗</i></b></div></div></div>
    <div v-if="accountOpen" class="modal-backdrop" @click.self="accountOpen = false"><div class="account-modal"><button class="modal-close" @click="accountOpen = false">×</button><div class="eyebrow"><span class="eyebrow-dot"></span> WELCOME TO APPART3D</div><h2>Make yourself<br /><em>at home.</em></h2><p>Sign in or create an account to save places and get member perks.</p><label>Email address<input type="email" placeholder="you@example.com" /></label><button class="modal-submit">Continue with email <span>↗</span></button><div class="modal-divider">OR CONTINUE WITH</div><div class="social-row"><button>G&nbsp; Google</button><button>f&nbsp; Facebook</button></div><small>By continuing, you agree to our terms and privacy policy.</small></div></div>
    <div v-if="tourHome" class="modal-backdrop tour-backdrop" @click.self="tourHome = null"><div class="tour-modal"><button class="modal-close" @click="tourHome = null">×</button><div class="tour-scene" :style="{ backgroundImage: `linear-gradient(180deg,transparent 55%,rgba(18,35,31,.7)),url(${photo(tourHome.image, 1600)})` }"><span class="tour-badge">◉ IMMERSIVE PREVIEW</span><div class="tour-caption"><span>{{ tourHome.location }}</span><h2>{{ tourHome.name }}</h2><p>Living room · Kitchen · 2 bedrooms · 2 bathrooms</p></div><button class="tour-compass">↻</button><button class="tour-play">▶ <span>START WALKTHROUGH</span></button><div class="tour-dots"><i class="selected"></i><i></i><i></i><i></i></div></div><div class="tour-footer"><span>360° HOME PREVIEW</span><span>Drag to explore · Select a room to move around</span><button @click="tourHome = null">Close preview ×</button></div></div></div>
    <div v-if="assistantOpen" class="assistant-panel"><button class="modal-close" @click="assistantOpen = false">×</button><div class="eyebrow"><span class="eyebrow-dot"></span> YOUR STAY ASSISTANT</div><h3>How can I help?</h3><p>Tell me what kind of stay you’re looking for. I’m here to help you explore.</p><div class="assistant-message">Try a search like <b>“quiet villa near the beach”</b></div><div class="assistant-input"><input placeholder="Ask about a stay…" /><button>↗</button></div><small>Text assistant preview · Voice support coming later</small></div><button class="assistant-bubble" @click="assistantOpen = !assistantOpen" aria-label="Open stay assistant"><span>✳</span><small>Need a hand?</small></button>
  </div>
</template>
