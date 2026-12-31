<script setup>
import { computed, onMounted, ref } from 'vue'
import ApartmentViewer from './components/ApartmentViewer.vue'
import MapExperience from './components/MapExperience.vue'
import { properties as propertySeed } from './data/properties'
import { apiRequest, clearSession, createBooking, getCurrentUser, listBookings, payBooking, requestOtp, setSession, storedUser, verifyOtp } from './services/api'

const locale = ref('EN')
const accountOpen = ref(false)
const accountView = ref('email')
const email = ref('')
const otp = ref('')
const authBusy = ref(false)
const authError = ref('')
const authNotice = ref('')
const currentUser = ref(storedUser())
const bookings = ref([])
const adminUsers = ref([])
const adminReservations = ref([])
const properties = ref(propertySeed.map((home) => ({ ...home, is_active: true })))
const tourHome = ref(null)
const detailHome = ref(null)
const saved = ref(JSON.parse(localStorage.getItem('appart3d_saved') || '[]'))
const selectedType = ref('All stays')
const searchLocation = ref('Bali, Indonesia')
const searchStart = ref(new Date(Date.now() + 14 * 86400000).toISOString().slice(0, 10))
const searchEnd = ref(new Date(Date.now() + 17 * 86400000).toISOString().slice(0, 10))
const searchGuests = ref(2)
const bookingStart = ref(searchStart.value)
const bookingEnd = ref(searchEnd.value)
const bookingGuests = ref(2)
const showAdmin = ref(false)
const showMap = ref(false)
const assistantOpen = ref(false)
const menuOpen = ref(false)
const bookingBusy = ref(false)
const checkoutBooking = ref(null)
const checkoutError = ref('')
const paymentMethod = ref('demo-card')
const paymentComplete = ref(null)
const adminBusy = ref(false)
const adminNotice = ref('')
const searchError = ref('')
const adminPrice = ref(185)
const adminPropertyId = ref(1)
const newProperty = ref({ name: '', location: '', type: 'Apartment', price: 120, beds: 1, baths: 1, guests: 2, image: 'photo-1600607687939-ce8a6c25118c', latitude: -8.65, longitude: 115.2 })
const translations = {
  EN: { explore: 'Find a place that feels like yours.', intro: 'Beautiful stays, thoughtfully selected. Explore every corner before you arrive.', search: 'Find your next stay', destination: 'Where to?', dates: 'When', guests: 'Who', popular: 'Stays made for', anywhere: 'slow mornings', seeAll: 'View all stays', tour: 'Explore in 3D', homes: 'homes to fall for', map: 'Explore the map', signIn: 'Sign in', join: 'Join Appart3D', admin: 'Admin dashboard' },
  FR: { explore: 'Trouvez un lieu qui vous ressemble.', intro: 'Des séjours choisis avec soin. Explorez chaque recoin avant votre arrivée.', search: 'Trouver votre séjour', destination: 'Où ?', dates: 'Quand', guests: 'Voyageurs', popular: 'Des séjours pour', anywhere: 'ralentir', seeAll: 'Voir les séjours', tour: 'Visiter en 3D', homes: 'lieux à découvrir', map: 'Explorer la carte', signIn: 'Connexion', join: 'Rejoindre Appart3D', admin: 'Administration' },
  EWE: { explore: 'Nɔƒe si le wò ŋutɔ la dim.', intro: 'Nɔƒe nyuiwo, míewɔe kple dzidzɔ. Kpɔ nɔƒe sia nɔƒe hafi nàva.', search: 'Di nɔƒe', destination: 'Afika?', dates: 'Ɣekaɣie', guests: 'Ame kae', popular: 'Nɔƒe siwo le', anywhere: 'didi', seeAll: 'Kpɔ nɔƒe katã', tour: 'Kpɔ le 3D me', homes: 'nɔƒe nyuiwo', map: 'Kpɔ nɔnɔƒe', signIn: 'Ge ɖe eme', join: 'Kpe ɖe Appart3D ŋu', admin: 'Admin' },
  KAB: { explore: 'Wɔ yɔɔ kɩŋ nɛ kɩna.', intro: 'Yɔɔ kɩŋ nɛ yɔɔtɔ. Kpɔ yɔɔ kɩŋ pɛɛ kɩnɛ yɔɔ.', search: 'Yɔɔ kɩŋ yɔɔ', destination: 'Kɩŋ?', dates: 'Ɣeka', guests: 'Baa', popular: 'Yɔɔ kɩŋ yɔɔ', anywhere: 'yɔɔ', seeAll: 'Kpɔ yɔɔ kɩŋ', tour: 'Kpɔ 3D', homes: 'yɔɔ kɩŋ', map: 'Kpɔ map', signIn: 'Ge ɖe eme', join: 'Kpe Appart3D', admin: 'Admin' },
}

