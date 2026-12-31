<!-- En-tête de l'espace client : navigation, notifications, réglages et compte. -->
<script setup>
import { ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import Logo from './Logo.vue'
import Icon from './Icon.vue'
import LangPicker from './LangPicker.vue'
import { post } from '../lib/api.js'
import { signOut, store, unread } from '../lib/store.js'
import { date } from '../lib/format.js'
const route = useRoute(), router = useRouter(), open = ref('')
watch(() => route.fullPath, () => { open.value = '' })
const toggle = k => { open.value = open.value === k ? '' : k }
function bell() { toggle('bell'); if (open.value && unread.value) post('/notifications/read').then(() => setTimeout(() => store.notes.forEach(n => { n.is_read = true }), 1500)) }
async function leave() { await signOut(); router.push('/') }
const initials = n => n.split(/\s+/).slice(0, 2).map(w => w[0]).join('').toUpperCase()
</script>
<template>
  <header class="top" @keydown.esc="open = ''">
    <div class="in">
      <RouterLink to="/"><Logo /></RouterLink>
      <nav :class="{ show: open === 'menu' }">
        <RouterLink to="/homes">{{ $t('nav_homes') }}</RouterLink>
        <RouterLink v-if="store.user" to="/trips">{{ $t('nav_trips') }}</RouterLink>
        <RouterLink v-if="store.user" to="/saved">{{ $t('nav_saved') }}</RouterLink>
        <RouterLink v-if="store.user?.is_admin" to="/admin">{{ $t('nav_admin') }}</RouterLink>
        <RouterLink v-if="!store.user" to="/#about">{{ $t('nav_about') }}</RouterLink>
        <LangPicker class="only-m" />
      </nav>
      <div class="right">
        <LangPicker class="only-d" />
        <template v-if="store.user">
          <div class="tools">
            <button :aria-label="$t('notifications')" class="t" @click="bell"><Icon name="bell" size="21" /><i v-if="unread" /></button>
            <RouterLink to="/settings" class="t" :aria-label="$t('nav_settings')"><Icon name="gear" size="21" /></RouterLink>
            <button class="ava" :aria-label="$t('account')" @click="toggle('me')">{{ initials(store.user.name) }}</button>
          </div>
          <Transition name="fade">
            <div v-if="open === 'bell'" class="drop wide">
              <b>{{ $t('notifications') }}</b>
              <p v-if="!store.notes.length" class="soft small">{{ $t('no_notifications') }}</p>
              <RouterLink v-for="n in store.notes.slice(0, 8)" :key="n.id" to="/trips" class="nt" :class="{ fresh: !n.is_read }"><Icon :name="n.kind === 'booking_confirmed' ? 'check' : 'close'" size="18" /><span>{{ $t('n_' + n.kind, { home: n.data.home }) }}<small class="soft">{{ date(n.data.start) }}</small></span></RouterLink>
            </div>
            <div v-else-if="open === 'me'" class="drop">
              <p class="who"><b>{{ store.user.name }}</b><span class="soft small">{{ store.user.email }}</span></p>
              <RouterLink v-if="store.user.is_admin" to="/admin"><Icon name="chart" />{{ $t('nav_admin') }}</RouterLink>
              <RouterLink to="/trips"><Icon name="bag" />{{ $t('nav_trips') }}</RouterLink><RouterLink to="/saved"><Icon name="heart" />{{ $t('nav_saved') }}</RouterLink><RouterLink to="/settings"><Icon name="gear" />{{ $t('nav_settings') }}</RouterLink>
              <button @click="leave"><Icon name="out" />{{ $t('sign_out') }}</button>
            </div>
          </Transition>
        </template>
        <template v-else><RouterLink class="link login" :to="{ path: '/login', query: { next: route.fullPath } }">{{ $t('login') }}</RouterLink><RouterLink class="btn dark small" to="/signup">{{ $t('register') }}</RouterLink></template>
        <button class="round only-m" :aria-label="$t('menu')" :aria-expanded="open === 'menu'" @click="toggle('menu')"><Icon :name="open === 'menu' ? 'close' : 'menu'" /></button>
      </div>
    </div>
    <div v-if="open" class="veil" @click="open = ''" />
  </header>
</template>
<style scoped>
.top { position: sticky; top: 0; z-index: 40; background: #fffffff2; backdrop-filter: blur(12px); border-bottom: 1px solid var(--line) } .in { display: flex; align-items: center; gap: 36px; height: 76px; padding-inline: 28px; position: relative; z-index: 2 }
nav { display: flex; gap: 28px; font-size: 16px; color: var(--soft) } nav a { padding: 8px 0; transition: color .2s } nav a:hover, .router-link-active { color: var(--ink) } nav .router-link-active { font-weight: 600 }
.right { margin-inline-start: auto; display: flex; align-items: center; gap: 14px; position: relative } .tools { display: flex; align-items: center; gap: 2px; border: 1px solid var(--line); border-radius: 13px; padding: 4px } .t { width: 42px; height: 40px; display: grid; place-items: center; border-radius: 9px; position: relative } .t:hover { background: var(--mist) } .t i { position: absolute; top: 8px; inset-inline-end: 11px; width: 8px; height: 8px; border-radius: 50%; background: var(--red); box-shadow: 0 0 0 2px #fff }
.ava { width: 40px; height: 40px; border-radius: 9px; background: var(--ink); color: #fff; font-size: 14px; font-weight: 600 }
.drop { position: absolute; top: 58px; inset-inline-end: 0; background: #fff; border: 1px solid var(--line); border-radius: 16px; box-shadow: var(--shadow); padding: 10px; width: 250px; display: grid } .drop.wide { width: min(350px, calc(100vw - 32px)); padding: 16px; gap: 8px } .drop > a, .drop > button { display: flex; gap: 12px; align-items: center; padding: 10px 12px; border-radius: 10px; text-align: start } .drop > a:hover, .drop > button:hover { background: var(--mist) }
.who { display: grid; padding: 8px 12px 12px; border-bottom: 1px solid var(--line); margin-bottom: 6px; overflow-wrap: anywhere } .nt.fresh { background: #eef6fd } .nt span { display: grid; font-size: 14.500px } .veil { position: fixed; inset: 0; height: 100vh; z-index: 1 } .only-m { display: none }
@media (max-width: 900px) { .in { height: 66px; padding-inline: 16px } .right { gap: 8px } .only-d, .login { display: none } .only-m { display: inline-grid } nav { display: none; position: absolute; top: 66px; inset-inline: 0; background: #fff; flex-direction: column; gap: 0; padding: 12px 20px 20px; box-shadow: 0 30px 40px -20px #12303a33; font-size: 19px } nav.show { display: flex } nav a { padding: 12px 0; border-bottom: 1px solid var(--line) } nav .only-m { display: flex; padding-top: 10px } }
</style>