const t = computed(() => translations[locale.value] || translations.EN)
const filteredProperties = computed(() => {
  const availableHomes = properties.value.filter((home) => home.is_active !== false)
  const place = searchLocation.value.split(',')[0].trim().toLowerCase()
  const locatedHomes = !place || place === 'bali' || place === 'anywhere'
    ? availableHomes
    : availableHomes.filter((home) => `${home.location} ${home.name}`.toLowerCase().includes(place))
  return selectedType.value === 'All stays' ? locatedHomes : locatedHomes.filter((home) => home.type === selectedType.value)
})
const stayNights = computed(() => Math.max(1, Math.ceil((new Date(`${bookingEnd.value}T12:00:00`) - new Date(`${bookingStart.value}T12:00:00`)) / 86400000)))
const bookingTotal = computed(() => (detailHome.value?.price || 0) * stayNights.value)
const toggleSaved = (id) => {
  saved.value = saved.value.includes(id) ? saved.value.filter((item) => item !== id) : [...saved.value, id]
  localStorage.setItem('appart3d_saved', JSON.stringify(saved.value))
}
const photo = (id, width = 900) => `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${width}&q=85`

function openAuth() {
  email.value = currentUser.value?.email || ''
  accountView.value = 'email'
  authError.value = ''
  authNotice.value = ''
  accountOpen.value = true
}

async function sendCode() {
  authBusy.value = true
  authError.value = ''
  authNotice.value = ''
  try {
    const result = await requestOtp(email.value)
    accountView.value = 'code'
    authNotice.value = result.dev_code ? `Local development code: ${result.dev_code}` : 'A sign-in code was sent to your email.'
  } catch (error) {
    authError.value = error.message
  } finally {
    authBusy.value = false
  }
}

async function confirmCode() {
  authBusy.value = true
  authError.value = ''
  try {
    const session = await verifyOtp(email.value, otp.value)
    setSession(session)
    currentUser.value = session.user
    accountOpen.value = false
    bookings.value = await listBookings()
    if (detailHome.value) await submitBooking()
  } catch (error) {
    authError.value = error.message
  } finally {
    authBusy.value = false
  }
}

function signOut() {
  clearSession()
  currentUser.value = null
  bookings.value = []
  showAdmin.value = false
}

async function startBooking(home) {
  detailHome.value = home
  bookingStart.value = searchStart.value
  bookingEnd.value = searchEnd.value
  bookingGuests.value = Math.min(searchGuests.value, home.guests)
}

async function searchAvailability() {
  try {
    searchError.value = ''
    properties.value = await apiRequest(
      `/properties?start_date=${encodeURIComponent(searchStart.value)}&end_date=${encodeURIComponent(searchEnd.value)}&guests=${encodeURIComponent(searchGuests.value)}`,
    )
    showMap.value = true
    document.querySelector('#stays')?.scrollIntoView({ behavior: 'smooth' })
  } catch (error) {
    searchError.value = error.message
  }
}

async function submitBooking() {
  if (!currentUser.value) {
    openAuth()
    return
  }
  bookingBusy.value = true
  checkoutError.value = ''
  try {
    const booking = await createBooking({
      property_id: detailHome.value.id,
      start_date: bookingStart.value,
      end_date: bookingEnd.value,
      guests: Number(bookingGuests.value),
    })
    detailHome.value = null
    checkoutBooking.value = booking
  } catch (error) {
    checkoutError.value = error.message
  } finally {
    bookingBusy.value = false
  }
}

async function confirmPayment() {
  bookingBusy.value = true
  checkoutError.value = ''
  try {
    paymentComplete.value = await payBooking(checkoutBooking.value.id, paymentMethod.value)
    bookings.value = await listBookings()
    checkoutBooking.value = null
  } catch (error) {
    checkoutError.value = error.message
  } finally {
    bookingBusy.value = false
  }
}

async function loadBookings() {
  if (!currentUser.value) return openAuth()
  try {
    bookings.value = await listBookings()
    accountView.value = 'bookings'
    accountOpen.value = true
  } catch (error) {
    authError.value = error.message
    openAuth()
  }
}

async function changeAdminPrice(home) {
  adminBusy.value = true
  adminNotice.value = ''
  try {
    const updated = await apiRequest(`/admin/properties/${home.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ price: Number(adminPrice.value) }),
    })
    properties.value = properties.value.map((item) => item.id === updated.id ? { ...item, price: updated.price } : item)
    adminNotice.value = `${home.name} price saved.`
  } catch (error) {
    adminNotice.value = error.message
  } finally {
    adminBusy.value = false
  }
}

async function togglePropertyAvailability(home) {
  adminBusy.value = true
  try {
    const updated = await apiRequest(`/admin/properties/${home.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ is_active: !home.is_active }),
    })
    properties.value = properties.value.map((item) => item.id === updated.id ? { ...item, is_active: updated.is_active } : item)
    adminNotice.value = `${home.name} is ${updated.is_active ? 'visible to guests' : 'hidden from guests'}.`
  } catch (error) {
    adminNotice.value = error.message
  } finally {
    adminBusy.value = false
  }
}

async function addProperty() {
  adminBusy.value = true
  try {
    const created = await apiRequest('/admin/properties', {
      method: 'POST',
      body: JSON.stringify(newProperty.value),
    })
    properties.value.push(created)
    adminPropertyId.value = created.id
    adminPrice.value = created.price
    adminNotice.value = `${created.name} has been added to the local catalogue.`
    newProperty.value = { name: '', location: '', type: 'Apartment', price: 120, beds: 1, baths: 1, guests: 2, image: 'photo-1600607687939-ce8a6c25118c', latitude: -8.65, longitude: 115.2 }
  } catch (error) {
    adminNotice.value = error.message
  } finally {
    adminBusy.value = false
  }
}

async function refreshAdmin() {
  try {
    const [users, reservations, allProperties] = await Promise.all([
      apiRequest('/admin/users'),
      apiRequest('/admin/bookings'),
      apiRequest('/admin/properties'),
    ])
    adminUsers.value = users
    adminReservations.value = reservations
    properties.value = allProperties
  } catch (error) {
    adminNotice.value = error.message
  }
}

async function toggleClient(user) {
  try {
    const updated = await apiRequest(`/admin/users/${user.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ is_active: !user.is_active }),
    })
    adminUsers.value = adminUsers.value.map((item) => item.id === updated.id ? { ...item, is_active: updated.is_active } : item)
  } catch (error) {
    adminNotice.value = error.message
  }
}

async function cancelAdminBooking(booking) {
  try {
    const updated = await apiRequest(`/admin/bookings/${booking.id}`, {
      method: 'PATCH',
      body: JSON.stringify({ status: 'cancelled' }),
    })
    adminReservations.value = adminReservations.value.map((item) => item.id === updated.id ? updated : item)
  } catch (error) {
    adminNotice.value = error.message
  }
}

onMounted(async () => {
  try {
    properties.value = await apiRequest('/properties')
  } catch {
    // La vitrine conserve les logements de démonstration si l’API est indisponible.
  }
  if (currentUser.value) {
    try {
      currentUser.value = await getCurrentUser()
      localStorage.setItem('appart3d_session_user', JSON.stringify(currentUser.value))
      bookings.value = await listBookings()
    } catch {
      clearSession()
      currentUser.value = null
    }
  }
})

function handleMapSelect(home) {
  tourHome.value = home
}
</script>

<template>
  <div class="site-shell">
    <header class="topbar">
      <a class="brand" href="#top" aria-label="Appart3D home"><span class="brand-mark">A<span>3</span></span><span>APPART<span class="brand-3d">3D</span></span></a>
      <nav class="main-nav" :class="{ 'nav-open': menuOpen }"><a href="#stays">{{ t.homes }}</a><a href="#experience">3D experience</a><a href="#about">Our approach</a></nav>
      <div class="top-actions">
        <button class="language" @click="locale = locale === 'EN' ? 'FR' : locale === 'FR' ? 'EWE' : locale === 'EWE' ? 'KAB' : 'EN'">{{ locale }} <span>⌄</span></button>
        <button v-if="currentUser" class="quiet-button account-email" @click="loadBookings">{{ currentUser.email }}</button>
        <button v-else class="quiet-button" @click="openAuth">{{ t.signIn }}</button>
        <button v-if="currentUser?.is_admin" class="admin-nav-button" @click="showAdmin = true; refreshAdmin()">Admin dashboard</button>
        <button v-if="currentUser" class="join-button" @click="signOut">Sign out <span>↗</span></button>
        <button v-else class="join-button" @click="openAuth">{{ t.join }} <span>↗</span></button>
        <button class="menu-toggle" @click="menuOpen = !menuOpen" aria-label="Toggle menu">☰</button>
      </div>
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

      <section class="search-wrap" aria-label="Search stays">
        <div class="search-bar">
          <div class="search-title"><span class="search-kicker">START EXPLORING</span><strong>{{ t.search }}</strong></div>
          <label class="search-field"><span class="field-icon">⌖</span><span><small>{{ t.destination }}</small><input v-model="searchLocation" aria-label="Destination" /></span></label>
          <label class="search-field"><span class="field-icon">▦</span><span><small>{{ t.dates }}</small><input v-model="searchStart" type="date" aria-label="Check-in" /><input v-model="searchEnd" type="date" :min="searchStart" aria-label="Check-out" /></span></label>
          <label class="search-field"><span class="field-icon">♙</span><span><small>{{ t.guests }}</small><select v-model.number="searchGuests" aria-label="Guests"><option v-for="count in 1 + 15" :key="count" :value="count">{{ count }} guest{{ count > 1 ? 's' : '' }}</option></select></span></label>
          <button class="search-submit" aria-label="Search stays" @click="searchAvailability">↗</button>
        </div>
        <div class="search-foot"><span>Try <b>Ubud</b>, <b>Seminyak</b>, or <b>Bali</b></span><span class="availability"><i></i> LIVE AVAILABILITY</span></div>
      </section>

      <section class="stays-section" id="stays">
        <div class="section-head"><div><div class="eyebrow"><span class="eyebrow-dot"></span> THE APPART3D COLLECTION</div><h2>{{ t.popular }}<br /><em>{{ t.anywhere }}</em></h2></div><div class="section-intro"><p>Spaces with a little more soul. Find your own pace in places made for the moments in between.</p><a class="text-link" href="#stays">{{ t.seeAll }} <span>↗</span></a></div></div>
        <div class="filter-row"><div class="filters"><button v-for="kind in ['All stays', 'Villa', 'Apartment', 'Bungalow']" :key="kind" class="filter-pill" :class="{ active: selectedType === kind }" @click="selectedType = kind">{{ kind === 'All stays' ? '✳  ' : '' }}{{ kind }}</button></div><button class="map-toggle" @click="showMap = !showMap">⌖ {{ showMap ? 'Hide map' : t.map }} <span>↗</span></button></div>
        <p v-if="searchError" class="form-error">{{ searchError }}</p>
        <MapExperience v-if="showMap" :properties="filteredProperties" @select="handleMapSelect" />
        <div class="property-grid"><article v-for="(home, index) in filteredProperties" :key="home.id" class="property-card" tabindex="0" @click="startBooking(home)" @keydown.enter="startBooking(home)">
          <div class="property-photo" :class="`tone-${home.tone}`"><img :src="photo(home.image, 900)" :alt="home.name + ' interior'" loading="lazy" /><span class="photo-index">0{{ index + 1 }} / 0{{ filteredProperties.length }}</span><button class="save-button" :class="{ saved: saved.includes(home.id) }" @click.stop="toggleSaved(home.id)" :aria-label="saved.includes(home.id) ? 'Remove saved stay' : 'Save stay'">{{ saved.includes(home.id) ? '♥' : '♡' }}</button><button class="tour-chip" @click.stop="tourHome = home">◉ {{ t.tour }}</button><span class="tag">{{ home.tag }}</span></div>
          <div class="property-meta"><div class="property-name"><div><h3>{{ home.name }}</h3><p>{{ home.location }}</p></div><span class="rating">★ {{ home.rating }}</span></div><div class="property-details"><span>{{ home.beds }} beds · {{ home.baths }} baths · {{ home.guests }} guests</span><span><b>${{ home.price }}</b> / night</span></div></div>
        </article></div>
        <div class="collection-end"><span>SHOWING {{ filteredProperties.length }} THOUGHTFUL STAYS</span><button class="outline-button" @click="showMap = true">{{ t.seeAll }} <span>↗</span></button></div>
      </section>

      <section class="experience-section" id="experience"><div class="experience-image"><img :src="photo('photo-1600210492486-724fe5c67fb0', 1500)" alt="Living room with natural textures and an open plan" loading="lazy" /><div class="experience-stamp">A MORE<br />PERSONAL<br /><i>kind of stay</i></div></div><div class="experience-copy"><div class="eyebrow light"><span class="eyebrow-dot"></span> STEP INSIDE BEFORE YOU ARRIVE</div><h2>See the details.<br /><em>Feel the place.</em></h2><p>Walk through an interactive 3D cutaway, explore room by room and see the layout before you arrive.</p><button class="light-button" @click="tourHome = properties[0]">Explore a home in 3D <span>↗</span></button><div class="experience-caption"><span>01 / INTERACTIVE HOME TOURS</span><span>YOUR STAY, IN EVERY DETAIL</span></div></div></section>

      <section class="bottom-cta"><span class="eyebrow"><span class="eyebrow-dot"></span> MADE FOR MEMBERS</span><h2>Good stays.<br /><em>Even better benefits.</em></h2><p>Join for 10% off your stays, preferred breakfast rates and a little more room to feel at home.</p><button class="join-button dark" @click="openAuth">{{ t.join }} <span>↗</span></button><span class="cta-scribble">stay a little<br />longer ↗</span></section>
    </main>

    <footer class="footer"><a class="brand" href="#top"><span class="brand-mark">A<span>3</span></span><span>APPART<span class="brand-3d">3D</span></span></a><span>Considered places. Memorable stays.</span><div><a href="#stays">Explore</a><a href="#about">About</a><button v-if="currentUser?.is_admin" @click="showAdmin = !showAdmin; refreshAdmin()">{{ t.admin }}</button><button @click="loadBookings">My bookings</button></div><small>© 2026 APPART3D</small></footer>

    <div v-if="accountOpen" class="modal-backdrop" @click.self="accountOpen = false"><div class="account-modal auth-flow"><button class="modal-close" @click="accountOpen = false">×</button>
      <template v-if="accountView === 'email'"><div class="eyebrow"><span class="eyebrow-dot"></span> WELCOME TO APPART3D</div><h2>Make yourself<br /><em>at home.</em></h2><p>We’ll email you a one-time code to create your account or sign in.</p><form @submit.prevent="sendCode"><label>Email address<input v-model="email" type="email" autocomplete="email" placeholder="you@example.com" required /></label><button class="modal-submit" :disabled="authBusy">{{ authBusy ? 'Sending…' : 'Send verification code' }} <span>↗</span></button></form></template>
      <template v-else-if="accountView === 'code'"><div class="eyebrow"><span class="eyebrow-dot"></span> CHECK YOUR INBOX</div><h2>One little<br /><em>step to go.</em></h2><p>Enter the six-digit sign-in code sent to {{ email }}.</p><div v-if="authNotice" class="auth-notice">{{ authNotice }}</div><form @submit.prevent="confirmCode"><label>Six-digit code<input v-model="otp" inputmode="numeric" autocomplete="one-time-code" maxlength="6" pattern="[0-9]{6}" required /></label><button class="modal-submit" :disabled="authBusy">{{ authBusy ? 'Verifying…' : 'Verify and continue' }} <span>↗</span></button></form><button class="back-link" @click="accountView = 'email'; authError = ''">Use another email address</button></template>
      <template v-else><div class="eyebrow"><span class="eyebrow-dot"></span> YOUR APPART3D BOOKINGS</div><h2>Your stays.</h2><p>{{ currentUser?.email }}</p><div v-if="!bookings.length" class="empty-bookings">No reservations yet. Find a stay to get started.</div><div v-for="booking in bookings" :key="booking.id" class="booking-row"><b>{{ booking.property_name }}</b><span>{{ booking.start_date }} → {{ booking.end_date }} · {{ booking.nights }} nights</span><strong>${{ (booking.total_cents / 100).toFixed(2) }} · {{ booking.status }}</strong></div></template>
      <p v-if="authError" class="form-error">{{ authError }}</p><small>By continuing, you agree to our terms and privacy policy.</small>
    </div></div>

    <div v-if="detailHome" class="modal-backdrop" @click.self="detailHome = null"><div class="stay-modal"><button class="modal-close" @click="detailHome = null">×</button><img :src="photo(detailHome.image, 1000)" :alt="detailHome.name" /><div class="stay-modal-content"><div class="eyebrow"><span class="eyebrow-dot"></span> {{ detailHome.location }} · {{ detailHome.type }}</div><h2>{{ detailHome.name }}</h2><p>{{ detailHome.beds }} bedrooms · {{ detailHome.baths }} bathrooms · Up to {{ detailHome.guests }} guests · ★ {{ detailHome.rating }} ({{ detailHome.reviews }} stays)</p><div class="booking-fields"><label>Check-in<input v-model="bookingStart" type="date" /></label><label>Check-out<input v-model="bookingEnd" type="date" :min="bookingStart" /></label><label>Guests<select v-model.number="bookingGuests"><option v-for="count in detailHome.guests" :key="count" :value="count">{{ count }} guest{{ count > 1 ? 's' : '' }}</option></select></label></div><div class="price-summary"><span>${{ detailHome.price }} × {{ stayNights }} nights</span><b>${{ bookingTotal }}</b><span>Service fee</span><b>$0</b><strong>Total (USD)</strong><strong>${{ bookingTotal }}</strong></div><p v-if="checkoutError" class="form-error">{{ checkoutError }}</p><button class="modal-submit" :disabled="bookingBusy" @click="submitBooking">{{ bookingBusy ? 'Checking availability…' : currentUser ? 'Continue to payment' : 'Sign in to reserve' }} <span>↗</span></button><small>Dates are confirmed by the Appart3D reservation service.</small></div></div></div>

    <div v-if="checkoutBooking" class="modal-backdrop" @click.self="checkoutBooking = null"><div class="checkout-modal"><button class="modal-close" @click="checkoutBooking = null">×</button><div class="eyebrow"><span class="eyebrow-dot"></span> SECURE CHECKOUT PREVIEW</div><h2>Almost on your way.</h2><p>{{ checkoutBooking.property_name }} · {{ checkoutBooking.start_date }} to {{ checkoutBooking.end_date }} · {{ checkoutBooking.guests }} guests</p><div class="checkout-total"><span>Total due</span><b>${{ (checkoutBooking.total_cents / 100).toFixed(2) }} USD</b></div><label class="payment-choice"><input v-model="paymentMethod" type="radio" value="demo-card" /> <span><b>Card payment demo</b><small>Test checkout only · no card details collected</small></span><i>▣</i></label><label class="payment-choice"><input v-model="paymentMethod" type="radio" value="demo-wallet" /> <span><b>Digital wallet demo</b><small>Simulated payment confirmation</small></span><i>◉</i></label><p class="demo-note">This records a simulated successful payment. No money is charged and no payment provider is contacted.</p><p v-if="checkoutError" class="form-error">{{ checkoutError }}</p><button class="modal-submit" :disabled="bookingBusy" @click="confirmPayment">{{ bookingBusy ? 'Confirming demo payment…' : 'Confirm simulated payment' }} <span>↗</span></button></div></div>

    <div v-if="paymentComplete" class="modal-backdrop" @click.self="paymentComplete = null"><div class="checkout-modal success-modal"><button class="modal-close" @click="paymentComplete = null">×</button><div class="success-mark">✓</div><div class="eyebrow"><span class="eyebrow-dot"></span> BOOKING CONFIRMED</div><h2>Your stay is saved.</h2><p>{{ paymentComplete.message }}</p><div class="checkout-total"><span>Demo reference</span><b>{{ paymentComplete.reference }}</b></div><button class="modal-submit" @click="paymentComplete = null; loadBookings()">View my bookings <span>↗</span></button></div></div>

    <div v-if="showAdmin && currentUser?.is_admin" class="modal-backdrop" @click.self="showAdmin = false"><div class="admin-panel admin-dashboard"><button class="modal-close" @click="showAdmin = false">×</button><div class="eyebrow"><span class="eyebrow-dot"></span> APPART3D OPERATIONS</div><h2>Admin dashboard</h2><p class="admin-sub">Signed in as {{ currentUser.email }}. Changes below are saved to the local database.</p><div class="admin-stats"><div><span>ACTIVE STAYS</span><b>{{ properties.filter((home) => home.is_active !== false).length }}</b><small>Local catalogue</small></div><div><span>RESERVATIONS</span><b>{{ adminReservations.length }}</b><small>All local bookings</small></div><div><span>CLIENT ACCOUNTS</span><b>{{ adminUsers.length }}</b><small>OTP verified</small></div></div><h3>Manage stays and prices</h3><label class="admin-property-select">Property<select v-model.number="adminPropertyId" @change="adminPrice = properties.find((home) => home.id === adminPropertyId)?.price || 120"><option v-for="home in properties" :key="home.id" :value="home.id">{{ home.name }} · ${{ home.price }}</option></select></label><label class="admin-price-input">Price in USD<input v-model.number="adminPrice" type="number" min="1" /></label><button class="modal-submit" :disabled="adminBusy" @click="changeAdminPrice(properties.find((home) => home.id === adminPropertyId))">{{ adminBusy ? 'Saving…' : 'Save price' }} <span>↗</span></button><div class="admin-property-list"><div v-for="home in properties" :key="home.id"><span>{{ home.name }} · {{ home.is_active ? 'Visible' : 'Hidden' }}</span><button :disabled="adminBusy" @click="togglePropertyAvailability(home)">{{ home.is_active ? 'Hide' : 'Publish' }}</button></div></div><h3>Add a stay</h3><form class="admin-create-form" @submit.prevent="addProperty"><input v-model="newProperty.name" placeholder="Property name" required /><input v-model="newProperty.location" placeholder="Location" required /><select v-model="newProperty.type"><option>Apartment</option><option>Villa</option><option>Bungalow</option></select><div class="admin-create-numbers"><input v-model.number="newProperty.price" type="number" min="1" aria-label="Nightly price" /><input v-model.number="newProperty.beds" type="number" min="1" aria-label="Bedrooms" /><input v-model.number="newProperty.baths" type="number" min="1" aria-label="Bathrooms" /><input v-model.number="newProperty.guests" type="number" min="1" aria-label="Guests" /></div><div class="admin-create-coordinates"><input v-model.number="newProperty.latitude" type="number" step="any" aria-label="Latitude" placeholder="Latitude" /><input v-model.number="newProperty.longitude" type="number" step="any" aria-label="Longitude" placeholder="Longitude" /></div><input v-model="newProperty.image" placeholder="Unsplash photo identifier" required /><button class="modal-submit" :disabled="adminBusy">Add property <span>↗</span></button></form><h3>Client accounts</h3><div class="admin-property-list"><div v-for="user in adminUsers" :key="user.id"><span>{{ user.email }} · {{ user.booking_count }} stays · {{ user.is_active ? 'Active' : 'Disabled' }}</span><button v-if="user.id !== currentUser.id" @click="toggleClient(user)">{{ user.is_active ? 'Disable' : 'Enable' }}</button></div></div><h3>Reservations</h3><div class="admin-property-list"><div v-for="booking in adminReservations" :key="booking.id" class="admin-booking-row"><span>{{ booking.property_name }} · {{ booking.email }} · {{ booking.start_date }} · {{ booking.status }}</span><button v-if="booking.status !== 'cancelled'" @click="cancelAdminBooking(booking)">Cancel</button></div></div><p v-if="adminNotice" class="admin-notice">{{ adminNotice }}</p><div class="admin-rows"><button @click="loadBookings">View my reservations <i>↗</i></button><button @click="signOut(); showAdmin = false">Sign out <i>↗</i></button></div></div></div>

    <div v-if="tourHome" class="modal-backdrop tour-backdrop" @click.self="tourHome = null"><div class="tour-modal"><button class="modal-close" @click="tourHome = null">×</button><div class="tour-heading"><span class="tour-badge">◉ INTERACTIVE 3D HOME</span><div><span>{{ tourHome.location }}</span><h2>{{ tourHome.name }}</h2></div></div><ApartmentViewer :property="tourHome" /><div class="tour-footer"><span>LIVE 3D CUTAWAY MODEL</span><span>Rotate and zoom · Select a room to explore</span><button @click="tourHome = null">Close preview ×</button></div></div></div>

    <div v-if="assistantOpen" class="assistant-panel"><button class="modal-close" @click="assistantOpen = false">×</button><div class="eyebrow"><span class="eyebrow-dot"></span> YOUR STAY ASSISTANT</div><h3>How can I help?</h3><p>Tell me what kind of stay you’re looking for. I’m here to help you explore.</p><div class="assistant-message">Try a search like <b>“quiet villa near the beach”</b></div><div class="assistant-input"><input placeholder="Ask about a stay…" /><button>↗</button></div><small>Text assistant preview · Voice support coming later</small></div>
    <button class="assistant-bubble" @click="assistantOpen = !assistantOpen" aria-label="Open stay assistant"><span>✳</span><small>Need a hand?</small></button>
  </div>
</template>
